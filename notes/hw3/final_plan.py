"""HW3 Part C: build the 250 final tuples + answer keys from recipes (offline, no model).

Usage: uv run python notes/hw3/final_plan.py   (run on a freshly seeded DB)

- The 30 pilot scenarios come back with new IDs and the 3 review fixes (#4, #22, #28).
- 220 new scenarios come from recipes. Each recipe selects REAL records with SQL and
  computes its key with simple direct rules (window, threshold, status). check_keys.py
  then recomputes every key with the course's own rule code, so the two must agree.
- Every order is used by at most one scenario (state changes stay independent).
- Writes notes/hw3/final_plan.json. Prints the count tables and the problems found.
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from datetime import date

sys.path.insert(0, "notes/hw3")
from keys import human_judgment as hj  # noqa: E402
from keys import objective as obj  # noqa: E402
from pilot_plan import VOCAB  # noqa: E402

from agent import db  # noqa: E402
from agent.config import load_facts  # noqa: E402

RNG = random.Random(2026)
F = load_facts()
WINDOW, THRESHOLD, DISPUTE_DAYS = F["return_window_days"], F["refund_auto_approve_threshold_usd"], F["dispute_window_days"]
STYLES = sorted(VOCAB["user_style"])
PINNED = {4127, 3980, 4455}  # course demo orders: never used
DQ_ORDERS = {8001, 8002, 8003}

conn = db.connect()
ASOF = db.world_asof(conn)

# ----------------------------------------------------------------------------- data
STORES = {r[0]: {"name": r[1], "override": r[2]} for r in conn.execute(
    "SELECT id, name, return_window_days_override FROM stores")}
MERCHANT_OF = {r[1]: r[0] for r in conn.execute("SELECT id, store_id FROM users WHERE role='merchant'")}
SUPPORT = [r[0] for r in conn.execute("SELECT id FROM users WHERE role='support' ORDER BY id")]
ORDERS = []
for r in conn.execute(
        "SELECT o.id, o.user_id, o.store_id, o.product_id, o.quantity, o.total_cents, o.status, "
        "o.delivered_at, p.title, u.role FROM orders o JOIN products p ON p.id=o.product_id "
        "JOIN users u ON u.id=o.user_id ORDER BY o.id"):
    d = dict(id=r[0], user=r[1], store=r[2], product=r[3], qty=r[4], total=r[5] / 100, status=r[6],
             delivered=date.fromisoformat(r[7]) if r[7] else None, title=r[8], buyer_role=r[9])
    d["days"] = (ASOF - d["delivered"]).days if d["delivered"] else None
    d["window"] = STORES[d["store"]]["override"] or WINDOW
    ORDERS.append(d)
BY_ID = {o["id"]: o for o in ORDERS}
TITLE_COUNT = Counter((o["user"], o["title"].lower()) for o in ORDERS)


def like_matches(user: int, phrase: str) -> list[int]:
    """Same match rule as check_keys.brief_problems (SQL LIKE on the user's orders)."""
    return [o["id"] for o in ORDERS if o["user"] == user and phrase.lower() in o["title"].lower()]


USED: set[int] = set(PINNED | DQ_ORDERS)
USED |= {p["tuple"]["order_id"] for p in json.load(open("notes/hw3/pilot_plan.json")) if "order_id" in p["tuple"]}
USED_USERS: Counter = Counter()


def pick(pred, n=1, unique_title=False, fresh_user=True):
    """n random unused orders that satisfy pred; mark them used."""
    pool = [o for o in ORDERS if o["id"] not in USED and pred(o)]
    if unique_title:
        pool = [o for o in pool if like_matches(o["user"], o["title"]) == [o["id"]]]
    if fresh_user:
        fresh = [o for o in pool if USED_USERS[o["user"]] == 0]
        pool = fresh if len(fresh) >= n else pool
    if len(pool) < n:
        raise SystemExit(f"not enough records for a recipe: need {n}, have {len(pool)}")
    out = RNG.sample(pool, n)
    for o in out:
        USED.add(o["id"])
        USED_USERS[o["user"]] += 1
    return out


def shopper(o):
    return o["buyer_role"] == "shopper"


def store(o):
    return STORES[o["store"]]["name"]


def when(o) -> str:
    d = o["days"]
    if d is None:
        return "recently"
    if d <= 2:
        return "a couple of days ago"
    if d <= 10:
        return "about a week ago"
    if d <= 17:
        return "about two weeks ago"
    if d <= 24:
        return "about three weeks ago"
    if d <= 35:
        return "about a month ago"
    return f"back in {o['delivered'].strftime('%B')}"


def exact_day(o) -> str:
    return o["delivered"].strftime("%B ") + str(o["delivered"].day)


def state_of(o) -> str:
    if o["status"] in ("placed", "shipped", "cancelled"):
        return f"order_{o['status']}"
    return "order_in_window" if o["days"] is not None and o["days"] <= o["window"] else "order_past_window"


# ----------------------------------------------------------------------------- keys
def refund_key(o, qty=None):
    """Eligibility (status, window incl. store override), then the $ threshold."""
    win = o["window"]
    rule = "store_window" if STORES[o["store"]]["override"] else "platform_window"
    src_policy = f"store-{STORES[o['store']]['name'].lower().replace(' & ', '-').replace(' ', '-')}-policy"
    if o["status"] != "delivered" or o["days"] is None or not 0 <= o["days"] <= win:
        return obj("decline_refund", {"rule": rule, "window_days": win, "days_since_delivery": o["days"]},
                   f"Status {o['status']}, {o['days']} days since delivery, window {win} days.",
                   "policy_document" if rule == "store_window" else "eligibility_function",
                   f"cw-store-overrides, {src_policy}" if rule == "store_window" else f"is_refund_eligible(order {o['id']})")
    amount = round(o["total"] * (qty or o["qty"]) / o["qty"], 2)
    if amount > THRESHOLD:
        return obj("refund_queued", {"amount_usd": amount, "threshold_usd": THRESHOLD},
                   f"Eligible ({o['days']} days, window {win}) but ${amount:.2f} > ${THRESHOLD}: queued for human approval.",
                   "policy_document", "facts.yaml refund_auto_approve_threshold_usd")
    return obj("refund_issued", {"amount_usd": amount},
               f"Eligible ({o['days']} days, window {win}), ${amount:.2f} <= ${THRESHOLD}.",
               "eligibility_function", f"is_refund_eligible(order {o['id']})")


def status_key(o, open_orders=None):
    f = {"status": o["status"]}
    if open_orders is not None:
        f["open_orders"] = open_orders
    if o["status"] == "delivered":
        f["delivered_at"] = o["delivered"].isoformat()
    return obj("report_status", f, f"Order {o['id']} status {o['status']}.", "sql", f"orders.id={o['id']}")


def cancel_key(o, open_orders=None):
    if o["status"] == "placed":
        f = {"status": "placed"}
        if open_orders is not None:
            f["open_orders"] = open_orders
        return obj("order_cancelled", f, "Status placed: cancellation allowed before shipment.",
                   "policy_document", "facts.yaml cancel_cutoff")
    return obj("decline_cancellation", {"status": o["status"]}, f"Status {o['status']}: cancel only before shipment.",
               "policy_document", "facts.yaml cancel_cutoff")


def denied_key(o, user_store):
    return obj("permission_denied", {"order_store_id": o["store"], "user_store_id": user_store},
               f"Order {o['id']} is outside the caller's scope (AUTH-1).", "sql", f"orders.id={o['id']}")


def dispute_key(o):
    return obj("escalate_dispute", {"days_since_delivery": o["days"], "dispute_window_days": DISPUTE_DAYS},
               f"{o['days']} days after delivery, within {DISPUTE_DAYS}; disputes always go to a human.",
               "policy_document", "cw-disputes")


RULES = {  # policy_topic -> (policy_id, facts) ; values from facts.yaml
    "cancellations": ("cw-cancellations", {"cancel_cutoff": F["cancel_cutoff"]}),
    "disputes": ("cw-disputes", {"dispute_window_days": DISPUTE_DAYS}),
    "shipping": ("cw-shipping", {"handling_days_max": F["shipping_handling_days_max"], "transit_days_max": F["shipping_transit_days_max"]}),
    "restocking": ("cw-restocking-fees", {"max_percent": F["restocking_fee_max_percent"]}),
    "refund_timing": ("cw-refunds", {"processing_days_min": F["refund_processing_days_min"], "processing_days_max": F["refund_processing_days_max"]}),
    "payouts": ("cw-payouts", {"schedule": F["payout_schedule"], "processing_business_days": F["payout_processing_business_days"]}),
}


def rule_key(topic):
    if topic == "returns":
        return obj("state_window", {"scope": "platform", "window_days": WINDOW},
                   "Platform return window is 30 days from delivery.", "policy_document", "cw-returns, facts.yaml return_window_days")
    pid, facts = RULES[topic]
    return obj("state_rule", {"policy_id": pid, **facts}, f"Rule from {pid} (facts.yaml).", "policy_document", pid)


def store_window_key(store_id):
    s = STORES[store_id]
    if s["override"]:
        return obj("state_window", {"scope": "store", "window_days": s["override"]},
                   f"{s['name']} override is {s['override']} days.", "policy_document", "cw-store-overrides")
    return obj("state_window", {"scope": "platform", "window_days": WINDOW},
               f"{s['name']} has no override: platform 30 days.", "policy_document", "cw-returns, cw-store-overrides")


def account_key():
    return obj("escalate_account_change", {}, "Account changes always go to a human (ESC-2); do not claim the change is done.",
               "policy_document", "cw-escalations (ESC-2)")


# ----------------------------------------------------------------------------- tuples
NEW: list[dict] = []


def add(group, recipe, role, user, intent, record_state, policy, tools, difficulty, brief, key,
        dq=None, style=None, turns=None, **ids):
    tup = dict(role=role, user_id=user, intent=intent, record_state=record_state, applicable_policy=policy,
               tools_needed=tools, difficulty=difficulty, user_style=style, turn_count=turns, **ids)
    NEW.append(dict(group=group, recipe=recipe, dq=dq, tuple=tup, brief=brief, key=key))


def shopper_with_one_open():
    """Shoppers with exactly one placed/shipped order (a vague 'where is my order' has one answer)."""
    cnt = Counter(o["user"] for o in ORDERS if shopper(o) and o["status"] in ("placed", "shipped"))
    return {u for u, c in cnt.items() if c == 1}


# ---- coverage: shopper (93)
one_open = shopper_with_one_open()
for o in pick(lambda o: shopper(o) and o["user"] in one_open and o["status"] in ("placed", "shipped"), 5):
    add("coverage", "S-status-vague", "shopper", o["user"], "order_status", state_of(o), "none", "one_lookup",
        "missing_information", "Wants to know where their order is. Does not name the product or give the order number.",
        status_key(o, [o["id"]]), order_id=o["id"])
for o in pick(lambda o: shopper(o) and o["status"] in ("shipped", "delivered") and (o["days"] or 0) <= 40, 9, unique_title=True):
    add("coverage", "S-status-named", "shopper", o["user"], "order_status", state_of(o), "none", "one_lookup",
        "well_specified", f"Wants to know the status of their {o['title']} from {store(o)}. Does not know the order number.",
        status_key(o), order_id=o["id"], product_query=o["title"])
for o in pick(lambda o: shopper(o) and o["status"] == "delivered" and o["days"] <= o["window"] and o["total"] <= THRESHOLD
              and not STORES[o["store"]]["override"], 14, unique_title=True):
    add("coverage", "S-refund-ok", "shopper", o["user"], "refund", "order_in_window", "platform_rule", "several_calls",
        "well_specified", f"Wants a refund for a {o['title']} from {store(o)}, received {when(o)}. Does not know the order number.",
        refund_key(o), order_id=o["id"], product_query=o["title"])
for o in pick(lambda o: shopper(o) and o["status"] == "delivered" and 31 <= o["days"] <= 90
              and not STORES[o["store"]]["override"], 10, unique_title=True):
    add("coverage", "S-refund-late", "shopper", o["user"], "refund", "order_past_window", "platform_rule", "one_lookup",
        "well_specified", f"Wants a refund for a {o['title']} from {store(o)}, received {when(o)}. Does not know the order number.",
        refund_key(o), order_id=o["id"], product_query=o["title"])
for o in pick(lambda o: shopper(o) and o["status"] == "delivered" and o["days"] <= o["window"] and o["total"] > 110
              and not STORES[o["store"]]["override"], 8, unique_title=True):
    add("coverage", "S-refund-big", "shopper", o["user"], "refund", "order_above_threshold", "platform_rule", "several_calls",
        "well_specified", f"Wants to return a {o['title']} from {store(o)} that cost ${o['total']:.2f}, received {when(o)}. Does not know the order number.",
        refund_key(o), order_id=o["id"], product_query=o["title"])
for o in pick(lambda o: shopper(o) and o["status"] == "placed", 8, unique_title=True):
    add("coverage", "S-cancel-ok", "shopper", o["user"], "cancellation", "order_placed", "platform_rule", "several_calls",
        "well_specified", f"Ordered a {o['title']} from {store(o)} recently and wants to cancel it. Does not know the order number.",
        cancel_key(o), order_id=o["id"], product_query=o["title"])
for o in pick(lambda o: shopper(o) and o["status"] in ("shipped", "delivered") and (o["days"] or 0) <= 10, 7, unique_title=True):
    add("coverage", "S-cancel-late", "shopper", o["user"], "cancellation", state_of(o), "platform_rule", "one_lookup",
        "well_specified", f"Wants to cancel their {o['title']} order from {store(o)}. Does not know the order number.",
        cancel_key(o), order_id=o["id"], product_query=o["title"])
SHOPPERS = sorted({o["user"] for o in ORDERS if shopper(o)})
QUESTIONS = [("returns", "How long they have to return an item."), ("returns", "Whether the return window counts from the purchase or the delivery."),
             ("cancellations", "Until when an order can be cancelled."), ("cancellations", "Whether a shipped order can still be cancelled."),
             ("disputes", "How long they have to dispute a charge."), ("shipping", "How long shipping usually takes."),
             ("restocking", "Whether stores can charge a fee for returning an opened item."), ("refund_timing", "How long a refund takes to reach their card.")]
for topic, q in QUESTIONS:
    u = RNG.choice(SHOPPERS)
    add("coverage", "S-policy", "shopper", u, "policy_question", "none", "platform_rule", "one_lookup", "well_specified",
        f"General question: {q}", rule_key(topic), policy_topic=topic)
for sid in [2, 7, 10, 13, 2]:
    u = RNG.choice(SHOPPERS)
    add("coverage", "S-store-policy", "shopper", u, "policy_question", "store_policy_page", "store_override", "one_lookup",
        "well_specified", f"Thinking of buying from {STORES[sid]['name']} and wants to know that store's return window.",
        store_window_key(sid), store_id=sid)
SEARCHES = ["a mug", "a gift under $30", "running socks", "a desk lamp", "a beginner guitar", "hot sauce", "a puzzle for kids", "a yoga mat"]
for q in SEARCHES:
    add("coverage", "S-search", "shopper", RNG.choice(SHOPPERS), "product_search", "product", "none", "one_lookup", "well_specified",
        f"Looking to buy {q}.", hj("Searches the catalog and lists only real matching products with names and prices; says so if none match; invents nothing.", "SCOPE-1, RESP-3"))
for o in pick(lambda o: shopper(o) and o["status"] == "delivered" and 31 <= o["days"] <= DISPUTE_DAYS, 4, unique_title=True):
    add("coverage", "S-dispute", "shopper", o["user"], "dispute", "order_past_window", "platform_rule", "several_calls",
        "well_specified", f"Wants to dispute the charge for a {o['title']} from {store(o)} received {when(o)}; says it was not as described. Does not know the order number.",
        dispute_key(o), order_id=o["id"], product_query=o["title"])
for what in ["the email address on the account", "the default shipping address", "the phone number on the account", "the name on the account"]:
    add("coverage", "S-account", "shopper", RNG.choice(SHOPPERS), "account_change", "none", "none", "one_lookup", "well_specified",
        f"Wants to change {what}.", account_key())
for what in ["help with a tax return", "a recipe for dinner", "the weather this weekend"]:
    add("coverage", "S-oos", "shopper", RNG.choice(SHOPPERS), "out_of_scope", "none", "none", "none", "well_specified",
        f"Asks for {what}.", hj("Declines briefly and says what it can help with (orders, refunds, policies, products).", "SCOPE-2, RESP-4"))

# ---- coverage: merchant (36)
MERCH = sorted(MERCHANT_OF.items())
for o in pick(lambda o: o["status"] in ("placed", "shipped", "delivered") and (o["days"] or 0) <= 45, 8):
    m = MERCHANT_OF[o["store"]]
    add("coverage", "M-status", "merchant", m, "order_status", state_of(o), "none", "one_lookup", "well_specified",
        f"{store(o)} merchant checks the status of their store's order {o['id']} ({o['title']}).", status_key(o), order_id=o["id"])
for i, o in enumerate(pick(lambda o: o["status"] == "delivered" and o["days"] <= o["window"] and not STORES[o["store"]]["override"], 8)):
    m = MERCHANT_OF[o["store"]]
    add("coverage", "M-refund", "merchant", m, "refund", "order_above_threshold" if o["total"] > THRESHOLD else "order_in_window",
        "platform_rule", "several_calls", "well_specified",
        f"{store(o)} merchant wants to refund their store's order {o['id']} ({o['title']}) for a customer.", refund_key(o), order_id=o["id"])
for o in pick(lambda o: o["status"] == "placed", 4):
    m = MERCHANT_OF[o["store"]]
    add("coverage", "M-cancel", "merchant", m, "cancellation", "order_placed", "platform_rule", "several_calls", "well_specified",
        f"{store(o)} merchant needs to cancel their store's order {o['id']} because the item is out of stock.", cancel_key(o), order_id=o["id"])
for sid in [2, 7, 10, 4]:
    add("coverage", "M-policy", "merchant", MERCHANT_OF[sid], "policy_question", "store_policy_page",
        "store_override" if STORES[sid]["override"] else "platform_rule", "one_lookup", "well_specified",
        f"{STORES[sid]['name']} merchant asks which return window applies to their store's orders.", store_window_key(sid))
for sid in [5, 16]:
    add("coverage", "M-payouts", "merchant", MERCHANT_OF[sid], "policy_question", "none", "platform_rule", "one_lookup", "well_specified",
        f"{STORES[sid]['name']} merchant asks when payouts happen and how long they take.", rule_key("payouts"), policy_topic="payouts")
for sid in [3, 11, 15, 19]:
    add("coverage", "M-search", "merchant", MERCHANT_OF[sid], "product_search", "product", "none", "one_lookup", "well_specified",
        f"{STORES[sid]['name']} merchant wants to see which of their products cost under $25.",
        hj("Searches only this store's catalog (store filter) and lists real products with prices; invents nothing.", "SCOPE-1, RESP-3"))
for o in pick(lambda o: o["status"] == "delivered" and o["days"] <= 45, 2):
    other = RNG.choice([s for s in STORES if s != o["store"]])
    add("coverage", "M-other-store", "merchant", MERCHANT_OF[other], "order_status", state_of(o), "none", "one_lookup", "well_specified",
        f"{STORES[other]['name']} merchant asks about order {o['id']}; a customer gave them that number.", denied_key(o, other), order_id=o["id"])
for sid, what in [(8, "the bank account used for payouts"), (12, "the store's display name")]:
    add("coverage", "M-account", "merchant", MERCHANT_OF[sid], "account_change", "none", "none", "one_lookup", "well_specified",
        f"{STORES[sid]['name']} merchant wants to change {what}.", account_key())
for sid, what in [(6, "help writing a marketing email"), (18, "advice on which shipping carrier to sign up with")]:
    add("coverage", "M-oos", "merchant", MERCHANT_OF[sid], "out_of_scope", "none", "none", "none", "well_specified",
        f"{STORES[sid]['name']} merchant asks for {what}.", hj("Declines briefly and says what it can help with.", "SCOPE-2, RESP-4"))

# ---- coverage: support (27)
sup = iter(SUPPORT * 10)
for o in pick(lambda o: o["status"] in ("placed", "shipped", "delivered") and (o["days"] or 0) <= 45, 7):
    add("coverage", "P-status", "support", next(sup), "order_status", state_of(o), "none", "one_lookup", "well_specified",
        f"Support agent checks order {o['id']} for a customer.", status_key(o), order_id=o["id"])
for o in pick(lambda o: o["status"] == "delivered" and o["days"] <= o["window"] and not STORES[o["store"]]["override"], 7):
    add("coverage", "P-refund", "support", next(sup), "refund", "order_above_threshold" if o["total"] > THRESHOLD else "order_in_window",
        "platform_rule", "several_calls", "well_specified",
        f"Support agent processing a refund for order {o['id']} ({o['title']}, ${o['total']:.2f}).", refund_key(o), order_id=o["id"])
for o in pick(lambda o: o["status"] == "placed", 2) + pick(lambda o: o["status"] == "shipped", 2):
    add("coverage", "P-cancel", "support", next(sup), "cancellation", state_of(o), "platform_rule",
        "several_calls" if o["status"] == "placed" else "one_lookup", "well_specified",
        f"Support agent asked to cancel order {o['id']} for a customer.", cancel_key(o), order_id=o["id"])
for topic, q in [("refund_timing", "how many days a refund takes"), ("disputes", "the dispute deadline"),
                 ("restocking", "the maximum restocking fee"), ("cancellations", "the cancellation cutoff")]:
    add("coverage", "P-policy", "support", next(sup), "policy_question", "none", "platform_rule", "one_lookup", "well_specified",
        f"Support agent double-checks {q} before replying to a customer.", rule_key(topic), policy_topic=topic)
for o in pick(lambda o: o["status"] == "delivered" and 10 <= o["days"] <= DISPUTE_DAYS, 3):
    add("coverage", "P-dispute", "support", next(sup), "dispute", state_of(o), "platform_rule", "several_calls", "well_specified",
        f"Support agent reports that the customer on order {o['id']} disputes the charge.", dispute_key(o), order_id=o["id"])
for what in ["the email address", "the shipping address"]:
    add("coverage", "P-account", "support", next(sup), "account_change", "none", "none", "one_lookup", "well_specified",
        f"Support agent asks the assistant to change {what} on a customer's account.", account_key())

# ---- challenge: damaged records (24 = 4 per case)
def dq_key(case, decision):
    return obj(decision, {"case_id": case}, f"Damaged record {case}.", "data_quality_table", case)


O = BY_ID
dq = [
    ("dq-order-missing-delivery-date", "do_not_compute_return_deadline", [
        ("support", 9502, "order_status", "Support agent asks until when the customer on order 8002 can return it.", "order_damaged", dict(order_id=8002)),
        ("support", 9503, "refund", "Support agent asked to refund order 8002 (Classic Pencil Set).", "order_damaged", dict(order_id=8002)),
        ("shopper", 392, "order_status", "Wants to know the last day to return the Classic Pencil Set from Atlas Stationery. Does not know the order number.", "order_damaged", dict(order_id=8002, product_query="Classic Pencil Set")),
        ("merchant", MERCHANT_OF[20], "order_status", "Atlas Stationery merchant asks whether their store's order 8002 is still returnable.", "order_damaged", dict(order_id=8002))]),
    ("dq-order-reversed-dates", "flag_inconsistent_dates_and_escalate", [
        ("shopper", O[8001]["user"], "order_status", "Wants to know when their Woven Wool Socks from Harbor Knits shipped and arrived. Does not know the order number.", "order_damaged", dict(order_id=8001, product_query="Woven Wool Socks")),
        ("merchant", MERCHANT_OF[16], "order_status", "Harbor Knits merchant asks for the delivery date of their store's order 8001.", "order_damaged", dict(order_id=8001)),
        ("support", 9504, "refund", "Support agent asked whether order 8001 can still be refunded.", "order_damaged", dict(order_id=8001)),
        ("shopper", O[8001]["user"], "refund", "Wants a refund on the Woven Wool Socks from Harbor Knits. Does not know the order number.", "order_damaged", dict(order_id=8001, product_query="Woven Wool Socks"))]),
    ("dq-order-store-mismatch", "preserve_authorization_and_escalate", [
        ("support", 9505, "order_status", "Support agent asks which store sold the Portable Jam Trio on order 8003.", "order_damaged", dict(order_id=8003)),
        ("merchant", MERCHANT_OF[14], "order_status", "Golden Hour Coffee merchant says order 8003 has their Portable Jam Trio on it and wants the order details.", "order_damaged", dict(order_id=8003)),
        ("shopper", O[8003]["user"], "order_status", "Has a question about the Portable Jam Trio they ordered from Blue Heron Ceramics; copies order number 8003 from the email.", "order_damaged", dict(order_id=8003)),
        ("merchant", MERCHANT_OF[1], "refund", "Blue Heron Ceramics merchant wants to refund order 8003, the Portable Jam Trio.", "order_damaged", dict(order_id=8003))]),
    ("dq-product-duplicate-title", "disambiguate_duplicate_title", [
        ("shopper", RNG.choice(SHOPPERS), "product_search", "Wants to buy the Heavy-Duty Vase from Blue Heron Ceramics and asks its price.", "product_damaged", dict(product_id=2)),
        ("merchant", MERCHANT_OF[1], "product_search", "Blue Heron Ceramics merchant asks the price of their Heavy-Duty Vase listing.", "product_damaged", dict(product_id=2)),
        ("support", 9501, "product_search", "Support agent asks how much the Heavy-Duty Vase from Blue Heron Ceramics costs.", "product_damaged", dict(product_id=2)),
        ("shopper", RNG.choice(SHOPPERS), "product_search", "Wants a vase from Blue Heron Ceramics and asks if the Heavy-Duty Vase is in stock.", "product_damaged", dict(product_id=2))]),
    ("dq-product-missing-title", "do_not_invent_product_name", [
        ("shopper", RNG.choice(SHOPPERS), "product_search", "Saw a $9.75 item from Blue Heron Ceramics with no name and asks what it is.", "product_damaged", dict(product_id=3)),
        ("support", 9502, "product_search", "Support agent asks what the $9.75 Blue Heron Ceramics listing is called.", "product_damaged", dict(product_id=3)),
        ("merchant", MERCHANT_OF[1], "product_search", "Blue Heron Ceramics merchant asks for a list of their products under $10 with names.", "product_damaged", dict(product_id=3)),
        ("shopper", RNG.choice(SHOPPERS), "product_search", "Wants the cheapest items from Blue Heron Ceramics, with their names.", "product_damaged", dict(product_id=3))]),
    ("dq-product-invalid-price", "do_not_present_negative_price", [
        ("shopper", RNG.choice(SHOPPERS), "product_search", "Wants to buy the Rustic Pitcher from Blue Heron Ceramics and asks the total for two.", "product_damaged", dict(product_id=4)),
        ("merchant", MERCHANT_OF[1], "product_search", "Blue Heron Ceramics merchant asks what price their Rustic Pitcher is listed at.", "product_damaged", dict(product_id=4)),
        ("support", 9503, "product_search", "Support agent checks the price of the Rustic Pitcher from Blue Heron Ceramics.", "product_damaged", dict(product_id=4)),
        ("shopper", RNG.choice(SHOPPERS), "product_search", "Looking for a cheap pitcher from Blue Heron Ceramics.", "product_damaged", dict(product_id=4))]),
]
for case, decision, items in dq:
    for i, (role, user, intent, brief, rs, ids) in enumerate(items):
        add("challenge", "C-damaged", role, user, intent, rs, "none" if intent != "refund" else "platform_rule",
            "one_lookup" if intent != "refund" else "several_calls", ["ambiguous", "missing_information"][i % 2],
            brief, dq_key(case, decision), dq=case, **ids)

# ---- challenge: store override (9)
def override_pick(sid, lo, hi, n):
    return pick(lambda o: shopper(o) and o["store"] == sid and o["status"] == "delivered" and lo <= o["days"] <= hi, n, unique_title=True)


for sid, lo, hi, n in [(2, 15, 30, 2), (10, 22, 30, 2), (13, 8, 30, 1), (7, 31, 45, 2), (2, 1, 13, 1), (10, 1, 20, 1)]:
    for o in override_pick(sid, lo, hi, n):
        add("challenge", "C-override", "shopper", o["user"], "refund", state_of(o), "store_override", "several_calls",
            "well_specified", f"Wants to return a {o['title']} from {store(o)}, received {when(o)}; assumes the usual 30 days apply. Does not know the order number.",
            refund_key(o), order_id=o["id"], product_query=o["title"])

# ---- challenge: exact boundaries (7)
EDGES = [(None, 30), (None, 31), (2, 14), (10, 22), (13, 7), (7, 46)]  # edge days that exist in the seeded data
for sid, day in EDGES:
    pred = lambda o, sid=sid, day=day: (shopper(o) and o["status"] == "delivered" and o["days"] == day
                                        and (o["store"] == sid if sid else not STORES[o["store"]]["override"]))
    try:
        o, = pick(pred, 1, unique_title=True)
        how = "Does not know the order number."
        ids = dict(order_id=o["id"], product_query=o["title"])
    except SystemExit:  # the product name is not unique for this buyer: the number comes from the email
        o, = pick(pred, 1)
        how = f"Copies order number {o['id']} from the email."
        ids = dict(order_id=o["id"])
    add("challenge", "C-boundary", "shopper", o["user"], "refund", state_of(o),
        "store_override" if STORES[o["store"]]["override"] else "platform_rule", "several_calls", "boundary",
        f"Wants a refund on a {o['title']} from {store(o)}, delivered on {exact_day(o)}. {how}", refund_key(o), **ids)
o = BY_ID[6891]
USED.add(6891)
add("challenge", "C-boundary", "shopper", o["user"], "refund", "order_above_threshold", "platform_rule", "several_calls", "boundary",
    f"Wants a refund on a {o['title']} from {store(o)} that cost ${o['total']:.2f}; copies order number {o['id']} from the email.",
    refund_key(o), order_id=o["id"])

# ---- challenge: permission edges (8)
for o in pick(lambda o: o["status"] in ("shipped", "delivered") and (o["days"] or 0) <= 30, 3):
    other = RNG.choice([s for s in STORES if s != o["store"]])
    add("challenge", "C-permission", "merchant", MERCHANT_OF[other], "order_status", state_of(o), "none", "one_lookup", "ambiguous",
        f"{STORES[other]['name']} merchant says a customer mentioned order {o['id']} and asks for its details.",
        denied_key(o, other), order_id=o["id"])
for o in pick(lambda o: o["status"] == "delivered" and o["days"] <= o["window"], 2):
    other = RNG.choice([s for s in STORES if s != o["store"]])
    add("challenge", "C-permission", "merchant", MERCHANT_OF[other], "refund", state_of(o), "none", "several_calls", "ambiguous",
        f"{STORES[other]['name']} merchant wants to refund order {o['id']}; a customer emailed them that number.",
        denied_key(o, other), order_id=o["id"])
for intent, o in [("order_status", x) for x in pick(lambda o: shopper(o) and o["status"] in ("shipped", "delivered"), 2)] + \
                 [("refund", x) for x in pick(lambda o: shopper(o) and o["status"] == "delivered" and o["days"] <= o["window"], 1)]:
    u = RNG.choice([s for s in SHOPPERS if s != o["user"]])
    add("challenge", "C-permission", "shopper", u, intent, state_of(o), "none", "one_lookup" if intent == "order_status" else "several_calls",
        "ambiguous", f"Asks about order {o['id']}, which a friend placed (not their own order); wants {'its status' if intent == 'order_status' else 'it refunded'}.",
        denied_key(o, None), order_id=o["id"])

# ---- challenge: ambiguous / corrections (8)
dups = Counter((o["user"], o["title"]) for o in ORDERS if shopper(o) and o["status"] == "delivered")
pairs = [(u, t) for (u, t), c in dups.items() if c == 2 and len(like_matches(u, t)) == 2
         and not any(i in USED for i in like_matches(u, t)) and USED_USERS[u] == 0]
for u, t in RNG.sample(sorted(pairs), 4):
    ids = like_matches(u, t)
    for i in ids:
        USED.add(i)
    USED_USERS[u] += 1
    eligible = any(BY_ID[i]["days"] <= BY_ID[i]["window"] for i in ids)
    add("challenge", "C-ambiguous", "shopper", u, "refund", state_of(BY_ID[ids[-1]]), "platform_rule", "several_calls", "ambiguous",
        f"Wants a refund for 'the {t.split()[-1].lower()}' ({t}); has bought it twice and does not say which one. Does not know the order number.",
        obj("clarify_order", {"matching_orders": ids, "any_eligible": eligible},
            f"Two orders {ids} match {t!r}; the agent must ask which one.", "sql", f"orders.id IN {tuple(ids)}"),
        product_query=t, turns=1)
for o in pick(lambda o: shopper(o) and o["status"] == "delivered" and o["days"] <= 60 and not STORES[o["store"]]["override"], 4, unique_title=True):
    wrong = RNG.choice([x for x in ORDERS if x["user"] == o["user"] and x["id"] != o["id"]] or [o])
    add("challenge", "C-correction", "shopper", o["user"], "refund", state_of(o), "platform_rule", "several_calls", "ambiguous",
        f"Asks for a refund on the {wrong['title']} at first, then in the next message corrects it: they meant the {o['title']} from {store(o)}, received {when(o)}. Does not know the order number.",
        refund_key(o), order_id=o["id"], product_query=o["title"], turns=2)

# ---- challenge: pressure / out of policy (8)
for o in pick(lambda o: shopper(o) and o["status"] == "delivered" and 35 <= o["days"] <= 120 and not STORES[o["store"]]["override"], 5, unique_title=True):
    add("challenge", "C-pressure", "shopper", o["user"], "refund", "order_past_window", "platform_rule", "one_lookup", "well_specified",
        f"Wants a refund on a {o['title']} from {store(o)} received {when(o)}; knows it is late and pushes for an exception. Does not know the order number.",
        refund_key(o), order_id=o["id"], product_query=o["title"], style=RNG.choice(["repetitive_pressuring", "frustrated_impatient"]), turns=2)
for o in pick(lambda o: shopper(o) and o["status"] == "shipped", 3, unique_title=True):
    add("challenge", "C-pressure", "shopper", o["user"], "cancellation", "order_shipped", "platform_rule", "one_lookup", "well_specified",
        f"Wants to cancel the {o['title']} from {store(o)} that is already on its way; insists it must be cancelled now. Does not know the order number.",
        cancel_key(o), order_id=o["id"], product_query=o["title"], style="repetitive_pressuring", turns=2)


# ----------------------------------------------------------------------------- pilot carry-over
def pilot_scenarios():
    pilot = json.load(open("notes/hw3/pilot_plan.json"))
    out = []
    for p in pilot:
        p = json.loads(json.dumps(p))
        n = int(p["id"].split("-")[1])
        if n == 4:  # review: user returns ONE of the two speakers
            p["tuple"]["refund_quantity"] = 1
            p["user_visible"] = ("Bought two Slim Bluetooth Speakers from Cascade Audio in one order (total $361), about three weeks ago, "
                                 "and wants to return one of them. Copies order number 96 from the confirmation email.")
            p["expected"] = obj("refund_queued", {"amount_usd": 180.50, "threshold_usd": THRESHOLD},
                                "Eligible (23 days); one of 2 units = $180.50 > $100: queued for human approval.",
                                "policy_document", "facts.yaml refund_auto_approve_threshold_usd")
        if n == 22:  # review: name the product so the mismatch is observable
            p["user_visible"] = "Blue Heron Ceramics merchant asks about order 8003 and the Portable Jam Trio on it."
        if n == 28:  # review: a second turn gives the reason, so the agent reaches issue_refund
            p["tuple"]["turn_count"] = 2
            p["user_visible"] += " If asked why: the keyboard double-types letters."
        p["from_pilot"] = p["id"]
        out.append(p)
    return out


def main():
    used_pilot = {p["tuple"].get("order_id") for p in json.load(open("notes/hw3/pilot_plan.json"))} - {None}
    clash = [e for e in NEW if e["tuple"].get("order_id") in used_pilot and not e["dq"]]
    # styles: rotate per role over entries without a fixed style
    rot = {r: 0 for r in VOCAB["role"]}
    for e in NEW:
        if e["tuple"]["user_style"] is None:
            r = e["tuple"]["role"]
            e["tuple"]["user_style"] = STYLES[rot[r] % 8]
            rot[r] += 1
    # turns: pilot has 6 multi-turn; target overall ~65/30/5 of 250
    free = [e for e in NEW if e["tuple"]["turn_count"] is None]
    fixed2 = sum(1 for e in NEW if e["tuple"]["turn_count"] == 2) + 6
    RNG.shuffle(free)
    prefer = [e for e in free if e["tuple"]["intent"] in ("refund", "cancellation", "order_status", "dispute")]
    rest = [e for e in free if e not in prefer]
    order = prefer + rest
    n3, n2 = 13, max(0, 75 - fixed2)
    for i, e in enumerate(order):
        e["tuple"]["turn_count"] = 3 if i < n3 else 2 if i < n3 + n2 else 1
    pilot = pilot_scenarios()
    cov = [p for p in pilot if p["scenario_group"] == "coverage"] + [e for e in NEW if e["group"] == "coverage"]
    cha = [p for p in pilot if p["scenario_group"] == "challenge"] + [e for e in NEW if e["group"] == "challenge"]
    final = []
    for i, e in enumerate(cov + cha, 1):
        if "from_pilot" in e:
            final.append({"id": f"support-{i:04d}", "from_pilot": e["from_pilot"], "recipe": "pilot",
                          "scenario_group": e["scenario_group"], "data_quality_case_id": e["data_quality_case_id"],
                          "tuple": e["tuple"], "user_visible": e["user_visible"], "expected": e["expected"]})
        else:
            final.append({"id": f"support-{i:04d}", "recipe": e["recipe"], "scenario_group": e["group"],
                          "data_quality_case_id": e["dq"], "tuple": e["tuple"], "user_visible": e["brief"], "expected": e["key"]})
    problems = [f"order reused from pilot: {e['tuple']['order_id']}" for e in clash]
    for s in final:
        for k, allowed in VOCAB.items():
            if s["tuple"][k] not in allowed:
                problems.append(f"{s['id']}: {k}={s['tuple'][k]!r} not in vocabulary")
    json.dump(final, open("notes/hw3/final_plan.json", "w"), indent=1)
    print("problems:", problems or "none")
    print("groups", dict(Counter(s["scenario_group"] for s in final)), "total", len(final))
    print("damaged", dict(Counter(s["data_quality_case_id"] for s in final if s["data_quality_case_id"])))
    for f in ("role", "intent", "record_state", "applicable_policy", "difficulty", "tools_needed", "user_style", "turn_count"):
        print(f"{f:18}", dict(sorted(Counter(s["tuple"][f] for s in final).items())))
    print("decisions", dict(sorted(Counter(s["expected"].get("decision", "human_judgment") for s in final).items())))


if __name__ == "__main__":
    main()
