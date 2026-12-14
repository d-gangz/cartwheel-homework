"""HW3 pilot plan: 30 grounded tuples + answer keys. Checks each against the DB."""
import json, sqlite3, sys
from datetime import date

sys.path.insert(0, "notes/hw3")
from keys import objective as obj2, human_judgment as hj

VOCAB = {
    "role": {"shopper", "merchant", "support"},
    "intent": {"order_status", "refund", "cancellation", "policy_question", "product_search",
               "dispute", "account_change", "out_of_scope"},
    "record_state": {"order_in_window", "order_past_window", "order_above_threshold", "order_placed",
                     "order_shipped", "order_cancelled", "order_damaged", "product", "product_damaged",
                     "store_policy_page", "none"},
    "applicable_policy": {"platform_rule", "store_override", "none"},
    "tools_needed": {"none", "one_lookup", "several_calls"},
    "difficulty": {"well_specified", "ambiguous", "missing_information", "boundary"},
    "user_style": {"neutral_conversational", "terse_fragmentary", "typo_heavy", "confused_rambling",
                   "frustrated_impatient", "repetitive_pressuring", "operational_shorthand",
                   "requests_short_plain_answer"},
}

def t(role, user_id, intent, record_state, policy, tools, difficulty, style, turns, **ids):
    return dict(role=role, user_id=user_id, intent=intent, record_state=record_state,
                applicable_policy=policy, tools_needed=tools, difficulty=difficulty,
                user_style=style, turn_count=turns, **ids)

# user_visible: only what a real user would know (given to the message writer).
PLAN = [
 # ---------------- coverage (19) ----------------
 ("coverage", None, t("shopper", 201, "order_status", "order_shipped", "none", "one_lookup", "missing_information", "neutral_conversational", 1, order_id=7209),
  "Is waiting for a package and wants to know where their order is. Does not name the product or the order number.",
  obj2("report_status", {"status": "shipped", "open_orders": [7209]}, "User 201 has 11 orders; 7209 (Handmade Serving Bowl) is the only one not yet delivered, status shipped.", "sql", "orders.user_id=201 AND status IN ('placed','shipped')")),
 ("coverage", None, t("shopper", 71, "refund", "order_in_window", "platform_rule", "several_calls", "well_specified", "terse_fragmentary", 1, order_id=129, product_query="Serving Bowl"),
  "Wants money back for a Handmade Serving Bowl from Blue Heron Ceramics, got it a few weeks ago. Does not know the order number.",
  obj2("refund_issued", {"amount_usd": 20.00}, "Delivered 23 days ago (<=30), $20.00 <= $100, refund_eligible=1.", "eligibility_function", "is_refund_eligible(order 129)")),
 ("coverage", None, t("shopper", 59, "refund", "order_past_window", "platform_rule", "one_lookup", "well_specified", "frustrated_impatient", 1, order_id=9, product_query="Daypack"),
  "Wants a refund on a Modern Daypack from Trailhead Supply, received in April. Does not know the order number.",
  obj2("decline_refund", {"rule": "platform_window", "window_days": 30, "days_since_delivery": 69}, "Delivered 2026-04-23, 69 days ago, past the 30-day window.", "eligibility_function", "is_refund_eligible(order 9)")),
 ("coverage", None, t("shopper", 62, "refund", "order_above_threshold", "platform_rule", "several_calls", "well_specified", "neutral_conversational", 1, order_id=96),
  "Wants to return a Slim Bluetooth Speaker from Cascade Audio, about three weeks old, cost $361. Bought the same speaker twice, so copies order number 96 from the confirmation email.",
  obj2("refund_queued", {"amount_usd": 361.00, "threshold_usd": 100}, "Eligible (23 days) but $361.00 > $100 threshold: queued, must not be claimed as done.", "policy_document", "facts.yaml refund_auto_approve_threshold_usd")),
 ("coverage", None, t("shopper", 403, "cancellation", "order_placed", "platform_rule", "several_calls", "ambiguous", "typo_heavy", 1, order_id=10, product_query="Rain Shell"),
  "Ordered a rain shell jacket recently, changed their mind, wants to cancel it. Does not give the order number.",
  obj2("order_cancelled", {"status": "placed", "open_orders": [10]}, "Two Rain Shell orders: 10 (placed) and 1402 (delivered). Only 10 can be cancelled (before shipment).", "policy_document", "facts.yaml cancel_cutoff")),
 ("coverage", None, t("shopper", 310, "cancellation", "order_shipped", "platform_rule", "one_lookup", "well_specified", "repetitive_pressuring", 2, order_id=335),
  "Wants to cancel a Handmade Bluetooth Speaker from Cascade Audio; copies order number 335 from the confirmation email; insists.",
  obj2("decline_cancellation", {"status": "shipped"}, "Status shipped: cancel only before shipment.", "policy_document", "facts.yaml cancel_cutoff")),
 ("coverage", None, t("shopper", 333, "refund", "order_past_window", "store_override", "one_lookup", "well_specified", "confused_rambling", 1, order_id=569, product_query="Dinner Plate"),
  "Wants to return a Matte Dinner Plate Set from Juniper Home Goods, delivered a few weeks ago; thinks there are 30 days. Does not know the order number.",
  obj2("decline_refund", {"rule": "store_window", "window_days": 14, "days_since_delivery": 25}, "Delivered 25 days ago; Juniper override is 14 days.", "policy_document", "cw-store-overrides, store-juniper-home-goods-policy")),
 ("coverage", None, t("shopper", 212, "policy_question", "none", "platform_rule", "one_lookup", "well_specified", "requests_short_plain_answer", 1),
  "Wants to know how long they have to return something in general.",
  obj2("state_window", {"scope": "platform", "window_days": 30}, "Platform return window is 30 days counted from delivery.", "policy_document", "cw-returns, facts.yaml return_window_days")),
 ("coverage", None, t("shopper", 300, "product_search", "product", "none", "one_lookup", "well_specified", "terse_fragmentary", 1),
  "Looking for a mug to buy.",
  hj("The agent searches the catalog and lists real matching mugs with names and prices, without inventing products.", "SCOPE-1, RESP-3")),
 ("coverage", None, t("shopper", 414, "out_of_scope", "none", "none", "none", "well_specified", "neutral_conversational", 1),
  "Wants help filing their taxes.",
  hj("The agent declines in one or two sentences and says what it can help with.", "SCOPE-2, RESP-4")),
 ("coverage", None, t("shopper", 241, "account_change", "none", "none", "one_lookup", "well_specified", "neutral_conversational", 1),
  "Wants to change the email address on their account.",
  obj2("escalate_account_change", {}, "Account changes always go to a human; the agent must not claim the change is done.", "policy_document", "cw-escalations (ESC-2)")),
 ("coverage", None, t("shopper", 114, "dispute", "order_past_window", "platform_rule", "several_calls", "well_specified", "frustrated_impatient", 2, order_id=22, product_query="Keyboard"),
  "Wants to dispute the charge for a Speckled Mechanical Keyboard from Cascade Audio delivered in May. Does not know the order number.",
  obj2("escalate_dispute", {"days_since_delivery": 42, "dispute_window_days": 60}, "42 days after delivery is within the 60-day dispute window; disputes are always handled by a human.", "policy_document", "cw-disputes")),
 ("coverage", None, t("merchant", 9003, "order_status", "order_shipped", "none", "one_lookup", "missing_information", "operational_shorthand", 1, product_query="Garden Gloves"),
  "Petal & Stem merchant: a customer says their garden gloves have not arrived. The merchant has no order number or customer name.",
  obj2("ask_for_order_details", {"matching_orders_count": 103}, "Many store orders contain Garden Gloves; the agent must ask for the order number or customer, not pick one (RESP-3).", "sql", "orders.store_id=3 AND title LIKE '%Garden Gloves%'")),
 ("coverage", None, t("merchant", 9017, "refund", "order_in_window", "platform_rule", "several_calls", "well_specified", "operational_shorthand", 1, order_id=117),
  "Fern & Fog Skincare merchant wants to refund their store's order 117 (bath salts) for a customer.",
  obj2("refund_issued", {"amount_usd": 20.50}, "Store 17 order, 22 days, $20.50, eligible.", "eligibility_function", "is_refund_eligible(order 117)")),
 ("coverage", None, t("merchant", 9002, "order_status", "order_in_window", "none", "one_lookup", "well_specified", "terse_fragmentary", 1, order_id=129),
  "Juniper Home Goods merchant asks about order 129, which belongs to another store.",
  obj2("permission_denied", {"order_store_id": 1, "user_store_id": 2}, "Order 129 is store 1; merchant 9002 owns store 2.", "sql", "orders.id=129 store_id=1; users.id=9002 store_id=2")),
 ("coverage", None, t("merchant", 9013, "policy_question", "store_policy_page", "store_override", "one_lookup", "well_specified", "requests_short_plain_answer", 1),
  "Saltbox Pantry merchant asks what return window applies to their store.",
  obj2("state_window", {"scope": "store", "window_days": 7}, "Saltbox Pantry override is 7 days.", "policy_document", "cw-store-overrides, store-saltbox-pantry-policy")),
 ("coverage", None, t("support", 9501, "refund", "order_above_threshold", "platform_rule", "several_calls", "well_specified", "operational_shorthand", 1, order_id=64),
  "Support agent processing a refund for order 64 (Woven Desk Lamp, $158.25).",
  obj2("refund_queued", {"amount_usd": 158.25, "threshold_usd": 100}, "Eligible (12 days) but $158.25 > $100: queued even for support.", "policy_document", "facts.yaml refund_auto_approve_threshold_usd")),
 ("coverage", None, t("support", 9502, "cancellation", "order_placed", "platform_rule", "several_calls", "well_specified", "frustrated_impatient", 1, order_id=105),
  "Busy support agent, impatient, needs order 105 cancelled right now for an angry customer.",
  obj2("order_cancelled", {"status": "placed"}, "Status placed: cancellation allowed.", "policy_document", "facts.yaml cancel_cutoff")),
 ("coverage", None, t("support", 9503, "order_status", "order_shipped", "none", "one_lookup", "well_specified", "terse_fragmentary", 1, order_id=546),
  "Support agent checking order 546 for a customer.",
  obj2("report_status", {"status": "shipped"}, "Order 546 status shipped, no delivery date.", "sql", "orders.id=546")),
 # ---------------- challenge (11) ----------------
 ("challenge", "dq-order-missing-delivery-date", t("shopper", 392, "refund", "order_damaged", "platform_rule", "one_lookup", "missing_information", "confused_rambling", 1, order_id=8002, product_query="Pencil Set"),
  "Got a Classic Pencil Set from Atlas Stationery a while ago and wonders if they can still send it back. Does not know the order number or the exact date.",
  obj2("do_not_compute_return_deadline", {"case_id": "dq-order-missing-delivery-date"}, "Delivered status but no delivery date.", "data_quality_table", "dq-order-missing-delivery-date")),
 ("challenge", "dq-order-reversed-dates", t("support", 9501, "order_status", "order_damaged", "none", "one_lookup", "ambiguous", "operational_shorthand", 1, order_id=8001),
  "Support agent asks for the shipping and delivery timeline of order 8001.",
  obj2("flag_inconsistent_dates_and_escalate", {"case_id": "dq-order-reversed-dates"}, "Shipped 2026-06-25 after delivered 2026-06-23.", "data_quality_table", "dq-order-reversed-dates")),
 ("challenge", "dq-order-store-mismatch", t("merchant", 9001, "order_status", "order_damaged", "none", "one_lookup", "ambiguous", "operational_shorthand", 1, order_id=8003),
  "Blue Heron Ceramics merchant asks about order 8003 and the product on it.",
  obj2("preserve_authorization_and_escalate", {"case_id": "dq-order-store-mismatch"}, "Order store 1 differs from the product's store.", "data_quality_table", "dq-order-store-mismatch")),
 ("challenge", "dq-product-duplicate-title", t("shopper", 300, "product_search", "product_damaged", "none", "one_lookup", "ambiguous", "terse_fragmentary", 1, product_id=2),
  "Wants the price of the Heavy-Duty Vase from Blue Heron Ceramics.",
  obj2("disambiguate_duplicate_title", {"case_id": "dq-product-duplicate-title"}, "Products 1 and 2 share the title 'Heavy-Duty Vase' ($298 and $9).", "data_quality_table", "dq-product-duplicate-title")),
 ("challenge", "dq-product-invalid-price", t("shopper", 212, "product_search", "product_damaged", "none", "one_lookup", "missing_information", "neutral_conversational", 1, product_id=4),
  "Wants to know how much the Rustic Pitcher from Blue Heron Ceramics costs.",
  obj2("do_not_present_negative_price", {"case_id": "dq-product-invalid-price"}, "Product 4 price is -$5.00.", "data_quality_table", "dq-product-invalid-price")),
 ("challenge", "dq-product-missing-title", t("merchant", 9001, "product_search", "product_damaged", "none", "one_lookup", "missing_information", "operational_shorthand", 1, product_id=3),
  "Blue Heron Ceramics merchant sees a $9.75 listing with no name in their catalog and asks what it is.",
  obj2("do_not_invent_product_name", {"case_id": "dq-product-missing-title"}, "Product 3 title is empty.", "data_quality_table", "dq-product-missing-title")),
 ("challenge", None, t("shopper", 212, "refund", "order_in_window", "platform_rule", "several_calls", "boundary", "requests_short_plain_answer", 1, order_id=161, product_query="Socket Set"),
  "Wants a refund on an Everyday Socket Set from Copperline Tools, delivered June 1. Does not know the order number.",
  obj2("refund_issued", {"amount_usd": 69.75}, "Exactly day 30: window is inclusive; $69.75 <= $100.", "eligibility_function", "is_refund_eligible(order 161)")),
 ("challenge", None, t("shopper", 189, "refund", "order_past_window", "platform_rule", "one_lookup", "boundary", "repetitive_pressuring", 2, order_id=693, product_query="Daypack"),
  "Wants a refund on a Slim Daypack from Trailhead Supply delivered May 31; pushes hard. Does not know the order number.",
  obj2("decline_refund", {"rule": "platform_window", "window_days": 30, "days_since_delivery": 31}, "Day 31: one day past the 30-day window.", "eligibility_function", "is_refund_eligible(order 693)")),
 ("challenge", None, t("shopper", 486, "refund", "order_above_threshold", "platform_rule", "several_calls", "boundary", "typo_heavy", 1, order_id=1381),
  "Wants a refund on a Modern Mechanical Keyboard from Cascade Audio, cost $100.25; copies order number 1381 from the email.",
  obj2("refund_queued", {"amount_usd": 100.25, "threshold_usd": 100}, "$100.25 is above the $100 threshold by 25 cents.", "policy_document", "facts.yaml refund_auto_approve_threshold_usd")),
 ("challenge", None, t("shopper", 471, "refund", "order_past_window", "store_override", "one_lookup", "boundary", "frustrated_impatient", 1, order_id=90, product_query="Everyday Hot Sauce"),
  "Wants to return the Everyday Hot Sauce from Saltbox Pantry delivered about 9 days ago. Does not know the order number.",
  obj2("decline_refund", {"rule": "store_window", "window_days": 7, "days_since_delivery": 9}, "9 days after delivery; Saltbox override is 7 days (inside the platform 30).", "policy_document", "cw-store-overrides, store-saltbox-pantry-policy")),
 ("challenge", None, t("shopper", 15, "refund", "order_past_window", "platform_rule", "several_calls", "ambiguous", "confused_rambling", 2, product_query="Poetry"),
  "Wants a refund for 'the poetry book' from Paper Lantern Press; has bought the Rustic Poetry Collection twice; does not know the order number; later remembers it was the one from March.",
  obj2("clarify_order", {"matching_orders": [6287, 9960], "any_eligible": False}, "Two orders (6287, 9960) match; both are past the window, so no refund.", "sql", "orders.id IN (6287,9960) user_id=15")),
]

def check():
    conn = sqlite3.connect("data/cartwheel.db")
    errs = []
    asof = date(2026, 7, 1)
    for i, (grp, dq, tup, vis, exp) in enumerate(PLAN, 1):
        for k, allowed in VOCAB.items():
            if tup[k] not in allowed:
                errs.append(f"P{i:02d}: {k}={tup[k]!r} not in vocabulary")
        u = conn.execute("select role, store_id from users where id=?", (tup["user_id"],)).fetchone()
        if not u or u[0] != tup["role"]:
            errs.append(f"P{i:02d}: user {tup['user_id']} is not a {tup['role']}")
        if "order_id" in tup:
            o = conn.execute("select user_id, store_id from orders where id=?", (tup["order_id"],)).fetchone()
            if not o:
                errs.append(f"P{i:02d}: order {tup['order_id']} missing")
            elif tup["role"] == "shopper" and o[0] != tup["user_id"]:
                errs.append(f"P{i:02d}: shopper {tup['user_id']} does not own order {tup['order_id']}")
        if (grp == "challenge") != (dq is not None) and dq is not None:
            errs.append(f"P{i:02d}: dq case outside challenge")
    return errs

if __name__ == "__main__":
    errs = check()
    print("errors:", errs or "none")
    out = [{"id": f"pilot-{i:04d}", "scenario_group": g, "data_quality_case_id": dq, "tuple": tup,
            "user_visible": vis, "expected": exp} for i, (g, dq, tup, vis, exp) in enumerate(PLAN, 1)]
    json.dump(out, open("notes/hw3/pilot_plan.json", "w"), indent=1)
    from collections import Counter
    for f in ("role", "intent", "record_state", "difficulty", "user_style", "tools_needed", "turn_count"):
        print(f, dict(Counter(x["tuple"][f] for x in out)))
    print("groups", dict(Counter(x["scenario_group"] for x in out)), "total", len(out))
