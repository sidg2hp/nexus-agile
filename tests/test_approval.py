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
