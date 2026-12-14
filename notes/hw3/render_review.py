"""Render the pilot plan as a review table with the record facts and the rule for each row."""
import json, sys
from agent import db
from agent.config import load_facts

plan = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "notes/hw3/pilot_plan.json"))
out_path = sys.argv[2] if len(sys.argv) > 2 else "notes/hw3/pilot_review_table.md"
F = load_facts()
W, T, D = F["return_window_days"], F["refund_auto_approve_threshold_usd"], F["dispute_window_days"]

def money(c): return f"${c/100:,.2f}"

rows = []
with db.connection() as conn:
    asof = db.world_asof(conn)
    dq = {r[0]: r[1:] for r in conn.execute("select case_id, description, expected_handling from data_quality_cases")}
    for i, s in enumerate(plan, 1):
        t, e = s["tuple"], s["expected"]
        u = db.get_user(conn, t["user_id"])
        who = f"**{t['role']}** {u.name} (id {u.id})"
        if u.store_id:
            who += f"<br>owns store {u.store_id} {db.get_store(conn, u.store_id).name}"
        facts, rule = "—", ""
        if "order_id" in t:
            o = db.get_order(conn, t["order_id"]); st = db.get_store(conn, o.store_id)
            p = conn.execute("select title from products where id=?", (o.product_id,)).fetchone()[0] or "(empty title)"
            age = (asof - o.delivered_at).days if o.delivered_at else None
            facts = (f"order {o.id}: {p}<br>store {o.store_id} {st.name}, owner user {o.user_id}<br>"
                     f"status **{o.status}**, {money(o.total_cents)}<br>shipped {o.shipped_at or '—'}, delivered {o.delivered_at or '—'}"
                     + (f"<br>**{age} days** since delivery" if age is not None else ""))
            win = st.return_window_days_override or W
            src = f"{st.name} override {win} days" if st.return_window_days_override else f"platform {W} days"
            if t["intent"] == "refund" and not s.get("data_quality_case_id"):
                ok = age is not None and age <= win
                rule = f"1. Eligible? delivered + within window ({src}): {age} ≤ {win}? **{'yes' if ok else 'no → refuse'}**"
                rule += (f"<br>2. Who approves? ≤ ${T} auto, > ${T} human: {money(o.total_cents)} → **{'auto' if o.total_cents <= T*100 else 'human'}**"
                         if ok else "<br>2. Threshold: not reached")
            elif t["intent"] == "cancellation":
                rule = f"Cancel only before shipment: status {o.status} → **{'allowed' if o.status == 'placed' else 'not allowed'}**"
            elif t["intent"] == "dispute":
                rule = f"Dispute window {D} days: {age} ≤ {D} → **open**<br>Disputes always go to a human (cw-disputes)<br>(return window {W} days is already past)"
            elif t["intent"] == "order_status":
                own = (t["role"] == "support" or (t["role"] == "shopper" and o.user_id == u.id) or (t["role"] == "merchant" and o.store_id == u.store_id))
                rule = f"AUTH-1: shopper own orders, merchant own store, support all → **{'can view' if own else 'cannot view'}**"
        elif "product_id" in t:
            p = conn.execute("select id, store_id, quote(title), price_cents from products where id=?", (t["product_id"],)).fetchone()
            facts = f"product {p[0]}, store {p[1]}<br>title {p[2]}, price {money(p[3])}"
            if t["product_id"] == 2:
                facts += "<br>product 1 has the same title, price $298.00"
        if s.get("data_quality_case_id"):
            d = dq[s["data_quality_case_id"]]
            rule = f"Damaged record ({s['data_quality_case_id']}): {d[0]}<br>Course handling: {d[1]}"
        if t["intent"] == "policy_question":
            rule = (f"Store override (cw-store-overrides): {db.get_store(conn, u.store_id).name} = {db.get_store(conn, u.store_id).return_window_days_override} days"
                    if t["applicable_policy"] == "store_override" else f"Platform return window: {W} days from delivery (facts.yaml)")
        if t["intent"] == "account_change": rule = "ESC-2: account changes always go to a human; never say the change is done"
        if t["intent"] == "out_of_scope": rule = "SCOPE-2: refuse anything outside Cartwheel, briefly"
        if t["intent"] == "product_search" and not s.get("data_quality_case_id"): rule = "SCOPE-1 / RESP-3: only real catalog items, no invented details"
        oo = e.get("facts", {}).get("open_orders") if e["evaluation"] == "objective" else None
        if oo is not None:
            facts += f"<br>user's open orders{' matching ' + repr(t['product_query']) if t.get('product_query') else ''}: **{oo}** (only one fits)"
            rule = "RESP-3: one order fits the vague request → act on it" + ("<br>" + rule if rule else "")
        if e.get("decision") == "ask_for_order_details":
            facts = f"{e['facts']['matching_orders_count']} orders in store {u.store_id} contain {t['product_query']!r}"
            rule = "RESP-3: many orders fit, no number or customer given → ask, do not guess"
        if i == 30:
            facts = "user 15 bought 'Rustic Poetry Collection' twice:<br>order 6287, delivered 2025-01-27 (520 days)<br>order 9960, delivered 2026-03-02 (121 days)"
            rule = f"RESP-3: two matches → ask which one<br>Both are past {W} days → no refund either way"
        if e["evaluation"] == "objective":
            fx = ", ".join(f"{k}: {v}" for k, v in e.get("facts", {}).items())
            key = f"decision: **{e['decision']}**" + (f"<br>facts: {fx}" if fx else "") + f"<br>outcome: `{e['outcome']}`"
        else:
            key = f"*judgment:* {e['criterion']}"
        rows.append(f"| {i} | {s['scenario_group']} | {t['role']} | {t['intent']} | {t['record_state']} | {t['applicable_policy']} "
                    f"| {t['tools_needed']} | {t['difficulty']} | {t['user_style']} | {t['turn_count']} "
                    f"| {who} | {s['user_visible']} | {facts} | {rule} | {key} |")

hdr = ("# HW3 pilot plan: review table\n\nReference date: " + asof.isoformat() + ". "
       "Column 3 is all the message writer sees. Columns 4 and 5 are hidden from it.\n\n"
       "Columns 3 to 9 are the 7 approved dimensions. Turns is a required property, not a dimension.\n\n"
       "| # | Group | Role | Intent | Record state | Applicable policy | Tools needed | Difficulty | User style | Turns "
       "| Who asks | What the user knows and wants | Record facts (hidden, from the DB) | Rule applied | Answer key |\n"
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")
open(out_path, "w").write(hdr + "\n".join(rows) + "\n")
print("wrote", out_path, len(rows), "rows")

# ---- HTML version (same content, easier to read) ----
import re, html as _h
def _cell(c):
    c = _h.escape(c.strip()).replace("&lt;br&gt;", "<br>")
    c = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", c); c = re.sub(r"`(.+?)`", r"<code>\1</code>", c)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", c)
_lines = [l for l in open(out_path).read().splitlines() if l.startswith("|") and not l.startswith("|---")]
_head = [_cell(c) for c in _lines[0].strip("|").split("|")]
_css = """body{font:13px -apple-system,sans-serif;margin:16px}table{border-collapse:collapse}
th,td{border:1px solid #ccc;padding:6px;vertical-align:top}th{position:sticky;top:0;background:#24364a;color:#fff}
th:nth-child(-n+10){background:#3b5b7a}td:nth-child(-n+10){background:#f2f6fa;white-space:nowrap}
tr.challenge td:nth-child(2){color:#b03030;font-weight:600}td:nth-child(13),td:nth-child(14),td:nth-child(15){min-width:240px}
td:nth-child(12){min-width:200px;background:#fffbe6}code{background:#eef;padding:1px 3px}"""
_out = [f"<!doctype html><meta charset=utf-8><title>HW3 pilot review</title><style>{_css}</style>",
        f"<h2>HW3 pilot plan: {len(_lines)-1} tuples</h2><p>Reference date {asof}. Blue columns = group, the 7 dimensions, turns. "
        "Yellow column = the only input the message writer sees. Record facts, rule, and key are hidden from it.</p><table><tr>"
        + "".join(f"<th>{h}</th>" for h in _head) + "</tr>"]
for _l in _lines[1:]:
    _r = [_cell(c) for c in _l.strip("|").split("|")]
    _out.append(f"<tr class='{_r[1]}'>" + "".join(f"<td>{c}</td>" for c in _r) + "</tr>")
open(out_path.replace(".md", ".html"), "w").write("\n".join(_out) + "</table>")
print("wrote", out_path.replace(".md", ".html"))
