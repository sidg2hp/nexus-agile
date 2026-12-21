"""Run with python -m nexus.benchmark [--model installed-ollama-tag]."""

import argparse, json, random, time, tracemalloc
from statistics import mean, stdev
from collections import defaultdict
import ortools
from .domain import Board
from .brief import coordinate
from .planner import solve, valid, greedy


def run(model=None, n=64):
    rng = random.Random(727)
    scores = defaultdict(list)
    briefs = defaultdict(list)
    for i in range(n):
        actual = rng.randint(1, 6)
        b = Board(
            deadline=rng.randint(10, 14),
            hotfix=rng.choice([False, True]),
            reserve=actual,
        )
        ts = [
            t.model_copy(
                update={"hours": rng.randint(max(t.hours - 1, 1), t.hours + 1)}
            )
            if not t.mandatory
            else t
            for t in b.tickets()
        ]
        noisy = min(8, max(0, actual + rng.choice([-2, -1, 1, 2])))
        for name, h in [
            ("Greedy", 0),
            ("Jira", 0),
            ("Exact", actual),
            ("Noisy", noisy),
            ("Missing", 0),
        ]:
            starts = b.model_copy(update={"reserve": h}).starts()
            args = ts, starts, b.deadline
            tick = time.perf_counter()
            if name == "Greedy":
                p = greedy(*args)
                feasible = valid(*args, p)
            else:
                result = solve(*args)
                p = result.get("plan", {})
                feasible = "plan" in result
            elapsed = (time.perf_counter() - tick) * 1000
            row = dict(ms=elapsed, no_plan=int(not feasible))
            if feasible:
                row.update(
                    capacity_exceeded=int(
                        sum(
                            t.hours
                            for t in ts
                            if t.key in p and p[t.key]["owner"] == "Theo Lim"
                        )
                        + actual
                        > b.deadline
                    ),
                    review_overlap=int(not valid(ts, b.starts(), b.deadline, p)),
                    moves=sum(t.owner != p[t.key]["owner"] for t in ts if t.key in p),
                    deferred_weight=sum(t.points for t in ts if t.key not in p),
                )
            scores[name].append(row)
        if i < 4:
            baseline = coordinate(ts, result)
            for mode in (
                ["template", "single", "coordinated"] if model else ["template"]
            ):
                tracemalloc.start()
                tick = time.perf_counter()
                notes = coordinate(
                    ts, result, None if mode == "template" else model, mode == "single"
                )
                elapsed = (time.perf_counter() - tick) * 1000
                peak = tracemalloc.get_traced_memory()[1]
                tracemalloc.stop()
                briefs[mode].append(
                    dict(
                        ms=elapsed,
                        python_peak_bytes=peak,
                        fallback_roles=sum("invalid" in x.mode for x in notes),
                        citations=sum(len(x.lines) for x in notes),
                        unsupported=sum(
                            y.lines.get(k) != v
                            for x, y in zip(notes, baseline)
                            for k, v in x.lines.items()
                        ),
                        omissions=sum(
                            len(y.lines) - len(x.lines) for x, y in zip(notes, baseline)
                        ),
                    )
                )

    def report(rows):
        out = {}
        for k in rows[0].keys() | set().union(*rows):
            values = [x[k] for x in rows if k in x]
            out[k] = [
                len(values),
                round(mean(values), 4),
                round(stdev(values), 4) if len(values) > 1 else None,
            ]
        return out

    return dict(
        seed=727,
        ortools=ortools.__version__,
        model=model,
        columns=["n", "mean", "sample_sd"],
        planner={k: report(v) for k, v in scores.items()},
        brief={k: report(v) for k, v in briefs.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model")
    print(json.dumps(run(parser.parse_args().model), indent=2, sort_keys=True))
