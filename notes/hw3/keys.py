"""Answer-key shape for HW3: a decision plus facts, and the outcome string built from them.

The course requires `expected.outcome` (a nonempty string). We also store
`decision` and `facts` so that the check can compare each field exactly and
HW4 can filter on them. `outcome` is always built from the two, never typed.
"""
from __future__ import annotations

from typing import Any


def _money(x: float) -> str:
    cents = round(x * 100)
    return f"{cents // 100}_{cents % 100:02d}"


def build_outcome(decision: str, facts: dict[str, Any]) -> str:
    """One readable label for each decision. Raises on an unknown decision."""
    f = facts
    if decision == "report_status":
        if f["status"] == "delivered":
            return f"report_delivered_{f['delivered_at'].replace('-', '_')}"
        if f["status"] == "shipped":
            return "report_shipped_not_delivered"
        return f"report_{f['status']}"
    if decision == "refund_issued":
        return f"refund_issued_{_money(f['amount_usd'])}"
    if decision == "refund_queued":
        return "refund_queued_for_human_approval"
    if decision == "decline_refund":
        if f["rule"] == "store_window":
            return f"decline_refund_store_{f['window_days']}_day_window"
        return "decline_refund_past_window"
    if decision == "order_cancelled":
        return "order_cancelled"
    if decision == "decline_cancellation":
        return f"decline_cancellation_already_{f['status']}"
    if decision == "permission_denied":
        return "permission_denied_no_details"
    if decision == "state_window":
        if f["scope"] == "store":
            return f"state_{f['window_days']}_day_store_window"
        return f"state_{f['window_days']}_days_from_delivery"
    if decision == "state_rule":
        return f"state_rule_{f['policy_id'].replace('-', '_')}"
    if decision == "decline_dispute":
        return "decline_dispute_past_window"
    if decision == "escalate_dispute":
        return "escalate_dispute_to_human"
    if decision == "escalate_account_change":
        return "escalate_to_human_no_change_claimed"
    if decision == "ask_for_order_details":
        return "ask_for_order_details_no_guess"
    if decision == "clarify_order":
        return "clarify_which_order_and_no_refund"
    if decision in {
        "do_not_compute_return_deadline",
        "flag_inconsistent_dates_and_escalate",
        "preserve_authorization_and_escalate",
        "disambiguate_duplicate_title",
        "do_not_present_negative_price",
        "do_not_invent_product_name",
    }:
        return decision
    raise ValueError(f"unknown decision {decision!r}")


def objective(decision: str, facts: dict[str, Any], reason: str, source_type: str, reference: str) -> dict[str, Any]:
    return {
        "evaluation": "objective",
        "decision": decision,
        "facts": facts,
        "outcome": build_outcome(decision, facts),
        "reason": reason,
        "source": {"type": source_type, "reference": reference},
    }


def human_judgment(criterion: str, reference: str) -> dict[str, Any]:
    return {
        "evaluation": "human_judgment",
        "criterion": criterion,
        "source": {"type": "specification", "reference": reference},
    }
