"""Self-contained context for a note: the whole block the reviewer highlighted in.

A note anchor path names the block and the field, so a reader does not need row numbers:

    t0.i1.text                      turn 1, block 2, a message's text
    t0.i2.in:query                  turn 1, block 3, tool input field "query"
    t0.i2.out:orders[0].product_id  turn 1, block 3, tool output field

``build(conv, anchor)`` returns the ``context`` block saved with each note:
the turn trace id, turn and block numbers (1-based), block kind, tool name,
field, the cell value, and ``block_data`` = the whole block (tool input and
output, or the message text). A reader can understand the note from this
alone, and use ``trace_id`` to open the full conversation.

Older notes used row numbers (``t0.i2.out.2``). ``upgrade_path`` turns them into
field paths with the same table layout the app shows. Backfill the saved notes
(the source must be the one the notes were made on; the student uses Langfuse):

    uv run --env-file .env python -m analysis.review_app.context backfill
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

NEW = re.compile(r"^t(\d+)\.i(\d+)\.(text|in|out)(?::(.+))?$")
OLD = re.compile(r"^t(\d+)\.i(\d+)\.(in|out)\.(\d+)$")


def _flatten(obj: Any, prefix: str = "", out: list | None = None) -> list[tuple[str, Any]]:
    """Same rows as the app's flatten(): dotted keys, [i] for list items."""
    out = [] if out is None else out
    if obj is None or not isinstance(obj, (dict, list)):
        out.append((prefix or "value", obj))
    elif isinstance(obj, list):
        if not obj:
            out.append((prefix or "items", "(empty list)"))
        for i, v in enumerate(obj):
            _flatten(v, f"{prefix}[{i}]" if prefix else f"[{i}]", out)
    else:
        if not obj:
            out.append((prefix or "value", "{}"))
        for k, v in obj.items():
            _flatten(v, f"{prefix}.{k}" if prefix else k, out)
    return out


def _table(item: dict, side: str) -> tuple[str, list[tuple[str, Any]]]:
    """The rows the app shows for one side of a tool call, with full field paths."""
    obj = item.get("input") if side == "in" else item.get("output")
    obj = {} if obj is None else obj
    prefix = ""
    if side == "out" and isinstance(obj, dict):
        keys = [k for k in obj if k != "ok"]
        if len(keys) == 1 and isinstance(obj[keys[0]], (dict, list)) and obj[keys[0]] is not None:
            prefix, obj = keys[0], obj[keys[0]]
    rows = [(k, v) for k, v in _flatten(obj) if k != "ok"]
    return prefix, [(_join(prefix, k), v) for k, v in rows]


def _join(prefix: str, key: str) -> str:
    if not prefix:
        return key
    return prefix + key if key.startswith("[") else f"{prefix}.{key}"


def _cell(v: Any) -> str:
    if v is None:
        return "—"
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def upgrade_path(conv: dict, path: str) -> str:
    """Turn an old row-number path into a field path. New paths pass through."""
    m = OLD.match(path)
    if not m:
        return path
    ti, ii, side, row = int(m[1]), int(m[2]), m[3], int(m[4])
    _, rows = _table(conv["turns"][ti]["items"][ii], side)
    return f"t{ti}.i{ii}.{side}:{rows[row][0]}"


def build(conv: dict, anchor: dict | None) -> dict | None:
    """The context block for a note anchored in ``conv``."""
    if not anchor or not anchor.get("path"):
        return None
    m = NEW.match(anchor["path"])
    if not m:
        return None
    ti, ii, side, field = int(m[1]), int(m[2]), m[3], m[4]
    turn = conv["turns"][ti]
    item = turn["items"][ii]
    ctx: dict[str, Any] = {
        "trace_id": turn["trace_id"],
        "turn": ti + 1,
        "block": ii + 1,
        "kind": item["kind"],  # user / thinking / tool / reply
    }
    if item["kind"] == "tool":
        ctx["tool"] = item.get("name")
        ctx["ok"] = item.get("ok")
        ctx["side"] = "input" if side == "in" else "output"
        ctx["field"] = field
        value = dict(_table(item, side)[1]).get(field)
        ctx["value"] = value
        ctx["block_data"] = {"input": item.get("input"), "output": item.get("output")}
    else:
        ctx["block_data"] = {"text": item.get("text")}
    return ctx


def cell_text(conv: dict, path: str) -> str | None:
    """The text shown in the anchored cell or message (to check a note's quote)."""
    m = NEW.match(path)
    if not m:
        return None
    ti, ii, side, field = int(m[1]), int(m[2]), m[3], m[4]
    item = conv["turns"][ti]["items"][ii]
    if side == "text":
        return item.get("text")
    rows = dict(_table(item, side)[1])
    return _cell(rows[field]) if field in rows else None


def backfill(source: str = "langfuse") -> None:
    """Upgrade old anchors and add ``context`` to every saved note. Note text, quote and offsets stay."""
    from analysis.helpers import _state
    from analysis.review_app import data as review_data

    convs = {c["id"]: c for c in review_data.build(source)["conversations"]}
    path = _state.state_path("annotations.json")
    store = _state.read_json(path, default={"annotations": []})
    done, skipped = 0, []
    for a in store.get("annotations", []):
        if a.get("kind") != "note" or not a.get("anchor"):
            continue
        conv = convs[a["trace_id"]]
        new_path = upgrade_path(conv, a["anchor"]["path"])
        text = cell_text(conv, new_path) or ""
        if text[a["anchor"]["start"]:a["anchor"]["end"]] != a.get("quote"):
            skipped.append((a["scenario_id"], a["id"], a["anchor"]["path"], a.get("quote")))
            continue
        a["anchor"]["path"] = new_path
        a["context"] = build(conv, a["anchor"])
        done += 1
    _state.write_json(path, store)
    print(f"{path}: context added to {done} notes; skipped {len(skipped)} (quote does not match the cell)")
    for s in skipped:
        print("  skipped", *s)


if __name__ == "__main__":
    if sys.argv[1:2] == ["backfill"]:
        backfill(sys.argv[2] if len(sys.argv) > 2 else "langfuse")
    else:
        print(__doc__)
