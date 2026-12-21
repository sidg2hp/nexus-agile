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
