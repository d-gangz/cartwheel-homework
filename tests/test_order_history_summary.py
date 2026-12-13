"""Tests for the student-designed HW1 tool `order_history_summary` (offline)."""

from __future__ import annotations

import sqlite3

from agent import tools
from agent.agent import TOOLS_BY_ROLE
from agent.auth import AuthContext

SHOPPER_1 = AuthContext(user_id=1, role="shopper")
MERCHANT_STORE_2 = AuthContext(user_id=9002, role="merchant", store_id=2)
SUPPORT = AuthContext(user_id=9501, role="support")


def _owners(db_path, order_ids: list[int], column: str) -> set[int]:
    conn = sqlite3.connect(db_path)
    try:
        marks = ",".join("?" * len(order_ids))
        rows = conn.execute(f"SELECT {column} FROM orders WHERE id IN ({marks})", order_ids)
        return {row[0] for row in rows}
    finally:
        conn.close()


def test_shopper_sees_only_own_orders_with_names(world: dict) -> None:
    result = tools.order_history_summary(SHOPPER_1)
    assert result["ok"] is True
    ids = [o["order_id"] for o in result["orders"]]
    assert _owners(world["db"], ids, "user_id") == {1}
    order_4127 = next(o for o in result["orders"] if o["order_id"] == 4127)
    assert order_4127["product_name"]
    assert order_4127["store_name"] == "Blue Heron Ceramics"


def test_count_limit_and_total(world: dict) -> None:
    result = tools.order_history_summary(SHOPPER_1)
    conn = sqlite3.connect(world["db"])
    try:
        total = conn.execute("SELECT COUNT(*) FROM orders WHERE user_id = 1").fetchone()[0]
    finally:
        conn.close()
    assert result["count"] == len(result["orders"]) == min(total, tools.DEFAULT_ORDER_LIMIT)
    assert result["total_count"] == total
    dates = [o["ordered_at"] for o in result["orders"]]
    assert dates == sorted(dates, reverse=True)


def test_merchant_sees_only_own_store(world: dict) -> None:
    result = tools.order_history_summary(MERCHANT_STORE_2)
    assert result["ok"] is True
    ids = [o["order_id"] for o in result["orders"]]
    assert ids and _owners(world["db"], ids, "store_id") == {2}
    assert 4127 not in ids  # order 4127 belongs to store 1


def test_support_gets_invalid_argument(world: dict) -> None:
    result = tools.order_history_summary(SUPPORT)
    assert result["ok"] is False
    assert result["error"] == "invalid_argument"


def test_registered_for_shopper_and_merchant_only() -> None:
    names = {role: {t.name for t in tools_} for role, tools_ in TOOLS_BY_ROLE.items()}
    assert "order_history_summary" in names["shopper"]
    assert "order_history_summary" in names["merchant"]
    assert "order_history_summary" not in names["support"]
