# Nexus Agile

A sprint lead loses an API owner two days before a payouts release. Who can take seven hours of work before QA starts? Compare a Jira-only schedule against one that protects an engineer's pending review. Inspect and approve the exact assignee changes.

[Open the live demo](https://nexus-agile.onrender.com) · [Watch the walkthrough](docs/walkthrough.mp4)

![Review reserve and two alternative sprint schedules](docs/dashboard.png)

[Atlassian's Jira Delivery](https://support.atlassian.com/rovo/docs/work-with-jira-delivery-agent/) already addresses workload changes. This project focuses on reproducible constrained scheduling, manual review reserves, evidence provenance and interrupted change recovery. No claim of superiority over Jira is implied.

## Run the simulation

Run `docker compose up --build` and open [the board](http://127.0.0.1:8021). PostgreSQL stays inside the Compose network. For local development with Python 3.12, uv and Node 22, the following uses SQLite unless DATABASE_URL points to PostgreSQL.

```sh
uv venv --python 3.12
. .venv/bin/activate
uv pip sync requirements.txt
npm ci && npm run build
python -m pytest -q
python -m nexus.benchmark
uvicorn nexus.api:app --port 8021
```

All browser data is fictional. The simulation runs a real solver and persists simulated edits. There are no visitor credentials or live write routes.

1. Start with Mira unavailable. Open Sources to inspect PR #83, its head, checks and individual and team requests. Switch GitHub signals off and on. The lead sets Theo's review hours explicitly.
2. Select Fewest moves. One change keeps 31 of 39 priority points. Deadline first keeps all 39 and changes four owners. Click a schedule block to inspect its constraints. Try a 9h deadline to see the 7h API → 3h QA conflict. Edit scenario adds a mandatory tax fix.
3. Reset and review four changes. Approve, edit the first ticket in simulated Jira, then apply. The stale proposal stops before writing anything. Replan, approve and apply again. Inspect Activity for the recorded diff and read-back result.
4. Repeat with partial failure to stop after the first change, denied access to block the first change, or timeout to reconcile committed edits by re-reading. Replan from confirmed owners. For corrections, review each inverse edit against fresh state. Reset restores fictional defaults and keeps this visitor's history until expiry.

## Architecture and limits

- React and TypeScript render a FastAPI snapshot. SQLAlchemy creates the v1 schema at startup. Each mutation appends an immutable revision and advances its visitor pointer conditionally. Conflicting requests roll back. An opaque HTTP-only cookie identifies one browser session, shared across tabs. This is demo identity only. Sessions expire in an hour and expired records are removed on later loads. Activity shows the last 50 events.
- CP-SAT chooses optional intervals in whole working hours, one concurrent task per person. Eligibility, availability, precedence, mandatory scope and the common deadline are hard constraints. Optional work may be deferred. Deadline first maximises priority then minimises changes. Fewest moves reverses these objectives. Both prefer earlier starts and report slack until the last task. A separate checker validates each schedule. A one-second solver cutoff with no certified optimum returns an unresolved result. Conflict sets need not be minimal.
- Four briefing roles select from typed, ticket-linked statements. The UI always uses templates. The optional benchmark can run one combined or multiple local Ollama selections using `python -m nexus.benchmark --model INSTALLED_TAG` with a running localhost server. Seed 42, temperature zero. Unknown citations and malformed results fall back to templates. Selection differences are flagged. No ticket prose, write tools or credentials enter the model prompt.
- Approval lives on the server for five minutes, bound to the browser reviewer, revision, expected versions and exact diff. The whole batch passes permission and version checks before the first write. Each edit repeats those checks and verifies by read-back. Stop on ambiguity. A Jira batch is non-atomic and a concurrent external edit between read and write is still possible. The demo audit records application actions only.

## Private integration boundary

The adapters are Python library interfaces separate from the web process. Live tenant onboarding, mapping arbitrary project fields to skills, and persistent private approval hosting remain integration work. Use an authorised sandbox only.

1. Use `async with atlassian(bearer, cloud_id) as call` from [providers](nexus/providers.py), then `await backlog(call, project)`. Pass returned issue keys into `signals(client, "org/repo", keys, verified)`. Use a GitHub httpx client with API base URL and read-only permissions. Supply verified login-to-account IDs. Unmapped individuals remain unknown, and team requests stay separate. A failed or truncated GitHub read discards partial results. Check `fresh` before use. Check failures are contextual evidence only.
2. For an isolated Jira test project, [Sandbox](nexus/approval.py) takes the MCP call, a Jira REST client authenticated as the same reviewer, a project key and allowlisted account IDs. Use `await sandbox.read(key)` for old account and updated timestamp. A private host must authenticate the reviewer, persist a one-use grant and audit trail, then invoke `execute(grant, reviewer, sandbox.read, sandbox.allowed, sandbox.assign)`. Never accept caller-created grants. See [the mocked contract](tests/test_approval.py). Keep all provider data and tokens outside this repository and public deployment.

## Measured results

[Recorded run](evidence.json) on 64 paired synthetic boards, seed 727. Cases vary deadline, optional estimates, urgent scope and actual review hours (1–6). Exact reserve is an oracle ceiling. Noisy estimates differ by one or two hours before clipping. Missing reserve reproduces Jira-only. All runs found schedules. Capacity exceeded means Theo's total hours including actual review exceed the deadline. A fixed-start overlap can occur even if aggregate hours fit.

| Planner | Capacity exceeded | Mean moves | Mean deferred priority | Mean solver ms |
|---|---:|---:|---:|---:|
| Greedy | 15/64 | 1.89 | 4.13 | 0.03 |
| Jira only | 34/64 | 1.88 | 0.09 | 2.20 |
| Noisy | 12/64 | 2.22 | 0.52 | 2.36 |
| Exact | 0/64 | 2.23 | 0.38 | 2.43 |

The JSON includes sample standard deviations and four template briefing runs. Citation scoring compares selected lines to canonical templates, so passing demonstrates structural consistency only. Resource measurements cover Python allocations. This narrow synthetic family cannot establish delivery outcomes or human time savings.

## Local briefing experiment

[Model run](local-model.json) with Ollama 0.40.25 and Qwen2.5 0.5B Q4_K_M (manifest a8b0c5157701), seed 42, temperature zero. Run `python -m nexus.benchmark --model qwen2.5:0.5b` with this model served on localhost port 11434. The first four scenarios of the planner experiment use the missing-reserve schedule. The model sees a dictionary of approved facts and can return only their keys. Each nonempty role accepts up to two distinct keys. Invalid selections trigger the full template for that role.

| Method | Mean seconds | Mean role fallbacks | Mean lines shown | Mean omitted lines |
|---|---:|---:|---:|---:|
| Templates | 0.00043 | 0 | 9.5 | 0 |
| One model request | 5.99 | 3.25 | 9.5 | 0 |
| Separate requests per role | 7.10 | 0 | 5.5 | 4 |

The separate calls reliably returned selections on these cases. The one-call method retained full coverage only with frequent fallback. The line cap causes omissions by design. Whether the selected lines matter most to a reviewer is untested. Times include validation, fallback and any model startup, with the single-call variant run first. This fixed order and four examples limit latency comparisons. The web demo keeps templates for speed and coverage.

## Verification · 29 December 2026 IST

| Surface | Evidence and remaining limits |
|---|---|
| PostgreSQL and browser | 20 automated tests passed against local PostgreSQL. Production frontend built. Chromium walkthrough confirmed stale stop, reapproval and completion. Mobile layout inspected at 390px. |
| GitHub REST | Public unauthenticated GETs succeeded on eight open-PR pages of apache/kafka. KAFKA-21868 matched [PR 24769](https://github.com/apache/kafka/pull/24769). Requested reviewers and checks for head 2e0cef9ea9ff returned HTTP 200 with zero individuals, teams and runs. Nonempty lists, stale heads, outages and verified mappings covered by fixtures only. |
| Jira MCP and REST | Mocked pagination, permission, sandbox edit and read-back. Live verification pending. Public fallback uses isolated simulated Jira. |
| Ollama | Local Qwen comparison completed on four synthetic boards. The browser uses deterministic templates. |
| Hosting | [Compose and browser CI passed](https://github.com/sidg2hp/nexus-agile/actions/runs/52359733464) with 8 s readiness and 121.9 MiB application peak. Render Free and Neon Free passed the browser flow for stale approvals and successful replanning. Resetting one browser left another visitor’s state intact. |

## Release and recovery

The commit history progresses through fixtures, snapshot storage, adapters, planner and exhaustive checks, briefing roles, approval execution, UI, connector and isolation checks, benchmarks and packaging. Tests live under [tests](tests). CI builds the frontend and image, runs PostgreSQL tests and repeats the benchmark.

For a free deployment, connect [render.yaml](render.yaml) to a dedicated PostgreSQL sandbox via a TLS-enabled DATABASE_URL, enable HTTPS and check /health and the walkthrough after a cold start. Use one worker. Rate limiting is 90 API requests per client address per minute per process. A shared proxy can group visitors. Monitor storage, request limits and free-tier sleep. The UI offers reload if the backend is unavailable. Roll back to the prior compatible image and restore a database backup if needed. Locally, `docker compose down` retains the named database volume.

For the browser regression, keep the demo running, install Playwright in a separate test environment and run `BROWSER=/path/to/chromium python browser.py` from this directory. It checks the stale-ticket stop, second approval, successful completion and mobile width. Tagged builds package the tested image for manual deployment.

## Hosted demo · 29 December 2026

First deployment took 74 seconds from build request to live status. The application stores fictional boards in Neon. All Jira changes in the browser stay inside the demo. These elapsed times include the image build. [Render Free](https://render.com/docs/free) sleeps after 15 idle minutes and shares 750 running hours per month across the workspace. Allow time for the first request after sleep. If the service is unavailable, use the walkthrough above or run locally. Automatic deployment is off.

## Container smoke test

On pushes and pull requests, GitHub Actions builds the Compose stack and runs the browser scenario against the application container and a disposable PostgreSQL instance. The application has a 512 MiB memory limit with swap disabled during the check. The job summary records elapsed time from Compose startup to the first healthy response and peak application memory from the container control group. The database and image build are outside that memory limit. Hosted service cold starts and CPU quotas require a separate measurement.
