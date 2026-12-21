"""The write path only accepts server-held grants. No retries on ambiguous edits."""

import re
import time


async def execute(grant, reviewer, read, allowed, assign):
    pending = list(grant["changes"])
    applied = []

    async def conflict(edit):
        key = edit["key"]
        try:
            if reviewer != grant["reviewer"] or not await allowed(key, edit["new"]):
                return "Permission denied"
            if await read(key) != (edit["old"], grant["versions"][key]):
                return f"Stopped · {key} changed since approval"
            if time.time() >= grant["expires"]:
                return "Approval expired"
        except Exception:
            return f"Stopped · could not verify {key}"
        return None

    # Catch stale later tickets before the first write. State can still change
    # during the batch, so recheck each ticket immediately before assigning it.
    for edit in grant["changes"]:
        if error := await conflict(edit):
            return dict(status=error, applied=applied, pending=pending)
    status = "Completed"
    for edit in grant["changes"]:
        if error := await conflict(edit):
            status = error
            break
        k, target = edit["key"], edit["new"]
        try:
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
