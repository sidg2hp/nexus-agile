import os
import time
from collections import Counter
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import store
from .approval import execute
from .brief import coordinate
from .domain import Board, skills, sprint, urgent
from .planner import solve
from .providers import sample


@asynccontextmanager
async def lifespan(app):
    store.schema.create_all(store.engine)
    yield


app = FastAPI(lifespan=lifespan)
hits = Counter()
minute = 0


@app.middleware("http")
async def limit(request, call_next):
    global minute
    if request.url.path.startswith("/api"):
        now = int(time.time() / 60)
        if now != minute:
            hits.clear()
            minute = now
        address = request.client.host
        hits[address] += 1
        if hits[address] > 90:
            return Response(status_code=429)
        if request.method == "POST" and request.headers.get("x-board") != "1":
            return Response(status_code=403)
    res = await call_next(request)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Frame-Options"] = "DENY"
    return res


def initial():
    return dict(
        board=Board().model_dump(),
        owners={t.key: t.owner for t in sprint + [urgent]},
        versions={t.key: 1 for t in sprint + [urgent]},
        grant=None,
        outcome=None,
    )


def compare(state):
    board = Board(**state["board"])
    return [
        solve(
            board.tickets(),
            board.starts(),
            board.deadline,
            stable,
            owners=state["owners"],
        )
        for stable in (False, True)
    ]


def view(db, sid, revision, state):
    plans = compare(state)
    tickets = Board(**state["board"]).tickets()
    grant = state["grant"]
    return dict(
        board=state["board"],
        owners=state["owners"],
        versions=state["versions"],
        outcome=state["outcome"],
        grant={key: grant[key] for key in ("changes", "expires", "index")}
        if grant
        else None,
        revision=revision,
        tickets=tickets,
        plans=plans,
        briefs=[coordinate(tickets, p) for p in plans],
        skills=skills,
        signal=sample,
        events=store.history(db, sid),
    )


@app.get("/health")
def health():
    return {"mode": "simulation"}


@app.get("/api")
def load(request: Request, response: Response):
    sid = request.cookies.get("visitor")
    with store.engine.begin() as db:
        store.cleanup(db)
        current = store.read(db, sid)
        if not current:
            sid = store.token()
            state = initial()
            current = store.save(db, sid, state), state
            response.set_cookie(
                "visitor",
                sid,
                max_age=3600,
                httponly=True,
                samesite="strict",
                secure=os.getenv("HTTPS_ONLY") == "1",
            )
            store.log(db, sid, "Sprint loaded")
        return view(db, sid, *current)


class Action(BaseModel):
    op: Literal["reset", "plan", "approve", "apply", "edit"]
    revision: str
    board: Board | None = None
    key: str | None = None
    index: Literal[0, 1] = 0
    diff: list[dict] = []
    failure: Literal["none", "timeout", "partial", "denied"] = "none"


@app.post("/api")
async def update(action: Action, request: Request):
    sid = request.cookies.get("visitor")
    with store.engine.begin() as db:
        current = store.read(db, sid)
        if not current or current.revision != action.revision:
            raise HTTPException(409, "Snapshot changed. Reload the board.")
        state = current.state
        grant = state["grant"]
        details = {}
        if action.op == "reset":
            state = initial()
            message = "Board reset"
        elif action.op == "plan" and action.board:
            state.update(board=action.board.model_dump(), grant=None, outcome=None)
            message = "Replanned"
            details = state["board"]
        elif action.op == "approve" and not grant:
            changes = compare(state)[action.index].get("changes")
            if not changes or changes != action.diff:
                raise HTTPException(409, "Proposal changed")
            state["grant"] = dict(
                changes=changes,
                snapshot=current.revision,
                reviewer=sid,
                expires=int(time.time()) + 300,
                versions=state["versions"].copy(),
                index=action.index,
            )
            state["outcome"] = None
            message = "Assignee changes approved"
            details = dict(changes=changes, snapshot=current.revision)
        elif action.op == "edit" and grant:
            k = action.key or grant["changes"][0]["key"]
            if k not in {change["key"] for change in grant["changes"]}:
                raise HTTPException(400, "Select an issue in this approval.")
            state["versions"][k] += 1
            message = f"{k} edited in simulated Jira"
        elif action.op == "apply" and grant:

            async def read(k):
                return state["owners"][k], state["versions"][k]

            async def allowed(k, n):
                return n in skills and action.failure != "denied"

            async def assign(k, n):
                if action.failure == "partial" and k != grant["changes"][0]["key"]:
                    raise ConnectionError
                state["owners"][k] = n
                state["versions"][k] += 1
                if action.failure == "timeout":
                    raise TimeoutError

            details = await execute(grant, sid, read, allowed, assign)
            state.update(outcome=details, grant=None)
            message = details["status"]
        else:
            raise HTTPException(409, "Replan and review first.")
        revision = store.save(db, sid, state, action.revision)
        store.log(db, sid, message, **details)
        return view(db, sid, revision, state)


if os.path.isdir("dist"):
    app.mount("/", StaticFiles(directory="dist", html=True))
