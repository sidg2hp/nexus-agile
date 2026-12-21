import pytest
from fastapi.testclient import TestClient

from nexus.api import app


@pytest.mark.parametrize(
    "mode,count",
    [("edit", 0), ("denied", 0), ("partial", 1), ("timeout", 4), ("none", 4)],
)
def test_flow(mode, count):
    with TestClient(app, headers={"x-board": "1"}) as c:

        def action(state, op, **kwargs):
            return c.post(
                "/api", json=dict(revision=state["revision"], op=op, **kwargs)
            )

        b = c.get("/api").json()
        diff = b["plans"][0]["changes"]
        assert action(b, "approve", diff=diff[:-1]).status_code == 409
        a = action(b, "approve", diff=diff).json()
        if mode == "edit":
            a = action(a, "edit").json()
            mode = "none"
        result = action(a, "apply", failure=mode).json()
        assert len(result["outcome"]["applied"]) == count
        assert action(a, "apply").status_code == 409
        assert action(result, "reset").json()["owners"] == b["owners"]


def test_isolation():
    with (
        TestClient(app, headers={"x-board": "1"}) as a,
        TestClient(app, headers={"x-board": "1"}) as b,
    ):
        revision = a.get("/api").json()["revision"]
        current = b.get("/api").json()["revision"]
        assert (
            b.post("/api", json=dict(op="reset", revision=revision)).status_code == 409
        )
        a.post("/api", json=dict(op="reset", revision=revision))
        assert b.get("/api").json()["revision"] == current


def test_approval_metadata_stays_private():
    with TestClient(app, headers={"x-board": "1"}) as c:
        initial = c.get("/api")
        assert "HttpOnly" in initial.headers["set-cookie"]
        sid = c.cookies["visitor"]
        board = initial.json()
        approved = c.post(
            "/api",
            json=dict(
                op="approve",
                revision=board["revision"],
                diff=board["plans"][0]["changes"],
            ),
        )
        for response in (approved, c.get("/api")):
            assert set(response.json()["grant"]) == {"changes", "expires", "index"}
            assert sid not in response.text


def test_partial_consumes_grant_and_replay_cannot_edit_or_duplicate_history():
    with TestClient(app, headers={"x-board": "1"}) as c:
        b = c.get("/api").json()
        changes = b["plans"][0]["changes"]
        approved = c.post(
            "/api", json=dict(op="approve", revision=b["revision"], diff=changes)
        ).json()
        partial = c.post(
            "/api",
            json=dict(op="apply", revision=approved["revision"], failure="partial"),
        ).json()
        assert partial["grant"] is None
        assert partial["outcome"]["applied"] == changes[:1]
        assert partial["outcome"]["pending"] == changes[1:]
        for snapshot in (approved, partial):
            assert (
                c.post(
                    "/api", json=dict(op="apply", revision=snapshot["revision"])
                ).status_code
                == 409
            )
        refreshed = c.get("/api").json()
        assert refreshed["events"] == partial["events"]
        assert refreshed["owners"] == partial["owners"]
        assert refreshed["versions"] == partial["versions"]


def test_stale_second_ticket_stops_before_first_write():
    with TestClient(app, headers={"x-board": "1"}) as c:
        b = c.get("/api").json()
        changes = b["plans"][0]["changes"]
        approved = c.post(
            "/api", json=dict(op="approve", revision=b["revision"], diff=changes)
        ).json()
        key = changes[1]["key"]
        edited = c.post(
            "/api", json=dict(op="edit", revision=approved["revision"], key=key)
        ).json()
        result = c.post(
            "/api", json=dict(op="apply", revision=edited["revision"])
        ).json()
        assert key in result["outcome"]["status"]
        assert not result["outcome"]["applied"]
        assert result["outcome"]["pending"] == changes
        assert result["owners"] == b["owners"]
