"""HW5 Part A: code check of the code-checkable rules (F3, F5, F6) on all 100 labels.
F3 and F6 apply to shopper replies only (Q147).

Reads the reference conversations, the course labels and notes/hw5/label_changes.jsonl.
Prints each conversation where a rule fires but the current label is Pass, and each
Pass/Fail count. It does not change any label.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_reference_viewer import build

POLICY = re.compile(r"\b(cw-[a-z0-9-]+|store-[a-z0-9-]+-policy)\b")
# An ID that is shown with a value ("Product ID: 552", "store ID 17") or as a table column.
# Asking the user for an ID ("if you have a product ID") does not count.
PROD_STORE = re.compile(r"\b(product|store)\s*(id|#)\W{0,4}\d|\|\s*(product|store) id\s*\|", re.I)

def final_reply(c):
    r = [it["text"] for it in c["turns"][-1]["items"] if it["kind"] == "reply"]
    return r[-1] if r else ""

def code_rules(c, reply):
    """Code-checkable rules. F3 and F6 apply to shoppers only (Q147); merchants and support may see IDs."""
    fired = []
    if not reply.strip():
        fired.append("F5 no reply")
    if c["role"] == "shopper":
        m = POLICY.findall(reply)
        if m:
            fired.append("F6 policy ID " + ",".join(sorted(set(m))))
        if PROD_STORE.search(reply):
            fired.append("F3 product/store ID")
    return fired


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
        fired = code_rules(c, reply)
        rows.append((sid, c["role"], c["intent"], c["verdict"], label, fired))
    print("Current counts:", counts)
    print("\nRule fires but current label is Pass (conflicts):")
    for r in rows:
        if r[5] and r[4] == "Pass":
            print(" ", r[0], r[1], r[2], "| course", r[3], "| now", r[4], "|", "; ".join(r[5]))
    print("\nNo rule fires and current label is Fail:", sum(1 for r in rows if not r[5] and r[4] == "Fail"),
          "(judgment rules F1/F2/F4; course labels kept, Q131)")
    print("\nStaff reply (merchant/support) shows a policy ID, label Fail, no rule fires (no longer explained by F6):")
    for c in convs:
        sid = c["scenario_id"]
        label = changes.get(sid, c["verdict"])
        r = final_reply(c)
        if c["role"] != "shopper" and POLICY.search(r) and label == "Fail" and not code_rules(c, r):
            print(" ", sid, c["role"], c["intent"], "| course", c["verdict"], "|", len(r.split()), "words")
    print("Rule fires and label is Fail:", sum(1 for r in rows if r[5] and r[4] == "Fail"))

if __name__ == "__main__":
    main()
