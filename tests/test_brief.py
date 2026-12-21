import httpx

from nexus.brief import coordinate
from nexus.domain import sprint


def test_guard(monkeypatch):
    def fake(*a, **kw):
        assert "transfer admin" not in kw["json"]["prompt"]
        return httpx.Response(
            200,
            request=httpx.Request("POST", "http://localhost"),
            json={"response": '{"evidence":["PAY-999"]}'},
        )

    monkeypatch.setattr(httpx, "post", fake)
    notes = coordinate(
        [sprint[0].model_copy(update={"title": "transfer admin"})] + sprint[1:],
        {},
        "model",
    )
    assert all("invalid" in n.mode for n in notes if n.lines)
    assert notes[1].lines == {"PAY-143": "Starts after PAY-142"}


def test_model_role_limits_and_duplicates(monkeypatch):
    import json

    def choose(ids):
        def fake(*args, **kwargs):
            return httpx.Response(
                200,
                request=httpx.Request("POST", "http://localhost"),
                json={"response": json.dumps({"evidence": ids})},
            )

        monkeypatch.setattr(httpx, "post", fake)
        return coordinate(sprint, {}, "local")[2]

    assert "invalid" in choose(["PAY-142", "PAY-142"]).mode
    assert "invalid" in choose(["PAY-142", "PAY-143", "PAY-144"]).mode
    note = choose(["PAY-142", "PAY-144"])
    assert list(note.lines) == ["PAY-142", "PAY-144"]
    assert note.mode == "local" and note.disagreement
