from ortools.sat.python import cp_model as cp

from .domain import skills


def greedy(tickets, starts, limit):
    free = starts.copy()
    plan = {}
    for t in sorted(tickets, key=lambda t: (not t.mandatory, -t.points)):
        if not set(t.after) <= plan.keys():
            continue
        options = []
        for n, s in free.items():
            begin = max([s] + [plan[k]["end"] for k in t.after])
            if t.skill in skills[n] and begin + t.hours <= limit:
                options.append((n != t.owner, begin, n))
        if options:
            _, s, n = min(options)
            free[n] = s + t.hours
            plan[t.key] = dict(owner=n, start=s, end=free[n])
    return plan


def valid(tickets, starts, limit, plan):
    busy = set()
    if plan.keys() - {t.key for t in tickets}:
        return False
    for t in tickets:
        if t.key not in plan:
            if t.mandatory:
                return False
            continue
        row = plan[t.key]
        n, s, e = row["owner"], row["start"], row["end"]
        if (
            n not in starts
            or t.skill not in skills[n]
            or not starts[n] <= s < e <= limit
            or e - s != t.hours
        ):
            return False
        if any(k not in plan or plan[k]["end"] > s for k in t.after):
            return False
        for h in range(s, e):
            if (n, h) in busy:
                return False
            busy.add((n, h))
    return True


def metrics(tickets, plan, limit, owners):
    changes = [
        dict(key=t.key, old=owners[t.key], new=plan[t.key]["owner"])
        for t in tickets
        if t.key in plan and plan[t.key]["owner"] != owners[t.key]
    ]
    return dict(
        plan=plan,
        changes=changes,
        points=sum(t.points for t in tickets if t.key in plan),
        deferred=[t.key for t in tickets if t.key not in plan],
        slack=limit - max((r["end"] for r in plan.values()), default=0),
    )


def solve(tickets, starts, limit, stable=False, timeout=1, owners=None):
    if owners is None:
        owners = {t.key: t.owner for t in tickets}
    m = cp.CpModel()
    begin = {t.key: m.new_int_var(0, limit, t.key) for t in tickets}
    take = {t.key: m.new_bool_var(t.key) for t in tickets}
    lanes = {n: [] for n in starts}
    chosen = {}
    moves = []
    effort = {t.key: t.hours for t in tickets}
    required = {}
    for t in tickets:
        s = begin[t.key]
        active = take[t.key]
        m.add(s + t.hours <= limit).only_enforce_if(active)
        m.add(s == 0).only_enforce_if(~active)
        if t.mandatory:
            m.add_assumption(active)
            required[active.index] = t.key
        for k in t.after:
            m.add_implication(active, take[k])
            m.add(s >= begin[k] + effort[k]).only_enforce_if(active)
        options = {}
        for n, h in starts.items():
            if t.skill not in skills[n]:
                continue
            x = m.new_bool_var(t.key + n)
            options[n] = x
            if n != owners[t.key]:
                moves.append(x)
            m.add(s >= h).only_enforce_if(x)
            lanes[n].append(
                m.new_optional_fixed_size_interval_var(s, t.hours, x, t.key)
            )
        chosen[t.key] = options
        m.add(sum(options.values()) == active)
    for lane in lanes.values():
        m.add_no_overlap(lane)
    score = sum(t.points * take[t.key] for t in tickets)
    factor = len(tickets) * limit + 1
    weight = sum(t.points for t in tickets) + 1
    objective = (
        score - weight * sum(moves)
        if stable
        else score * (len(tickets) + 1) - sum(moves)
    )
    m.maximize(factor * objective - sum(begin.values()))
    solver = cp.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.max_time_in_seconds = timeout
    status = solver.solve(m)
    if status == cp.INFEASIBLE:
        keys = {required[i] for i in solver.sufficient_assumptions_for_infeasibility()}
        return dict(
            error=f"Mandatory work cannot fit in {limit}h with one task per person. "
            + " · ".join(
                f"{t.key} needs {t.hours}h {t.skill}"
                + (" after " + ",".join(t.after) if t.after else "")
                + " ("
                + (
                    ", ".join(
                        f"{n} {max(0, limit - starts[n])}h free" for n in chosen[t.key]
                    )
                    or "no eligible owner"
                )
                + ")"
                for t in tickets
                if t.key in keys
            )
        )
    if status != cp.OPTIMAL:
        return dict(error="Time limit reached. Optimality unknown.")
    plan = {}
    for t in tickets:
        for n, x in chosen[t.key].items():
            if solver.value(x):
                s = solver.value(begin[t.key])
                plan[t.key] = dict(owner=n, start=s, end=s + t.hours)
    if not valid(tickets, starts, limit, plan):
        raise ValueError("Invalid schedule")
    return metrics(tickets, plan, limit, owners)
