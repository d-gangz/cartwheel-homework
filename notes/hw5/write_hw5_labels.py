"""Write the HW5 label file (1 = Pass, 0 = Fail) with evidence for each conversation.

Inputs: the course labels (analysis/state_hw5/labels, 1 = Fail), notes/hw5/label_changes.jsonl,
notes/hw5/reading_notes.jsonl, and the code check in check_rules.py.
Output: analysis/state_hw5/hw5_labels/uninformative_response.jsonl (overwritten each run).
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from build_reference_viewer import build
from check_rules import final_reply, POLICY, PROD_STORE

ROOT = HERE.parent.parent
COURSE = ROOT / "analysis/state_hw5/labels/uninformative_response.jsonl"
OUT = ROOT / "analysis/state_hw5/hw5_labels/uninformative_response.jsonl"
SCREENED = {"full-004", "full-026", "full-058", "full-073", "full-045"}  # kept Fail after Q143-Q146
EARLY_READ = {"full-019": "Student agrees Fail: product and store IDs are clutter for a shopper (F3).",
              "full-028": "Agent stopped (MaxTurnsExceeded); no final reply (F5)."}

def main():
    course = {json.loads(l)["trace_id"]: json.loads(l) for l in open(COURSE)}
    changes = {json.loads(l)["scenario_id"]: json.loads(l) for l in open(HERE / "label_changes.jsonl")}
    notes = {json.loads(l)["scenario_id"]: json.loads(l)["note"] for l in open(HERE / "reading_notes.jsonl")}
    rows, review = [], {}
    for c in build()["conversations"]:
        sid = c["scenario_id"]
        tids = [t["trace_id"] for t in c["turns"] if t["trace_id"] in course]
        assert len(tids) == 1, sid
        tid = tids[0]
        course_verdict = "Fail" if course[tid]["label"] == 1 else "Pass"
        ch = changes.get(sid)
        verdict = ch["student_label"] if ch else course_verdict
        reply = final_reply(c)
        rules = []
        if not reply.strip():
            rules.append("F5")
        if POLICY.search(reply):
            rules.append("F6")
        if c["role"] == "shopper" and PROD_STORE.search(reply):
            rules.append("F3")
        if ch and ch["student_label"] != course_verdict:
            how = "changed by student"
        elif sid in notes or sid in EARLY_READ:
            how = "read by student"
        elif sid in SCREENED:
            how = "screened by agent, kept by student"
        elif rules:
            how = "course label, code rule agrees"
        else:
            how = "course label, not re-checked"
        review[how] = review.get(how, 0) + 1
        rows.append({
            "trace_id": tid,
            "label": 1 if verdict == "Pass" else 0,
            "verdict": verdict,
            "scenario_id": sid,
            "course_label": course_verdict,
            "review": how,
            "code_rules_fired": rules,
            "evidence": (ch["reason"] if ch else None) or notes.get(sid) or EARLY_READ.get(sid),
            "source": "human",
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print("wrote", len(rows), "rows to", OUT.relative_to(ROOT))
    print("Pass", sum(r["label"] for r in rows), "Fail", sum(1 - r["label"] for r in rows))
    print(review)

if __name__ == "__main__":
    main()
