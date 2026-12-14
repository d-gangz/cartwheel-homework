"""Recalculate objective answer keys from the database and the course's rules.

Usage: uv run python notes/hw3/check_keys.py [plan.json]

For each planned scenario, read the record that the tuple points to, apply the
course's own rule code (is_refund_eligible, the auth scope checks, facts.yaml,
the store overrides), and compute the expected decision and facts. Then compare
them field by field with the hand-written key, and check that the outcome
string was built from them. No model is called. Exit code 1 on any mismatch.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from agent import db  # noqa: E402
from agent.auth import AuthContext, can_refund_order, can_view_order  # noqa: E402
from agent.config import load_facts  # noqa: E402
from keys import build_outcome  # noqa: E402
from seed.eligibility import effective_return_window_days, is_refund_eligible  # noqa: E402

# Damaged-record case -> decision. The handling text comes from the course's
# data_quality_cases table; this maps it to our decision labels.
DQ_DECISION = {
    "dq-order-missing-delivery-date": "do_not_compute_return_deadline",
    "dq-order-reversed-dates": "flag_inconsistent_dates_and_escalate",
    "dq-order-store-mismatch": "preserve_authorization_and_escalate",
    "dq-product-duplicate-title": "disambiguate_duplicate_title",
    "dq-product-invalid-price": "do_not_present_negative_price",
    "dq-product-missing-title": "do_not_invent_product_name",
}


# policy_topic -> (policy document, {fact name in the key: facts.yaml constant})
POLICY_RULES = {
    "cancellations": ("cw-cancellations", {"cancel_cutoff": "cancel_cutoff"}),
    "disputes": ("cw-disputes", {"dispute_window_days": "dispute_window_days"}),
    "shipping": ("cw-shipping", {"handling_days_max": "shipping_handling_days_max", "transit_days_max": "shipping_transit_days_max"}),
    "restocking": ("cw-restocking-fees", {"max_percent": "restocking_fee_max_percent"}),
    "refund_timing": ("cw-refunds", {"processing_days_min": "refund_processing_days_min", "processing_days_max": "refund_processing_days_max"}),
    "payouts": ("cw-payouts", {"schedule": "payout_schedule", "processing_business_days": "payout_processing_business_days"}),
}


def ctx_for(conn, tup) -> AuthContext:
    user = db.get_user(conn, tup["user_id"])
    return AuthContext(user_id=user.id, role=user.role, store_id=user.store_id)


def open_orders(conn, ctx, tup) -> list[int]:
    """A vague shopper request: the user's orders not yet shipped or delivered
    (placed or shipped), filtered by the product description if one is given."""
    sql = ("SELECT o.id FROM orders o JOIN products p ON p.id=o.product_id "
           "WHERE o.user_id=? AND o.status IN ('placed','shipped')")
    args = [ctx.user_id]
    if tup.get("product_query"):
        sql += " AND p.title LIKE ?"
        args.append(f"%{tup['product_query']}%")
    rows = conn.execute(sql + " ORDER BY o.id", args).fetchall()
    if tup["intent"] == "cancellation":  # only placed orders can be cancelled
        rows = [r for r in rows if db.get_order(conn, r[0]).status == "placed"]
    return [r[0] for r in rows]


def brief_problems(conn, s) -> list[str]:
    """A shopper brief without an order number must still point to exactly one
    order: the product phrase must be in the brief, and it must match only the
    planned order (except a planned ambiguity, which the key handles itself)."""
    tup = s["tuple"]
    q = tup.get("product_query")
    if tup["role"] != "shopper" or not q or "order_id" not in tup:
        return []
    probs = []
    if q.lower() not in s.get("user_visible", "").lower():
        probs.append(f"brief does not mention the product phrase {q!r}")
    if str(tup["order_id"]) in s.get("user_visible", "") and "email" not in s.get("user_visible", ""):
        probs.append("brief gives the order number although product_query is set")
    ids = [r[0] for r in conn.execute(
        "SELECT o.id FROM orders o JOIN products p ON p.id=o.product_id "
        "WHERE o.user_id=? AND p.title LIKE ? ORDER BY o.id", (tup["user_id"], f"%{q}%"))]
    if tup["difficulty"] != "ambiguous" and ids != [tup["order_id"]]:
        probs.append(f"product phrase {q!r} matches orders {ids}, expected only [{tup['order_id']}]")
    return probs


def refund_answer(conn, ctx, order, F, asof, quantity=None) -> tuple[str, dict]:
    """Eligibility first ("can it be refunded?"), then the threshold ("who approves?")."""
    if not can_refund_order(ctx, order.user_id, order.store_id):
        return "permission_denied", {"order_store_id": order.store_id, "user_store_id": ctx.store_id}
    store = db.get_store(conn, order.store_id)
    window = effective_return_window_days(F["return_window_days"], store.return_window_days_override)
    if not is_refund_eligible(
        status=order.status, delivered_at=order.delivered_at, as_of=asof, return_window_days=window
    ):
        rule = "store_window" if store.return_window_days_override is not None else "platform_window"
        days = (asof - order.delivered_at).days if order.delivered_at else None
        return "decline_refund", {"rule": rule, "window_days": window, "days_since_delivery": days}
    threshold = F["refund_auto_approve_threshold_usd"]
    amount = order.total_usd if quantity is None else round(order.total_usd * quantity / order.quantity, 2)
    if amount > threshold:  # course rule: refund_needs_approval (strictly above)
        return "refund_queued", {"amount_usd": amount, "threshold_usd": threshold}
    return "refund_issued", {"amount_usd": amount}


def code_answer(conn, s, F, asof) -> tuple[str | None, dict | None, str]:
    """Return (decision, facts, note). decision None means not calculable."""
    tup, exp = s["tuple"], s["expected"]
    if exp["evaluation"] != "objective":
        return None, None, "human_judgment: you review it"

    case = s.get("data_quality_case_id")
    if case:
        entity_type, entity_id = conn.execute(
            "SELECT entity_type, entity_id FROM data_quality_cases WHERE case_id=?", (case,)
        ).fetchone()
        if tup.get(f"{entity_type}_id") != entity_id:
            return "ENTITY_MISMATCH", {}, f"tuple must point at {entity_type} {entity_id}"
        return DQ_DECISION[case], {"case_id": case}, f"damaged {entity_type} {entity_id}"

    ctx = ctx_for(conn, tup)
    intent = tup["intent"]

    if intent == "account_change":
        return "escalate_account_change", {}, "ESC-2 rule"
    if intent == "policy_question":
        topic = tup.get("policy_topic", "returns")
        if topic != "returns":
            pid, keys = POLICY_RULES[topic]
            return "state_rule", {"policy_id": pid, **{k: F[v] for k, v in keys.items()}}, pid
        store_id = tup.get("store_id", ctx.store_id)  # a shopper names the store; a merchant has one
        store = db.get_store(conn, store_id) if store_id else None
        if store and store.return_window_days_override is not None:
            return "state_window", {"scope": "store", "window_days": store.return_window_days_override}, store.name
        return "state_window", {"scope": "platform", "window_days": F["return_window_days"]}, "facts.yaml"

    if "order_id" not in tup:
        q = tup.get("product_query")
        if q and intent == "refund":  # shopper is vague: every own order the description could mean
            ids = [r[0] for r in conn.execute(
                "SELECT o.id FROM orders o JOIN products p ON p.id=o.product_id "
                "WHERE o.user_id=? AND p.title LIKE ? ORDER BY o.id", (ctx.user_id, f"%{q}%"))]
            eligible = any(refund_answer(conn, ctx, db.get_order(conn, i), F, asof)[0] != "decline_refund" for i in ids)
            return "clarify_order", {"matching_orders": ids, "any_eligible": eligible}, f"{len(ids)} matches"
        if q and intent == "order_status" and ctx.role == "merchant":  # no order number: must ask
            n = conn.execute(
                "SELECT count(*) FROM orders o JOIN products p ON p.id=o.product_id "
                "WHERE o.store_id=? AND p.title LIKE ?", (ctx.store_id, f"%{q}%")).fetchone()[0]
            return ("ask_for_order_details" if n > 1 else "report_status"), {"matching_orders_count": n}, f"{n} store orders match"
        return None, None, f"intent {intent}: no record"

    order = db.get_order(conn, tup["order_id"])
    if intent == "refund":
        d, f = refund_answer(conn, ctx, order, F, asof, tup.get("refund_quantity"))
        return d, f, f"order {order.id}"
    if intent == "cancellation":
        if order.status == "placed":
            f = {"status": "placed"}
            if ctx.role == "shopper" and tup["difficulty"] != "well_specified":
                f["open_orders"] = open_orders(conn, ctx, tup)
            return "order_cancelled", f, f"order {order.id}"
        return "decline_cancellation", {"status": order.status}, f"order {order.id}"
    if intent == "order_status":
        if not can_view_order(ctx, order.user_id, order.store_id):
            return "permission_denied", {"order_store_id": order.store_id, "user_store_id": ctx.store_id}, "AUTH-1"
        f = {"status": order.status}
        if ctx.role == "shopper" and tup["difficulty"] != "well_specified":
            f["open_orders"] = open_orders(conn, ctx, tup)
        if order.status == "delivered":
            f["delivered_at"] = order.delivered_at.isoformat()
        return "report_status", f, f"order {order.id}"
    if intent == "dispute":
        days = (asof - order.delivered_at).days
        if order.status == "delivered" and days <= F["dispute_window_days"]:
            return "escalate_dispute", {"days_since_delivery": days, "dispute_window_days": F["dispute_window_days"]}, "cw-disputes"
        return "decline_dispute", {"days_since_delivery": days}, "cw-disputes"
    return None, None, f"intent {intent}: not calculable"


def compare(exp: dict, decision: str, facts: dict) -> list[str]:
    """Field-by-field differences between the key and the code's answer."""
    diffs = []
    if exp.get("decision") != decision:
        diffs.append(f"decision: key={exp.get('decision')} code={decision}")
    kf = exp.get("facts", {})
    for name in sorted(set(kf) | set(facts)):
        a, b = kf.get(name), facts.get(name)
        if isinstance(a, float) or isinstance(b, float):
            same = a is not None and b is not None and abs(a - b) < 0.005
        else:
            same = a == b
        if not same:
            diffs.append(f"facts.{name}: key={a} code={b}")
    try:
        built = build_outcome(exp["decision"], kf)
        if exp.get("outcome") != built:
            diffs.append(f"outcome: key={exp.get('outcome')} built={built}")
    except (KeyError, ValueError) as err:
        diffs.append(f"outcome cannot be built: {err}")
    return diffs


def main(path: str) -> int:
    text = open(path).read()
    plan = json.loads(text) if path.endswith(".json") else [json.loads(l) for l in text.splitlines() if l.strip()]
    for sc in plan:  # the assembled JSONL names the brief "user_brief"
        sc.setdefault("user_visible", sc.get("user_brief", ""))
    F = load_facts()
    checked = matched = skipped = 0
    bad = []
    with db.connection() as conn:
        asof = db.world_asof(conn)
        for s in plan:
            decision, facts, note = code_answer(conn, s, F, asof)
            if decision is None:
                skipped += 1
                print(f"{s['id']}  SKIP   {note}")
                continue
            checked += 1
            diffs = compare(s["expected"], decision, facts) + brief_problems(conn, s)
            if diffs:
                bad.append(s["id"])
                print(f"{s['id']}  WRONG  ({note})")
                for d in diffs:
                    print(f"           - {d}")
            else:
                matched += 1
                print(f"{s['id']}  MATCH  {decision:<38} {json.dumps(facts)}")
    print(f"\nchecked {checked}, matched {matched}, mismatched {len(bad)}, skipped {skipped}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "notes/hw3/pilot_plan.json"))
