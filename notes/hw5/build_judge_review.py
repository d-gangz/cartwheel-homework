"""Build a static, read-only page to inspect one judge version against the student's labels.

Reads (never writes) the reference conversations (through build_reference_viewer.build),
the student's HW5 labels, the splits, one judge record and its dev report:
  analysis/state_hw5/hw5_labels/uninformative_response.jsonl
  analysis/state_hw5/splits.json
  analysis/state_hw5/judges/<judge_id>.json
  analysis/report/dev-<judge_id>.json
Writes: notes/hw5/judge_review_<judge_id>.html (self-contained; open it in a browser).

Only dev traces are shown. Test traces are never shown (the judge is not frozen).

Run: uv run python notes/hw5/build_judge_review.py uninformative_response-v0
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from notes.hw5.build_reference_viewer import REPO, TEMPLATE, build

MODE = "uninformative_response"


def _rules(v) -> list:
    """code_rules_fired is a list in some rows and a JSON string in others."""
    return v if isinstance(v, list) else json.loads(v or "[]")


def build_review(judge_id: str) -> dict:
    data = build()
    labels = {}
    for line in (REPO / f"analysis/state_hw5/hw5_labels/{MODE}.jsonl").read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            labels[row["trace_id"]] = row
    dev = set(json.loads((REPO / "analysis/state_hw5/splits.json").read_text())[MODE]["dev"])
    judge = json.loads((REPO / f"analysis/state_hw5/judges/{judge_id}.json").read_text())
    report = json.loads((REPO / f"analysis/report/dev-{judge_id}.json").read_text())
    h = judge["prompt_hash"]
    preds, crits = judge["predictions"][h], judge["critiques"][h]

    convs = []
    for c in data["conversations"]:
        tid = c["id"]
        if tid not in dev:
            continue
        lab = labels[tid]
        mine = lab["verdict"]
        jv = "Pass" if int(preds[tid]) == 1 else "Fail"  # HW5 convention: 1 = Pass
        c["verdict"] = mine  # the list badge shows the student's label
        c["review"] = {
            "mine": mine,
            "course": lab.get("course_label"),
            "rules": _rules(lab.get("code_rules_fired")),
            "evidence": lab.get("evidence") or "",
            "judge": jv,
            "critique": crits.get(tid, ""),
            # Pass is the positive class: missed failure = judge Pass on a Fail (FP).
            "kind": "agree" if jv == mine else ("missed failure (FP)" if jv == "Pass" else "false alarm (FN)"),
        }
        convs.append(c)
    assert len(convs) == len(dev), (len(convs), len(dev))
    assert sum(c["review"]["kind"] != "agree" for c in convs) == len(report["disagreements"])
    data["conversations"] = convs
    data["reading_set"] = []
    data["judge"] = {
        "id": judge_id,
        "model": judge["model"],
        "prompt": judge["prompt_text"],
        "metrics": {k: report[k] for k in ("tp", "fn", "fp", "tn", "tpr", "tnr", "tpr_interval", "tnr_interval", "agreement")},
    }
    return data


def main() -> None:
    judge_id = sys.argv[1] if len(sys.argv) > 1 else f"{MODE}-v0"
    data = build_review(judge_id)
    out = Path(__file__).with_name(f"judge_review_{judge_id}.html")
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    out.write_text(html)
    convs = data["conversations"]
    dis = [c for c in convs if c["review"]["kind"] != "agree"]
    print(f"wrote {out.relative_to(REPO)}: {len(convs)} dev conversations, {len(dis)} disagreements "
          f"({sum('FP' in c['review']['kind'] for c in dis)} missed failures, "
          f"{sum('FN' in c['review']['kind'] for c in dis)} false alarms)")


if __name__ == "__main__":
    main()
