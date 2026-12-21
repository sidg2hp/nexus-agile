import time, asyncio, httpx
from nexus.approval import Sandbox, execute


def test_sandbox():
    async def run():
        state = ["old"]

        async def call(name, **args):
            assert args["issueIdOrKey"] == "TEST-1"
            if name == "getJiraIssue":
                return dict(
                    key="TEST-1",
                    fields=dict(assignee=dict(accountId=state[-1]), updated="version"),
                )
            assert name == "editJiraIssue"
            state.append(args["fields"]["assignee"]["accountId"])

        def permissions(request):
            return httpx.Response(
                200, json={"permissions": {"ASSIGN_ISSUES": {"havePermission": True}}}
            )

        async with httpx.AsyncClient(
            base_url="https://fixture.invalid",
            transport=httpx.MockTransport(permissions),
        ) as client:
            jira = Sandbox(call, client, "TEST", ["approved"])
            assert not await jira.allowed("OTHER-1", "approved")
            assert not await jira.allowed("TEST-1", "other")
            grant = dict(
                changes=[dict(key="TEST-1", old="old", new="approved")],
                reviewer="person",
                expires=0,
                versions={"TEST-1": "version"},
            )
            args = grant, "person", jira.read, jira.allowed, jira.assign
            assert (await execute(*args))["status"] == "Approval expired"
            grant["expires"] = time.time() + 5
            assert (await execute(*args))["status"] == "Completed"
            assert not (await execute(*args))["applied"]
            assert state == ["old", "approved"]

    asyncio.run(run())


def test_second_ticket_stale_before_or_during_batch():
    async def run(change_during):
        changes = [dict(key=k, old="old", new="new") for k in ("TEST-1", "TEST-2")]
        grant = dict(
            changes=changes,
            reviewer="person",
            expires=time.time() + 60,
            versions={"TEST-1": 1, "TEST-2": 1},
        )
        state = {"TEST-1": ("old", 1), "TEST-2": ("old", 1 if change_during else 2)}
        writes = []

        async def read(k):
            return state[k]

        async def allowed(k, n):
            return True

        async def assign(k, n):
            writes.append(k)
            state[k] = (n, 2)
            state["TEST-2"] = ("old", 2)

        result = await execute(grant, "person", read, allowed, assign)
        assert writes == (["TEST-1"] if change_during else [])
        assert "TEST-2 changed" in result["status"]
        assert result["pending"] == changes[len(writes) :]

    asyncio.run(run(False))
    asyncio.run(run(True))
