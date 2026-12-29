import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  RotateCcw,
  SlidersHorizontal,
  GitPullRequest,
  History,
  ArrowRight,
  CheckCircle2,
  X,
  ListChecks,
  CalendarDays,
  UsersRound,
  ChartGantt,
  ListTodo,
  Clock3,
  Milestone,
  Filter,
  BookOpen,
  ShieldCheck,
  Flag,
  FlaskConical,
  ChevronRight,
} from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
import { Portrait } from "./Portrait";
import "./style.css";
type Board = {
  deadline: number;
  hotfix: boolean;
  github: boolean;
  reserve: number;
  away: string;
};
type Ticket = {
  title: string;
  key: string;
  hours: number;
  points: number;
  skill: string;
  mandatory: boolean;
  after: string[];
};
type Diff = { key: string; old: string; new: string };
type Plan = {
  plan: Record<string, { owner: string; start: number; end: number }>;
  points: number;
  changes: Diff[];
  slack: number;
  deferred: string[];
  error?: string;
};
type Data = {
  board: Board;
  revision: string;
  owners: Record<string, string>;
  tickets: Ticket[];
  plans: Plan[];
  skills: Record<string, string[]>;
  grant: { changes: Diff[]; expires: number; index: number };
  outcome: { status: string; applied: Diff[]; pending: Diff[] };
  events: { event: string; at: number }[];
  briefs: {
    role: string;
    mode: string;
    lines: Record<string, string>;
    disagreement: boolean;
  }[][];
  signal: {
    at: string;
    head: string;
    key: string;
    pending: string;
    team: string;
    number: number;
    checks: string;
  };
};
const clock = (n: number) => new Date(n * 1000).toLocaleTimeString();
function Changes({ diff }: { diff: Diff[] }) {
  return (
    <>
      {diff.map((row) => (
        <div className="change" key={row.key}>
          <strong>{row.key}</strong>
          {row.old}
          <ArrowRight />
          <b>{row.new}</b>
        </div>
      ))}
    </>
  );
}
function App() {
  const [changedOnly, filter] = useState(false);
  const [data, set] = useState<Data>(),
    [panel, open] = useState(""),
    [chosen, choose] = useState(0),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [failure, simulate] = useState("none");
  async function send(op?: string, extra = {}) {
    wait(true);
    fail("");
    try {
      if (op === "reset") {
        filter(false);
        choose(0);
      }
      let res = await fetch(
        "/api",
        op
          ? {
              method: "POST",
              headers: { "Content-Type": "application/json", "x-board": "1" },
              body: JSON.stringify({ revision: data?.revision, op, ...extra }),
            }
          : {},
      );
      if (!res.ok)
        throw Error(
          res.status === 429
            ? "Rate limit reached. Retry in a minute."
            : "Board changed or unavailable. Reload to check the latest state.",
        );
      let value = await res.json();
      set(value);
      if (value.grant) {
        choose(value.grant.index);
        open("Review changes");
      } else if (op === "apply") {
        open("Execution report");
        simulate("none");
      } else if (op === "reset") {
        choose(0);
        open("");
      } else open("");
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    send();
  }, []);
  useEffect(() => {
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape") open("");
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);
  let warning = error && (
    <p role="alert">
      {error} <button onClick={() => location.reload()}>Reload</button>
    </p>
  );
  if (!data) return <main>{warning || "Opening sprint…"}</main>;
  const {
    board: b,
    tickets,
    skills,
    owners,
    plans,
    signal: g,
    grant,
    outcome,
  } = data;
  const names = Object.keys(skills),
    p = plans[chosen],
    total = tickets.reduce((a, t) => a + t.points, 0);
  function change(update: Partial<Board>) {
    send("plan", { board: { ...b, ...update } });
  }
  const backlog = tickets.filter(
    (t) => !changedOnly || p.changes?.some((c) => c.key === t.key),
  );
  const timeline = (
    <section className="schedule">
      <div className="heading">
        <h2>
          <CalendarDays />
          Team schedule
        </h2>
        <span className="duration">
          <Clock3 />
          {b.deadline} working hours
        </span>
      </div>
      <div className="chart">
        <div className="lane top">
          <span>Engineer</span>
          <div className="track">
            {Array.from({ length: b.deadline }, (_, i) => (
              <span key={i}>{i + 1}</span>
            ))}
          </div>
        </div>
        {names.map((n, i) => (
          <div key={n} className="lane">
            <div className="profile">
              <Portrait name={n} />
              <div>
                <strong>{n}</strong>
                <small>{skills[n].join(" • ")}</small>
              </div>
            </div>
            <div
              className="track"
              style={{ backgroundSize: 100 / b.deadline + "% 100%" }}
            >
              {n === b.away ? (
                <div className="absent">Unavailable</div>
              ) : (
                <>
                  {n === "Theo Lim" && b.github && b.reserve > 0 && (
                    <button
                      className="block review"
                      aria-label={"PR #83 code review, " + b.reserve + " hours"}
                      style={{
                        width:
                          Math.min(100, (100 * b.reserve) / b.deadline) + "%",
                      }}
                      onClick={() => open("Sources")}
                    >
                      <span>PR #83</span>
                      <span className="description">
                        Code review · {b.reserve}h
                      </span>
                    </button>
                  )}
                  {tickets.map((t) => {
                    let r = p.plan?.[t.key];
                    return (
                      r?.owner === n && (
                        <button
                          key={t.key}
                          title={
                            t.key + " · " + t.title + " · " + t.hours + "h"
                          }
                          aria-label={t.key + " " + t.title + " for " + n}
                          className={"block c" + i}
                          style={{
                            left: (r.start * 100) / b.deadline + "%",
                            width: (t.hours * 100) / b.deadline + "%",
                          }}
                          onClick={() => open(t.key)}
                        >
                          <span>{t.key}</span>
                          <span className="description">{t.title}</span>
                        </button>
                      )
                    );
                  })}
                </>
              )}
            </div>
          </div>
        ))}
      </div>
      <button className="source" onClick={() => open("Sources")}>
        <GitPullRequest />{" "}
        {b.github
          ? b.away === "Theo Lim"
            ? "GitHub included · Theo unavailable"
            : "GitHub included · " + b.reserve + "h reserved for Theo’s review"
          : "Jira only · GitHub review excluded"}
        <ChevronRight />
      </button>
    </section>
  );
  let ticket = tickets.find((t) => t.key === panel);
  return (
    <fieldset disabled={busy}>
      <header>
        <h2 className="brand">
          <img src="/nexus.svg" alt="" width="34" height="34" />
          <span>Nexus Agile</span>
        </h2>
        <nav aria-label="Workspace">
          <a href="#release">
            <ChartGantt />
            Planner
          </a>
          <a href="#backlog">
            <ListTodo />
            Backlog
          </a>
          <button onClick={() => open("Sources")}>
            <GitPullRequest />
            Sources
          </button>
          <button onClick={() => open("Activity")}>
            <History />
            Activity
          </button>
        </nav>
        <button className="reset" onClick={() => send("reset")}>
          <RotateCcw />
          Reset
        </button>
      </header>
      <main id="release">
        <div className="context">
          <Milestone /> Payments <ChevronRight /> Sprint 42 <ChevronRight />
          <b>Sprint recovery</b>
          <span className="badge">
            <FlaskConical />
            Simulation
          </span>
        </div>
        {warning}
        <div className="heading title">
          <div>
            <h1>Payouts release</h1>
          </div>
          <button className="outline" onClick={() => open("Stand-up brief")}>
            <BookOpen />
            Stand-up brief
          </button>
          <button className="outline" onClick={() => open("Scenario")}>
            <SlidersHorizontal />
            Edit scenario
          </button>
        </div>
        <div className="controls">
          <label>
            <UsersRound />
            Unavailable
            <select
              value={b.away}
              onChange={(e) => change({ away: e.target.value })}
            >
              {[...names, "Nobody"].map((n) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
          <label>
            <Flag />
            Deadline
            <select
              value={b.deadline}
              onChange={(e) => change({ deadline: +e.target.value })}
            >
              {[6, 7, 8, 9, 10, 11, 12, 13, 14].map((n) => (
                <option value={n} key={n}>
                  {n}h
                </option>
              ))}
            </select>
          </label>
          <label>
            <input
              type="checkbox"
              checked={b.github}
              onChange={() => change({ github: !b.github })}
            />
            GitHub signals
          </label>
          <label>
            Reserve
            <select
              disabled={!b.github}
              value={b.reserve}
              onChange={(e) => change({ reserve: +e.target.value })}
            >
              {Array.from({ length: 9 }, (_, i) => (
                <option value={i} key={i}>
                  {i}h
                </option>
              ))}
            </select>
          </label>
        </div>
        {grant && (
          <button className="primary" onClick={() => open("Review changes")}>
            Resume approved changes
          </button>
        )}
        {p.error ? (
          <section role="status">
            <h2>Schedule unavailable</h2>
            <p>{p.error}</p>
            <button className="outline" onClick={() => change({})}>
              Replan
            </button>
            {!plans[1 - chosen].error && (
              <button className="outline" onClick={() => choose(1 - chosen)}>
                Try the other plan
              </button>
            )}
            <button className="outline" onClick={() => open("Scenario")}>
              Edit scenario
            </button>
          </section>
        ) : (
          <div className="layout">
            {timeline}
            <section className="options">
              <h2>
                <ListChecks />
                Recovery plans
              </h2>
              {plans.map((v, i) => (
                <button
                  key={i}
                  disabled={!!grant || !!v.error}
                  aria-pressed={chosen === i}
                  onClick={() => choose(i)}
                  className="choice"
                >
                  <b>
                    {i ? "Fewest moves" : "Deadline first"}
                    {chosen === i && <CheckCircle2 />}
                  </b>
                  {v.error ? (
                    <small>{v.error}</small>
                  ) : (
                    <>
                      <span className="priority">
                        <span
                          style={{ width: (v.points / total) * 100 + "%" }}
                        />
                      </span>
                      <span className="score">
                        <strong>
                          {v.points}/{total}
                        </strong>{" "}
                        priority{" "}
                        <span>
                          {v.changes.length}{" "}
                          {v.changes.length === 1 ? "move" : "moves"}
                        </span>{" "}
                        <span>{v.slack}h slack</span>
                      </span>
                      <small>
                        {v.deferred.length
                          ? "Defer " + v.deferred.join(", ")
                          : "All issues scheduled"}
                      </small>
                    </>
                  )}
                </button>
              ))}
              <button
                className="primary"
                disabled={!grant && !p.changes.length}
                onClick={() => open("Review changes")}
              >
                {grant
                  ? "Resume approval"
                  : p.changes.length
                    ? "Review " +
                      p.changes.length +
                      (p.changes.length === 1 ? " change" : " changes")
                    : "No changes needed"}
                <ArrowRight />
              </button>
              <small>Simulated Jira writes only</small>
            </section>
          </div>
        )}
        <section id="backlog">
          <div className="heading">
            <h2>
              Sprint backlog <span>{backlog.length}</span>
            </h2>
            <button
              className="filter"
              aria-pressed={changedOnly}
              onClick={() => filter(!changedOnly)}
            >
              <Filter />
              Changes only
            </button>
          </div>
          {backlog.length === 0 && (
            <p>
              No planned owner changes. Turn off the filter to see every issue.
            </p>
          )}
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Issue",
                    "Summary",
                    "Estimate",
                    "Priority",
                    "Current owner",
                    "Planned owner",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {backlog.map((t) => (
                  <tr key={t.key}>
                    <td>
                      <button onClick={() => open(t.key)}>{t.key}</button>
                    </td>
                    <td>
                      {t.title} {t.mandatory && <em>Required</em>}
                    </td>
                    <td>{t.hours}h</td>
                    <td>{t.points}</td>
                    <td>
                      <div className="profile">
                        <Portrait name={owners[t.key]} />
                        {owners[t.key]}
                      </div>
                    </td>
                    <td>
                      <strong className="profile">
                        <Portrait name={p.plan?.[t.key]?.owner || ""} />
                        {p.plan?.[t.key]?.owner || (p.error ? "—" : "Deferred")}
                      </strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
        <p>
          Fictional data · Session expires after one hour · Snapshot{" "}
          {data.revision.slice(0, 8)}
        </p>
      </main>
      {panel && (
        <div
          className="veil"
          onMouseDown={(e) => e.target === e.currentTarget && open("")}
        >
          <dialog
            ref={(d) => {
              if (d && !d.open) d.showModal();
            }}
            onCancel={() => open("")}
          >
            <div className="heading">
              <h2>{panel}</h2>
              <button onClick={() => open("")} aria-label="Close">
                <X />
              </button>
            </div>
            {warning}
            {ticket && (
              <>
                <h3>{ticket.title}</h3>
                <p>
                  {ticket.hours}h of {ticket.skill} · {ticket.points} priority ·{" "}
                  {ticket.mandatory ? "Required" : "Optional"}
                </p>
                <p>
                  Depends on {ticket.after.join(", ") || "no other tickets"}
                </p>
                <p>Current assignee · {owners[ticket.key]}</p>
                {p.plan?.[ticket.key] && (
                  <div className="assignment">
                    <Portrait name={p.plan[ticket.key].owner} />
                    <div>
                      <strong>{p.plan[ticket.key].owner}</strong>
                      <p>
                        Planned for hours {p.plan[ticket.key].start + 1}–
                        {p.plan[ticket.key].end}
                      </p>
                    </div>
                  </div>
                )}
              </>
            )}
            {panel === "Scenario" && (
              <>
                <p>
                  Two days remain before release. Adjust the available working
                  hours, remove an owner or add a mandatory tax fix. Each
                  engineer can handle one task at a time.
                </p>
                <p>Replanning clears outstanding approvals.</p>
                <button
                  className="primary"
                  onClick={() => change({ hotfix: !b.hotfix })}
                >
                  {b.hotfix ? "Remove" : "Add"} urgent issue · PAY-148
                </button>
              </>
            )}
            {panel === "Sources" && (
              <>
                <h3>Simulated GitHub · PR #{g.number}</h3>
                <p>
                  {g.key} · Head {g.head} · Checks {g.checks}
                </p>
                <p>
                  Pending review by {g.pending}. Team request for {g.team} is
                  tracked separately. Reserve is a manual estimate.
                </p>
                <h3>Simulated Jira · PAY</h3>
                <p>
                  {tickets.length} issues with fictional owners and priority
                  weights.
                </p>
                <p>Fixture time for both sources · {g.at}</p>
                <p>Live verification pending</p>
              </>
            )}
            {panel === "Stand-up brief" &&
              data.briefs[chosen].map((n) => (
                <div key={n.role}>
                  <h3>
                    {n.role} · {n.mode}
                  </h3>
                  {Object.entries(n.lines).map(([k, v]) => (
                    <p key={k}>
                      {k} · {v}
                    </p>
                  ))}
                  {!Object.keys(n.lines).length && "No findings"}
                </div>
              ))}
            {panel === "Activity" &&
              data.events.map((e, i) => (
                <details key={i}>
                  <summary>
                    {clock(e.at)} · {e.event}
                  </summary>
                  <pre>{JSON.stringify(e, null, 2)}</pre>
                </details>
              ))}
            {panel === "Review changes" && (
              <>
                <p>Simulated Jira · Assignee only</p>
                <Changes diff={grant?.changes || p.changes} />
                {grant ? (
                  <>
                    <p>
                      {data.events[0].event.includes("edited")
                        ? data.events[0].event + ". "
                        : ""}
                      Approved until {clock(grant.expires)}. Execution stops at
                      the first conflict.
                    </p>
                    <label>
                      Simulate
                      <select
                        value={failure}
                        onChange={(e) => simulate(e.target.value)}
                      >
                        {["none", "partial", "denied", "timeout"].map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    </label>
                    <button className="outline" onClick={() => send("edit")}>
                      Edit first ticket in Jira
                    </button>
                    <button
                      className="primary"
                      onClick={() => send("apply", { failure })}
                    >
                      Apply approved changes
                    </button>
                    <button onClick={() => change({})}>Cancel approval</button>
                  </>
                ) : (
                  <button
                    className="primary"
                    onClick={() =>
                      send("approve", { index: chosen, diff: p.changes })
                    }
                  >
                    <ShieldCheck />
                    Approve assignee changes
                  </button>
                )}
              </>
            )}
            {panel === "Execution report" && outcome && (
              <>
                <h3>{outcome.status}</h3>
                <p>Applied · {outcome.applied.length}</p>
                <Changes diff={outcome.applied} />
                <p>Pending · {outcome.pending.length}</p>
                <Changes diff={outcome.pending} />
                <button className="primary" onClick={() => change({})}>
                  Replan
                </button>
              </>
            )}
          </dialog>
        </div>
      )}
    </fieldset>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
