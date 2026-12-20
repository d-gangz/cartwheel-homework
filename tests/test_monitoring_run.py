"""Offline tests for the Homework 7 monitor (no Langfuse, no judge)."""

from __future__ import annotations

import pytest

from monitoring.run import build_conversations, split_verdicts, validate_period
from monitoring.sample import DEFAULT_RISK_GROUPS, select_traces


def _message(role: str, text: str) -> list[dict]:
    return [{"role": role, "parts": [{"type": "text", "content": text}]}]


def _trace(trace_id, scenario, time, session=None, model="m-2024-07-18", tools=()):
    return {
        "id": trace_id,
        "timestamp": time,
        "models": [model],
        "input": _message("user", f"question {trace_id}"),
        "output": _message("assistant", f"answer {trace_id}"),
        "observations": [
            {"type": "TOOL", "name": n, "start_time": time, "input": {"q": 1}, "output": {"doc": n}}
            for n in tools
        ],
        "meta": {"scenario_id": scenario, "session_id": session or f"session-{scenario}"},
    }


def test_turns_become_one_ordered_conversation_with_tool_evidence() -> None:
    traces = [
        _trace("b", "s1", "2"),
        _trace("z", "s1", "1", tools=["get_policy"]),
        _trace("a", "s2", "1"),
    ]
    records = build_conversations(traces)
    assert [r["id"] for r in records] == ["a", "b"]  # final trace id, sorted
    merged = records[1]
    assert merged["turn_count"] == 2 and merged["tools"] == ["get_policy"]
    order = ["question z", "get_policy", "answer z", "question b", "answer b"]
    positions = [merged["text"].index(part) for part in order]
    assert positions == sorted(positions)
    assert "s1" not in merged["text"]  # no scenario metadata


def test_validate_period_rejects_missing_retried_and_other_model() -> None:
    good = [_trace("a", "s1", "1"), _trace("b", "s2", "1")]
    validate_period(good, {"s1", "s2"}, "m")
    with pytest.raises(ValueError, match="missing"):
        validate_period(good, {"s1", "s2", "s3"}, "m")
    with pytest.raises(ValueError, match="separate runs"):
        validate_period([*good, _trace("c", "s1", "2", session="other")], {"s1", "s2"}, "m")
    with pytest.raises(ValueError, match="not m"):
        validate_period([*good, _trace("c", "s1", "2", model="m-large")], {"s1", "s2"}, "m")


def test_a_conversation_in_both_selections_is_judged_once_and_kept_in_both() -> None:
    records = [{"id": "a", "tools": [], "turn_count": 2}]
    plan = select_traces(records, 1, {"multi_turn": DEFAULT_RISK_GROUPS["multi_turn"]})
    assert [t["id"] for t in plan["to_judge"]] == ["a"]
    assert split_verdicts(plan, {"a": 1}) == ({"a": 1}, {"a": 1})


def test_select_traces_rejects_bad_input() -> None:
    for rate in (0, 1.1):
        with pytest.raises(ValueError):
            select_traces([{"id": "a"}], rate, {})
    with pytest.raises(ValueError):
        select_traces([{"text": "no id"}], 0.5, {})
