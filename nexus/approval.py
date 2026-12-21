"""The write path only accepts server-held grants. No retries on ambiguous edits."""

import re
import time


async def execute(grant, reviewer, read, allowed, assign):
    pending = list(grant["changes"])
    applied = []
    status = "Completed"
    for edit in grant["changes"]:
        k, target = edit["key"], edit["new"]
        try:
            if reviewer != grant["reviewer"] or not await allowed(k, target):
                status = "Permission denied"
                break
            before = await read(k)
            if before != (edit["old"], grant["versions"][k]):
                status = f"Stopped · {k} changed since approval"
                break
            if time.time() >= grant["expires"]:
                status = "Approval expired"
                break
            try:
                await assign(k, target)
            except Exception:
                pass
            if (await read(k))[0] != target:
                status = f"Stopped · {k} update unconfirmed"
                break
        except Exception:
            status = f"Stopped · reconcile {k} before retrying"
            break
        applied.append(pending.pop(0))
    return dict(status=status, applied=applied, pending=pending)


class Sandbox:
    """Private deployment adapter. Bind an authenticated reviewer to one Jira sandbox."""

    def __init__(self, call, client, project, accounts):
        self.call, self.client, self.project, self.accounts = (
            call,
            client,
            project,
            accounts,
        )

    async def read(self, key):
        issue = await self.call(
            "getJiraIssue", issueIdOrKey=key, fields=["assignee", "updated"]
        )
        if issue["key"] != key:
            raise ValueError
        f = issue["fields"]
        return f["assignee"]["accountId"], f["updated"]

    async def allowed(self, key, target):
        if (
            not re.fullmatch(re.escape(self.project) + r"-\d+", key)
            or target not in self.accounts
        ):
            return False
        resp = await self.client.get(
            "/rest/api/3/mypermissions",
            params=dict(issueKey=key, permissions="ASSIGN_ISSUES"),
        )
        resp.raise_for_status()
        return resp.json()["permissions"]["ASSIGN_ISSUES"]["havePermission"] is True

    async def assign(self, key, target):
        if not await self.allowed(key, target):
            raise PermissionError
        await self.call(
            "editJiraIssue",
            issueIdOrKey=key,
            fields={"assignee": {"accountId": target}},
        )
