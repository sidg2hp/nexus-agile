"""Private adapters. The public simulation never loads provider credentials."""

import json, re, time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
import httpx


@asynccontextmanager
async def atlassian(bearer, site):
    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {bearer}"}, timeout=20
    ) as http:
        async with streamable_http_client(
            "https://mcp.atlassian.com/v1/mcp", http_client=http
        ) as (reader, writer, _):
            async with ClientSession(reader, writer) as session:
                await session.initialize()

                async def call(name, **args):
                    result = await session.call_tool(name, dict(cloudId=site, **args))
                    if result.isError:
                        raise RuntimeError(name)
                    return result.structuredContent or json.loads(
                        result.content[0].text
                    )

                yield call


async def backlog(call, project):
    assert re.fullmatch("[A-Z][A-Z0-9]+", project)
    cursor = {}
    rows = []
    for _ in range(10):
        page = await call(
            "searchJiraIssuesUsingJql",
            jql=f"project = {project} AND statusCategory != Done ORDER BY key",
            fields=["summary", "assignee", "updated", "issuelinks", "timeestimate"],
            maxResults=50,
            **cursor,
        )
        rows.extend(page["issues"])
        if not page.get("nextPageToken"):
            if page.get("isLast") is False or page.get("total", 0) > len(rows):
                raise ValueError("Incomplete Jira results")
            return rows
        cursor = {"nextPageToken": page["nextPageToken"]}
    raise ValueError("Jira page limit")


def signals(client, repo, keys, verified, budget=40):
    """client must use https://api.github.com and a read-only installation token."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(repo)
    rows = []

    def pages(path, field=None):
        nonlocal budget
        for n in range(1, 101):
            if budget <= 0:
                raise ValueError("Request budget")
            budget -= 1
            response = client.get(
                f"/repos/{repo}/{path}", params={"page": n, "per_page": 100}
            )
            response.raise_for_status()
            data = response.json()
            if field == "users":
                yield data
            else:
                yield from (data[field] if field else data)
            if "next" not in response.links:
                break
        else:
            raise ValueError("Pagination cap")

    try:
        for pr in pages("pulls"):
            head = pr["head"]["sha"]
            linked = sorted(
                set(
                    re.findall(
                        r"(?<![A-Za-z0-9])([A-Z]+-\d+)(?![A-Za-z0-9])",
                        pr["title"] + " " + pr["head"]["ref"],
                    )
                )
                & set(keys)
            )
            if not linked:
                continue
            requests = list(pages(f"pulls/{pr['number']}/requested_reviewers", "users"))
            checks = [
                r
                for r in pages(f"commits/{head}/check-runs", "check_runs")
                if r["head_sha"] == head
            ]
            rows.append(
                dict(
                    keys=linked,
                    number=pr["number"],
                    head=head,
                    pending=[
                        verified.get(user["login"])
                        for p in requests
                        for user in p["users"]
                    ],
                    teams=[t["slug"] for p in requests for t in p["teams"]],
                    checks=[(c["name"], c["conclusion"]) for c in checks],
                )
            )
        return dict(status="ok", rows=rows, at=time.time())
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        return dict(status="unknown", rows=[], at=time.time())


def fresh(snapshot):
    return snapshot["status"] == "ok" and 0 <= time.time() - snapshot["at"] < 300


sample = dict(
    number=83,
    key="PAY-142",
    head="c3a41ef",
    pending="Theo Lim",
    team="platform",
    checks="Passed",
    at="2026-06-22 10:00 IST",
)
