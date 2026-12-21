import asyncio, httpx
from nexus.providers import backlog, signals, fresh


def test_jira():
    async def fake(name, **args):
        assert name == "searchJiraIssuesUsingJql"
        return (
            {"issues": [2]}
            if "nextPageToken" in args
            else {"issues": [1], "nextPageToken": "a"}
        )

    assert asyncio.run(backlog(fake, "PAY")) == [1, 2]


def test_github():
    pending = [{"login": "theo"}]

    def fake(request):
        assert request.method == "GET"
        path = request.url.path
        if path.endswith("pulls"):
            if request.url.params["page"] == "1":
                return httpx.Response(
                    200,
                    json=[],
                    headers={"Link": '<https://api.github.com/>; rel="next"'},
                )
            data = [dict(title="PAY-142", number=4, head=dict(ref="fix", sha="abc"))]
        elif path.endswith("requested_reviewers"):
            data = dict(users=pending, teams=[dict(slug="dev")])
        else:
            data = dict(check_runs=[dict(head_sha="old", conclusion="failure")])
        return httpx.Response(200, json=data)

    client = httpx.Client(
        base_url="https://api.github.com", transport=httpx.MockTransport(fake)
    )

    def run(n=40):
        return signals(client, "org/one", ["PAY-142"], {"theo": "verified"}, n)

    s = run()
    assert fresh(s) and s["rows"][0]["pending"] == ["verified"]
    assert not s["rows"][0]["checks"]
    pending.clear()
    assert not run()["rows"][0]["pending"]
    s["at"] -= 400
    assert not fresh(s) and not fresh(run(1))
    assert not fresh(
        signals(
            httpx.Client(
                base_url="https://api.github.com",
                transport=httpx.MockTransport(lambda r: httpx.Response(503)),
            ),
            "org/one",
            [],
            {},
        )
    )
