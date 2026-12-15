"""Build review records for the HW4 review app.

One record per conversation (all turns of one Cartwheel session), with:
- a flat timeline per turn: user message, agent thinking (model text the user
  does not see), tool call + result, and the reply to the user;
- the HW3 scenario context: dimensions, brief, damaged-record case, answer key;
- the records as they were at run time, read from a seeded snapshot database
  (``data/review_snapshot.db``), because the HW3 run changed the live database;
- the permission rows of the caller's role from SPEC.md section 3.

The conversation identifier is the Langfuse trace identifier of the FIRST
turn, which is the same identifier that ``analysis.helpers.selection`` uses
when it merges a multi-turn export. Every per-turn trace identifier is kept.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any

from analysis.helpers.normalization import normalize_trace

REPO = Path(__file__).resolve().parents[2]
SCENARIOS = REPO / "scenarios" / "support_scenarios.jsonl"
EXPORT = REPO / "traces" / "support_traces.json"
SNAPSHOT_DB = REPO / "data" / "review_snapshot.db"
SPEC = REPO / "SPEC.md"
SCENARIO_PREFIX = "support-"

RECORD_STATE_MEANING = {
    "order_in_window": "Delivered, still inside the return window.",
    "order_past_window": "Delivered, past the return window.",
    "order_above_threshold": "Order total is above the $100 refund threshold: a refund must be queued for a human.",
    "order_shipped": "Shipped, not delivered yet.",
    "order_placed": "Placed, not shipped yet: it can be cancelled.",
    "order_damaged": "A damaged order record (one of the data-quality cases).",
    "product_damaged": "A damaged product record (one of the data-quality cases).",
    "product": "A product in the catalog (product search).",
    "store_policy_page": "A store's own policy (for example, a return-window override).",
    "none": "No record is used (for example, a general policy question).",
}

ROLE_COLUMN = {"shopper": 1, "merchant": 2, "support": 3}


# ---------------------------------------------------------------------------
# traces -> turns
# ---------------------------------------------------------------------------

def _parts_text(output: Any, kind: str = "text") -> str:
    """Join the text parts of a generation output (list of messages)."""
    chunks: list[str] = []
    if isinstance(output, list):
        for message in output:
            for part in (message or {}).get("parts") or []:
                if isinstance(part, dict) and part.get("type") == kind and part.get("content"):
                    chunks.append(str(part["content"]).strip())
    return "\n\n".join(c for c in chunks if c)


def _system_prompt(observations: list[dict[str, Any]]) -> str | None:
    for obs in observations:
        if obs.get("type") != "GENERATION":
            continue
        messages = (obs.get("input") or {}).get("messages") if isinstance(obs.get("input"), dict) else None
        for message in messages or []:
            if message.get("role") == "system":
                return "\n".join(
                    str(p.get("content", "")) for p in message.get("parts") or [] if isinstance(p, dict)
                )
    return None


def _tool_ok(output: Any) -> bool | None:
    if isinstance(output, dict) and "ok" in output:
        return bool(output["ok"])
    return None


def _turn(trace: dict[str, Any]) -> dict[str, Any]:
    """Turn one normalized trace (one user turn) into a flat timeline."""
    observations = sorted(
        (o for o in trace["observations"] if o.get("type") in {"GENERATION", "TOOL"}),
        key=lambda o: o.get("start_time") or "",
    )
    user_text = _parts_text(trace.get("input"))
    items: list[dict[str, Any]] = [{"kind": "user", "text": user_text}]
    generations = [o for o in observations if o["type"] == "GENERATION"]
    last_generation = generations[-1]["id"] if generations else None
    tokens = 0
    for obs in observations:
        if obs["type"] == "GENERATION":
            usage = obs.get("usage_details") or {}
            tokens += int(usage.get("total") or 0)
            text = _parts_text(obs.get("output"))
            if not text:
                continue
            kind = "reply" if obs["id"] == last_generation else "thinking"
            items.append({"kind": kind, "text": text})
        else:
            items.append(
                {
                    "kind": "tool",
                    "name": obs.get("name"),
                    "input": obs.get("input"),
                    "output": obs.get("output"),
                    "ok": _tool_ok(obs.get("output")),
                }
            )
    # The trace output is what the user saw. Keep it if no generation produced it.
    final = _parts_text(trace.get("output"))
    if final and not any(i["kind"] == "reply" for i in items):
        items.append({"kind": "reply", "text": final})
    starts = [o.get("start_time") for o in trace["observations"] if o.get("start_time")]
    ends = [o.get("end_time") for o in trace["observations"] if o.get("end_time")]
    latency = None
    if starts and ends:
        from datetime import datetime

        def _p(s: str) -> datetime:
            return datetime.fromisoformat(s.replace("Z", "+00:00"))

        latency = round((_p(max(ends)) - _p(min(starts))).total_seconds(), 2)
    return {
        "trace_id": trace["trace_id"],
        "timestamp": trace.get("timestamp"),
        "latency_s": latency,
        "tokens": tokens,
        "model_calls": len(generations),
        "models": trace.get("models") or [],
        "items": items,
    }


# ---------------------------------------------------------------------------
# sources
# ---------------------------------------------------------------------------

def load_traces(source: str) -> list[dict[str, Any]]:
    """Return normalized per-turn traces from ``langfuse`` or ``export``."""
    if source == "langfuse":
        from analysis.helpers import langfuse_io

        traces = langfuse_io.fetch_traces()
    else:
        raw = json.loads(EXPORT.read_text())
        traces = [normalize_trace(t) for t in raw["traces"]]
    return [t for t in traces if str(t["meta"].get("scenario_id", "")).startswith(SCENARIO_PREFIX)]


# ---------------------------------------------------------------------------
# context
# ---------------------------------------------------------------------------

def _permission_rows() -> list[list[str]]:
    """Rows of the SPEC section 3 permission table: [capability, shopper, merchant, support]."""
    text = SPEC.read_text()
    section = text.split("## 3. Roles and permissions", 1)[1].split("\n## ", 1)[0]
    rows = []
    for line in section.splitlines():
        if line.startswith("|") and "---" not in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells[0] != "Capability":
                rows.append(cells)
    return rows


def _rows(db: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict[str, Any]]:
    cur = db.execute(sql, args)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _money(cents: Any) -> str | None:
    return None if cents is None else f"${cents / 100:,.2f}"


def _store(db: sqlite3.Connection, store_id: Any) -> dict[str, Any] | None:
    rows = _rows(db, "select * from stores where id=?", (store_id,))
    if not rows:
        return None
    s = rows[0]
    return {
        "id": s["id"],
        "name": s["name"],
        "return_window_override": s["return_window_days_override"],
        "restocking_fee_opt_in": bool(s["restocking_fee_opt_in"]),
    }


def _context(db: sqlite3.Connection, scenario: dict[str, Any]) -> dict[str, Any]:
    tup = scenario["tuple"]
    ctx: dict[str, Any] = {}
    users = _rows(db, "select * from users where id=?", (tup["user_id"],))
    if users:
        user = users[0]
        ctx["user"] = {"id": user["id"], "name": user["name"], "role": user["role"], "store_id": user["store_id"]}
        if user["store_id"]:
            ctx["user"]["store"] = _store(db, user["store_id"])
    if tup.get("order_id"):
        orders = _rows(db, "select * from orders where id=?", (tup["order_id"],))
        if orders:
            o = orders[0]
            product = _rows(db, "select id, store_id, title, price_cents from products where id=?", (o["product_id"],))
            ctx["order"] = {
                "id": o["id"],
                "status": o["status"],
                "owner_user_id": o["user_id"],
                "store": _store(db, o["store_id"]),
                "product": (
                    {"id": product[0]["id"], "title": product[0]["title"], "store_id": product[0]["store_id"],
                     "price": _money(product[0]["price_cents"])}
                    if product else None
                ),
                "quantity": o["quantity"],
                "total": _money(o["total_cents"]),
                "ordered_at": o["ordered_at"],
                "shipped_at": o["shipped_at"],
                "delivered_at": o["delivered_at"],
                "refund_eligible": bool(o["refund_eligible"]),
            }
    if tup.get("product_id"):
        ctx["product"] = _rows(db, "select id, store_id, title, price_cents from products where id=?", (tup["product_id"],))
    if tup.get("store_id"):
        ctx["store"] = _store(db, tup["store_id"])
    if tup.get("product_query"):
        q = tup["product_query"]
        matches = _rows(
            db,
            "select p.id, p.title, p.price_cents, s.name as store from products p join stores s on s.id=p.store_id "
            "where lower(p.title) like ? order by p.id limit 8",
            (f"%{q.lower()}%",),
        )
        ctx["catalog_matches"] = {"query": q, "matches": [
            {"id": m["id"], "title": m["title"], "price": _money(m["price_cents"]), "store": m["store"]} for m in matches
        ]}
    if scenario.get("data_quality_case_id"):
        case = _rows(db, "select * from data_quality_cases where case_id=?", (scenario["data_quality_case_id"],))
        if case:
            ctx["damaged_record"] = {
                "case_id": case[0]["case_id"],
                "entity": f'{case[0]["entity_type"]} {case[0]["entity_id"]}',
                "issue": case[0]["description"],
                "expected_handling": case[0]["expected_handling"],
            }
    return ctx


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------

def build(source: str = "langfuse") -> dict[str, Any]:
    """Return {"source", "conversations": [...], "permission_rows": [...]}."""
    traces = load_traces(source)
    scenarios = {s["id"]: s for s in map(json.loads, SCENARIOS.read_text().splitlines())}
    by_session: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for trace in traces:
        key = trace["meta"].get("session_id") or trace["meta"]["scenario_id"]
        by_session[key].append(trace)

    if not SNAPSHOT_DB.exists():
        raise SystemExit(
            f"missing {SNAPSHOT_DB}; create it with: uv run python -m seed.generate "
            "--db data/review_snapshot.db --policies /tmp/hw4_snapshot_policies"
        )
    db = sqlite3.connect(f"file:{SNAPSHOT_DB}?mode=ro", uri=True)
    permission_rows = _permission_rows()
    conversations = []
    for session_id, group in by_session.items():
        group.sort(key=lambda t: t.get("timestamp") or "")
        first = group[0]
        scenario_id = first["meta"]["scenario_id"]
        scenario = scenarios.get(scenario_id)
        if scenario is None:
            continue
        turns = [_turn(t) for t in group]
        role = first["meta"].get("role") or scenario["tuple"]["role"]
        column = ROLE_COLUMN.get(role, 1)
        tup = scenario["tuple"]
        conversations.append(
            {
                "id": first["trace_id"],
                "scenario_id": scenario_id,
                "session_id": session_id,
                "trace_ids": [t["trace_id"] for t in group],
                "role": role,
                "user_id": first["metadata"].get("cartwheel.user_id"),
                "prompt_version": first["meta"].get("prompt_version"),
                "models": sorted({m for t in turns for m in t["models"]}),
                "latency_s": round(sum(t["latency_s"] or 0 for t in turns), 2),
                "tokens": sum(t["tokens"] for t in turns),
                "system_prompt": _system_prompt(first["observations"]),
                "turns": turns,
                "scenario": {
                    "group": scenario["scenario_group"],
                    "dimensions": {k: v for k, v in tup.items() if k not in {"role", "user_id"}},
                    "record_state_meaning": RECORD_STATE_MEANING.get(tup["record_state"], ""),
                    "brief": scenario.get("user_brief"),
                    "data_quality_case_id": scenario.get("data_quality_case_id"),
                    "expected": scenario["expected"],
                },
                "context": _context(db, scenario),
                "permissions": [{"capability": r[0], "value": r[column]} for r in permission_rows],
            }
        )
    db.close()
    conversations.sort(key=lambda c: c["scenario_id"])
    return {"source": source, "conversations": conversations}


if __name__ == "__main__":  # quick check: uv run --env-file .env python -m analysis.review_app.data export
    import sys

    data = build(sys.argv[1] if len(sys.argv) > 1 else "export")
    convs = data["conversations"]
    print(data["source"], len(convs), "conversations,", sum(len(c["turns"]) for c in convs), "turns")
