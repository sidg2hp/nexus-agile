from fastapi.testclient import TestClient
from nexus.api import app
import pytest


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
