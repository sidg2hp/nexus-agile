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
