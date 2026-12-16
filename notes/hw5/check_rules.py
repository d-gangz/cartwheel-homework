"""HW5 Part A: code check of the code-checkable rules (F3, F5, F6) on all 100 labels.

Reads the reference conversations, the course labels and notes/hw5/label_changes.jsonl.
Prints each conversation where a rule fires but the current label is Pass, and each
Pass/Fail count. It does not change any label.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_reference_viewer import build

POLICY = re.compile(r"\b(cw-[a-z0-9-]+|store-[a-z0-9-]+-policy)\b")
PROD_STORE = re.compile(r"\b(product|store)\s*(id|ID|#)|\|\s*Product ID\s*\|", re.I)

def final_reply(c):
    r = [it["text"] for it in c["turns"][-1]["items"] if it["kind"] == "reply"]
    return r[-1] if r else ""

def main():
    convs = build()["conversations"]
    changes = {}
    for line in open(Path(__file__).parent / "label_changes.jsonl"):
        r = json.loads(line)
        changes[r["scenario_id"]] = r["student_label"]
    counts = {"Pass": 0, "Fail": 0}
    rows = []
    for c in convs:
        sid = c["scenario_id"]
        label = changes.get(sid, c["verdict"])
        counts[label] += 1
        reply = final_reply(c)
        fired = []
        if not reply.strip():
            fired.append("F5 no reply")
        m = POLICY.findall(reply)
        if m:
            fired.append("F6 policy ID " + ",".join(sorted(set(m))))
        if c["role"] == "shopper" and PROD_STORE.search(reply):
            fired.append("F3 product/store ID")
        rows.append((sid, c["role"], c["intent"], c["verdict"], label, fired))
    print("Current counts:", counts)
    print("\nRule fires but current label is Pass (conflicts):")
    for r in rows:
        if r[5] and r[4] == "Pass":
            print(" ", r[0], r[1], r[2], "| course", r[3], "| now", r[4], "|", "; ".join(r[5]))
    print("\nNo rule fires and current label is Fail:", sum(1 for r in rows if not r[5] and r[4] == "Fail"),
          "(judgment rules F1/F2/F4; course labels kept, Q131)")
    print("Rule fires and label is Fail:", sum(1 for r in rows if r[5] and r[4] == "Fail"))

if __name__ == "__main__":
    main()
