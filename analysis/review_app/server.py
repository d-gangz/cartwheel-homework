"""HW4 review app server (Python standard library only).

Run from the repository root:

    uv run --env-file .env python -m analysis.review_app.server            # live Langfuse
    uv run python -m analysis.review_app.server --source export            # offline backup

Then open http://localhost:8030.

Langfuse is the main trace store. The export file (``traces/support_traces.json``)
is only a backup for when Langfuse is down; the source in use shows in the app.

State files (under ``analysis/state/``, the course layout):

- ``annotations.json``  {"annotations": [...]}: open codes (author "human").
  An edit keeps the earlier text in ``history``. Each note saves ``context``:
  the whole highlighted block (tool input and output, or the message text),
  the turn, block, tool and field, so it can be read without the trace.
- ``patterns.json``     {"modes": [...]}: the taxonomy (written by the agent
  after the student decides; the app shows it).
- ``suggestions.json``  [...]: agent search results; the student accepts or
  rejects each one in the app.
- ``sample_manifest.json``: the review batches and why each trace was picked.
- ``labels/<mode>.jsonl``: append-only Pass/Fail labels, 1 = failure present.
  A changed label appends a new row and marks the old one ``superseded_by``.
  Each saved label is also written to Langfuse as a score named after the mode.
"""

from __future__ import annotations

import argparse
import json
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from analysis.helpers import _state
from analysis.review_app import context as note_context
from analysis.review_app import data as review_data

HERE = Path(__file__).resolve().parent
LOCK = threading.Lock()
DATA: dict[str, Any] = {}

FILES = {
    "annotations": ("annotations.json", {"annotations": []}),
    "patterns": ("patterns.json", {"modes": []}),
    "suggestions": ("suggestions.json", []),
    "manifest": ("sample_manifest.json", {}),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read(name: str) -> Any:
    filename, default = FILES[name]
    return _state.read_json(_state.state_path(filename), default=default)


def _write(name: str, payload: Any) -> None:
    _state.write_json(_state.state_path(FILES[name][0]), payload)


# ---------------------------------------------------------------------------
# labels
# ---------------------------------------------------------------------------

def _label_rows(mode: str) -> list[dict[str, Any]]:
    return _state.read_jsonl(_state.state_path("labels", f"{mode}.jsonl"))


def _live_labels(mode: str) -> dict[str, int]:
    live: dict[str, int] = {}
    for row in _label_rows(mode):
        if not row.get("superseded_by"):
            live[row["trace_id"]] = int(row["label"])
    return live


def _save_label(trace_id: str, mode: str, label: int) -> dict[str, Any]:
    """Append a label; supersede the earlier live one; write the Langfuse score."""
    path = _state.state_path("labels", f"{mode}.jsonl")
    rows = _label_rows(mode)
    new_id = f"{trace_id}#{len([r for r in rows if r['trace_id'] == trace_id])}"
    changed = False
    for row in rows:
        if row["trace_id"] == trace_id and not row.get("superseded_by"):
            if int(row["label"]) == label:
                return {"saved": False, "reason": "unchanged"}
            row["superseded_by"] = new_id
            changed = True
    rows.append({"trace_id": trace_id, "label": label, "source": "human", "ts": _now(), "label_id": new_id})
    _state.write_jsonl(path, rows) if changed else _state.append_jsonl(path, rows[-1])

    result: dict[str, Any] = {"saved": True, "langfuse": "not configured"}
    if DATA.get("source") == "langfuse":
        from analysis.helpers import langfuse_io

        if langfuse_io.is_configured():
            try:
                langfuse_io.write_label_score(trace_id, mode, label, comment="HW4 human label")
                result["langfuse"] = "score written"
            except Exception as exc:  # report, do not hide, a failed canonical write
                result["langfuse"] = f"FAILED: {exc}"
    else:
        result["langfuse"] = "skipped (offline backup source)"
    return result


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:  # quiet
        return

    def _json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> Any:
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length) or b"null")

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(self.path.split("?", 1)[0])
        if path in ("/", "/index.html"):
            body = (HERE / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/status":
            self._json({"source": DATA["source"], "loaded_at": DATA["loaded_at"],
                        "conversations": len(DATA["conversations"])})
        elif path == "/api/conversations":
            self._json([
                {"id": c["id"], "scenario_id": c["scenario_id"], "role": c["role"],
                 "intent": c["scenario"]["dimensions"]["intent"], "group": c["scenario"]["group"],
                 "turns": len(c["turns"])}
                for c in DATA["conversations"]
            ])
        elif path.startswith("/api/conversation/"):
            cid = path.rsplit("/", 1)[1]
            conv = DATA["by_id"].get(cid) or DATA["by_scenario"].get(cid)
            self._json(conv if conv else {"error": "not found"}, 200 if conv else 404)
        elif path == "/api/spec":
            self._json({"text": review_data.SPEC.read_text()})
        elif path == "/api/labels":
            modes = [m["name"] for m in _read("patterns").get("modes", [])]
            self._json({m: _live_labels(m) for m in modes})
        elif path.startswith("/api/") and path[5:] in FILES:
            self._json(_read(path[5:]))
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        path = unquote(self.path.split("?", 1)[0])
        body = self._body()
        with LOCK:
            if path == "/api/annotations":
                self._json(_save_annotation(body))
            elif path == "/api/annotations/delete":
                self._json(_delete_annotation(body["id"]))
            elif path == "/api/suggestions/decide":
                self._json(_decide_suggestion(body))
            elif path == "/api/labels":
                self._json(_save_label(body["trace_id"], body["mode"], int(body["label"])))
            else:
                self._json({"error": "not found"}, 404)


def _save_annotation(ann: dict[str, Any]) -> dict[str, Any]:
    """Create or edit one annotation. Edits keep the earlier text in history."""
    store = _read("annotations")
    items = store.setdefault("annotations", [])
    if ann.get("id"):
        for existing in items:
            if existing["id"] == ann["id"]:
                if existing.get("note") != ann.get("note"):
                    existing.setdefault("history", []).append(
                        {"note": existing.get("note"), "at": existing.get("updated_at")}
                    )
                    existing["note"] = ann.get("note")
                    existing["updated_at"] = _now()
                _write("annotations", store)
                return existing
    conv = DATA["by_id"][ann["trace_id"]]
    record = {
        "id": uuid.uuid4().hex[:12],
        "trace_id": ann["trace_id"],
        "scenario_id": conv["scenario_id"],
        "turn_trace_id": conv["trace_ids"][ann.get("turn", 0)] if ann.get("kind") == "note" else None,
        "author": "human",
        "kind": ann.get("kind", "note"),  # "note" or "no_failure"
        "note": ann.get("note", ""),
        "quote": ann.get("quote"),
        "anchor": ann.get("anchor"),  # {"path": "t0.i2.out:orders[0].product_id", "start": n, "end": n}
        # The whole highlighted block, so the note can be read without the trace (see context.py).
        "context": note_context.build(conv, ann.get("anchor")) if ann.get("kind", "note") == "note" else None,
        "batch": ann.get("batch"),
        "created_at": _now(),
        "updated_at": _now(),
    }
    items.append(record)
    _write("annotations", store)
    return record


def _delete_annotation(ann_id: str) -> dict[str, Any]:
    """Delete only an annotation created by mistake; the deletion is logged."""
    store = _read("annotations")
    keep, removed = [], None
    for a in store.get("annotations", []):
        if a["id"] == ann_id:
            removed = a
        else:
            keep.append(a)
    store["annotations"] = keep
    if removed:
        store.setdefault("deleted", []).append({**removed, "deleted_at": _now()})
    _write("annotations", store)
    return {"deleted": bool(removed)}


def _decide_suggestion(body: dict[str, Any]) -> dict[str, Any]:
    items = _read("suggestions")
    for s in items:
        if s["id"] == body["id"]:
            s["status"] = body["decision"]  # "accepted" or "rejected"
            s["decision_reason"] = body.get("reason", "")
            s["decided_by"] = "human"
            s["decided_at"] = _now()
            _write("suggestions", items)
            return s
    return {"error": "not found"}


def load(source: str) -> None:
    built = review_data.build(source)
    DATA.update(built)
    DATA["loaded_at"] = _now()
    DATA["by_id"] = {c["id"]: c for c in built["conversations"]}
    DATA["by_scenario"] = {c["scenario_id"]: c for c in built["conversations"]}


def main() -> None:
    parser = argparse.ArgumentParser(description="HW4 review app")
    parser.add_argument("--port", type=int, default=8030)
    parser.add_argument("--source", choices=["langfuse", "export"], default="langfuse")
    args = parser.parse_args()
    source = args.source
    if source == "langfuse":
        from analysis.helpers import langfuse_io

        if not langfuse_io.is_configured():
            raise SystemExit("Langfuse is not configured. Start with: uv run --env-file .env python -m "
                             "analysis.review_app.server  (or --source export as a backup)")
    print(f"Loading conversations from {source} ...", flush=True)
    load(source)
    print(f"Loaded {len(DATA['conversations'])} conversations. Open http://localhost:{args.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
