"""Constrained extractive agents. Models can select evidence IDs only."""

from collections import Counter
import json
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence: list[str]


class Note(BaseModel):
    role: Literal["Backlog", "Dependencies", "Risk", "Stand-up"]
    mode: str
    lines: dict[str, str]
    disagreement: bool = False


def coordinate(tickets, result, model=None, single=False):
    plan = result.get("plan", {})
    facts = {
        "Backlog": {
            t.key: f"Confirm {t.hours}h of {t.skill} work before release."
            for t in tickets
            if t.mandatory
        },
        "Dependencies": {
            t.key: "Starts after " + ", ".join(t.after) for t in tickets if t.after
        },
        "Risk": {t.key: "Outside this schedule." for t in tickets if t.key not in plan},
        "Stand-up": {
            k: f"{r['owner']} · hours {r['start']}–{r['end']}" for k, r in plan.items()
        },
    }
    if plan and not facts["Risk"]:
        facts["Risk"] = {
            k: "Finishes at release."
            for k, r in plan.items()
            if result["slack"] == 0 and r["end"] == max(x["end"] for x in plan.values())
        }
    out = []
    combined = {
        f"{role}/{k}": v for role, rows in facts.items() for k, v in rows.items()
    }

    def choose(data):
        schema = Choice.model_json_schema()
        schema["properties"]["evidence"].update(
            minItems=1,
            maxItems=min(len(data), 8 if single else 2),
            items={"type": "string", "enum": list(data)},
        )
        response = httpx.post(
            "http://127.0.0.1:11434/api/generate",
            json=dict(
                model=model,
                stream=False,
                options={"temperature": 0, "seed": 42, "num_predict": 192},
                format=schema,
                prompt="Return JSON with an evidence array of unique keys. Select one or two "
                "urgent keys for each represented role. Preserve exact keys. "
                + json.dumps(data),
            ),
            timeout=30,
        )
        response.raise_for_status()
        ids = Choice.model_validate_json(response.json()["response"]).evidence
        if not ids or len(ids) != len(set(ids)) or set(ids) - data.keys():
            raise ValueError("Missing, duplicate or unknown claim")
        counts = Counter(k.split("/", 1)[0] if single else "role" for k in ids)
        if max(counts.values()) > 2:
            raise ValueError("Too many claims for a role")
        return ids

    previous = None
    for role, rows in facts.items():
        mode = "Template"
        selected = rows
        if model and rows:
            try:
                if single:
                    if previous is None:
                        previous = []
                        previous = choose(combined)
                    ids = [k for k in rows if f"{role}/{k}" in previous]
                    if not ids:
                        raise ValueError
                else:
                    ids = choose(rows)
                selected = {k: rows[k] for k in ids}
                mode = model
            except (ValueError, KeyError, TypeError, httpx.HTTPError):
                mode = "Template (model unavailable or invalid)"
        out.append(
            Note(role=role, mode=mode, lines=selected, disagreement=selected != rows)
        )
    return out
