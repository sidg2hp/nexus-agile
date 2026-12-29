# Nexus Agile

[Open the planner](https://nexus-agile.onrender.com) · [Watch a stale approval recover](docs/walkthrough.mp4) · [Phone layout](docs/mobile.png) · [Build and test history](https://github.com/sidg2hp/nexus-agile/actions/workflows/check.yml)

Mira is unavailable two days before a payments release. A seven-hour API change must finish before three hours of release QA can start. Theo has a pending pull request review. **Who can cover the work, and which ownership changes are worth making?**

Nexus Agile gives the sprint lead two feasible plans when the constraints allow it. Inspect the timeline, compare the owners, approve an exact change set and see what happens if a teammate edits a ticket before execution.

![Payouts release with a reserved code review and alternative recovery plans](docs/dashboard.png)

The public planner uses OR-Tools on a fictional Jira board. Its GitHub evidence is a fixture and edits stay in the visitor’s sandbox. The [provider adapters](nexus/providers.py) are separate Python interfaces. The demo never asks for credentials. Allow about a minute for a sleeping free instance to start.

## Make a release decision

| Try this | What changes |
| --- | --- |
| Open **Sources** | Inspect the head, checks and review requests for PR #83. The four-hour reserve is a planning estimate supplied by the lead. |
| Turn **GitHub signals** off, then back on | The striped review block disappears and reappears. Compare Theo’s assigned work in the two schedules. |
| Switch from **Deadline first** to **Fewest moves** | On the default board, the first plan keeps 39 of 39 priority points with four reassignments. The second keeps 31 with one reassignment and defers PAY-144. |
| Select a coloured block | Inspect the issue’s skill requirement, dependencies, current owner, proposed engineer and working hours. Colours follow the proposed engineer. |
| Open **Backlog** and enable **Changes only** | Review the exact current and planned owners. The filter follows the selected plan. |
| Set **Deadline** to 9h | PAY-142 and PAY-143 need ten sequential hours. Read the conflict, then reset. **Edit scenario** can also add a mandatory tax fix. |

The **Stand-up brief** uses ticket-linked statements from four roles. **Activity** shows the last 50 events. **Reset** restores fictional owners and constraints while preserving this session’s audit history.

## Break an approval on purpose

1. Reset the scenario and click **Review 4 changes**. Compare the old and new assignees.
2. Choose **Approve assignee changes**. The server binds the approval to this reviewer, revision, issue versions and diff for five minutes.
3. Select **Edit first ticket in Jira**, then **Apply approved changes**. A stale issue stops the batch before the first write.
4. **Replan**, inspect the new diff and approve again. Apply without the extra edit. Check the execution report and the recorded read-back in Activity.

<details>
<summary>Approval screen and failure modes</summary>

![The approved assignee changes and controls for simulating failures](docs/approval.png)

| Simulation | Behaviour to inspect |
| --- | --- |
| denied | Permission checks prevent the first assignment. |
| partial | A later failure leaves a confirmed change and pending work. Replan from the confirmed owners. |
| timeout | Read-back distinguishes a committed assignment from a missing result. |

A multi-issue Jira update is non-atomic. An external edit can still occur between read and write. Review each corrective assignment against fresh state.

</details>

## Run locally

**Docker Compose** starts PostgreSQL 16 and the web application together.

```sh
docker compose up --build
```

Open [localhost:8021](http://127.0.0.1:8021). PostgreSQL stays inside the Compose network. `docker compose down` retains the named volume.

**Development** uses Python 3.12, uv, Node 22 and npm. With no database URL the app creates a local SQLite file named `nexus.db`.

```sh
uv venv --python 3.12
. .venv/bin/activate
uv pip sync requirements.txt
npm ci
npm run build
python -m pytest -q
python -m nexus.benchmark > /tmp/nexus-benchmark.json
uvicorn nexus.api:app --port 8021
```

In a second terminal use a disposable browser session to check the full approval path. Set `BROWSER` to an existing Chromium executable if you prefer to skip the download.

```sh
. .venv/bin/activate
uv pip install playwright
playwright install chromium
python browser.py
```

## How the planner works

1. [FastAPI](nexus/api.py) loads a browser-specific snapshot through [SQLAlchemy](nexus/store.py). Mutations carry the expected revision. The database advances the visitor pointer conditionally, rolling back stale requests. An HTTP-only cookie shares state across tabs. Visitor records expire after an hour and are cleaned up on later loads.
2. [CP-SAT](nexus/planner.py) places whole-hour intervals against [ticket constraints](nexus/domain.py). Eligibility, availability, dependencies, mandatory issues, non-overlap and the deadline are hard constraints. Optional issues can be deferred.
3. Deadline first maximises retained priority, then minimises owner changes. Fewest moves reverses the order. Both prefer earlier starts. Slack measures time from the last scheduled task to the deadline. A separate validator checks the result. The one-second solver budget can expire without an optimum. A conflict set need not be minimal.
4. [React and TypeScript](main.tsx) render the alternatives and a filtered diff. [Briefing roles](nexus/brief.py) use deterministic templates by default. The optional local model benchmark selects approved fact keys. Malformed selections fall back to templates.
5. The [executor](nexus/approval.py) preflights the batch, repeats version and permission checks before individual writes and verifies each result. The demo log covers actions performed by the application.

## Does reserving review time help?

On 64 paired synthetic boards, a noisy estimate reduced capacity overruns from **34 to 12** compared with Jira-only scheduling. Average deferred priority increased from **0.09 to 0.52**. The experiment measures planned capacity and scope. It cannot establish faster delivery or human time savings.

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

## Private integration boundary

The adapters are Python library interfaces separate from the web process. Live tenant onboarding, mapping arbitrary project fields to skills, and persistent private approval hosting remain integration work. Use an authorised sandbox only.

1. Use `async with atlassian(bearer, cloud_id) as call` from [providers](nexus/providers.py), then `await backlog(call, project)`. Pass returned issue keys into `signals(client, "org/repo", keys, verified)`. Use a GitHub httpx client with API base URL and read-only permissions. Supply verified login-to-account IDs. Unmapped individuals remain unknown, and team requests stay separate. A failed or truncated GitHub read discards partial results. Check `fresh` before use. Check failures are contextual evidence only.
2. For an isolated Jira test project, [Sandbox](nexus/approval.py) takes the MCP call, a Jira REST client authenticated as the same reviewer, a project key and allowlisted account IDs. Use `await sandbox.read(key)` for old account and updated timestamp. A private host must authenticate the reviewer, persist a one-use grant and audit trail, then invoke `execute(grant, reviewer, sandbox.read, sandbox.allowed, sandbox.assign)`. Never accept caller-created grants. See [the mocked contract](tests/test_approval.py). Keep all provider data and tokens outside this repository and public deployment.

### Connector checks

| Surface | Evidence and remaining limits |
|---|---|
| PostgreSQL and browser (29 December 2026) | 20 automated tests passed against local PostgreSQL. Production frontend built. Chromium walkthrough confirmed stale stop, reapproval and completion. Mobile layout inspected at 390px. |
| GitHub REST | Public unauthenticated GETs succeeded on eight open-PR pages of apache/kafka. KAFKA-21868 matched [PR 24769](https://github.com/apache/kafka/pull/24769). Requested reviewers and checks for head 2e0cef9ea9ff returned HTTP 200 with zero individuals, teams and runs. Nonempty lists, stale heads, outages and verified mappings covered by fixtures only. |
| Jira MCP and REST | Mocked pagination, permission, sandbox edit and read-back. Live verification pending. Public fallback uses isolated simulated Jira. |
| Ollama | Local Qwen comparison completed on four synthetic boards. The browser uses deterministic templates. |
| Hosting | [Compose and browser CI passed](https://github.com/sidg2hp/nexus-agile/actions/runs/52359733464) with 8 s readiness and 121.9 MiB application peak. Render Free and Neon Free passed the browser flow for stale approvals and successful replanning. Resetting one browser left another visitor’s state intact. |

## Hosting and troubleshooting

The [Docker image](Dockerfile) serves a Vite production build and API on one origin. The [Render service](render.yaml) uses one worker in Singapore and a separate Neon Free database. Automatic deployment is disabled. Configure a TLS-enabled PostgreSQL `DATABASE_URL` and set `HTTPS_ONLY=1` behind HTTPS. The cookie is demo identity. A private installation would require independent reviewer authentication, tenant onboarding and a durable private approval store.

| Symptom | Action |
| --- | --- |
| Board unavailable or expired | Reload to read the latest revision. Tabs share the same visitor cookie. |
| Solver time limit reached | Retry **Replan** or loosen the deadline. A time limit leaves feasibility unresolved. |
| HTTP 429 | Wait a minute. Each process allows 90 API calls per client address per minute. A proxy can group visitors. |
| Hosted service unavailable | Allow for [free-tier sleep](https://render.com/docs/free), then check `/health` and the browser path. Use the video or local setup during an outage. |

[CI](.github/workflows/check.yml) runs the test suite and benchmark, builds the Compose stack and checks the browser workflow with a 512 MiB application limit. To verify a hosted revision run `APP_URL=https://nexus-agile.onrender.com python browser.py`. Roll back to a compatible image and restore a database backup if necessary.
