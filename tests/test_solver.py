import itertools

from nexus.domain import Board, sprint
from nexus.planner import greedy, solve, valid


def test_default():
    b = Board()
    args = b.tickets(), b.starts(), 10
    p = solve(*args)
    assert p["points"] > solve(*args, True)["points"]
    assert valid(*args, p["plan"]) and valid(*args, greedy(*args))
    assert "PAY-142" in solve(sprint, b.starts(), 8)["error"]
    assert "Time limit" in solve(*args, timeout=0)["error"]
    for edit in (
        {"owner": "Theo Lim"},
        {"end": 5},
        {"owner": "Mira Shah"},
        {"start": 2, "end": 9},
    ):
        assert not valid(
            *args, {**p["plan"], "PAY-142": {**p["plan"]["PAY-142"], **edit}}
        )
    assert not valid(*args, {})
    assert not valid(
        *args, {**p["plan"], "PAY-143": dict(owner="Sam Ortiz", start=1, end=4)}
    )


def test_exhaustive():
    for h in range(3, 10):
        starts = {"Sam Ortiz": 0, "Hana Park": 1}
        tickets = [sprint[2], sprint[4]]
        options = lambda t: (
            [None]
            + [
                dict(owner=n, start=s, end=s + t.hours)
                for n in starts
                for s in range(h)
            ]
        )
        candidates = []
        for rows in itertools.product(*map(options, tickets)):
            plan = {t.key: r for t, r in zip(tickets, rows) if r}
            if valid(tickets, starts, h, plan):
                candidates.append(sum(t.points for t, r in zip(tickets, rows) if r))
        assert solve(tickets, starts, h)["points"] == max(candidates)
