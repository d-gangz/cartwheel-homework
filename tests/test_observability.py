"""Homework 2, Part D: authentication tests for the session endpoints.

These tests run offline. They need no Langfuse, no Docker, and no model
provider key: the checks fail before the agent would run.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException

from server import app as server_app


@pytest.fixture
def clean_sessions(world: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Start with no sessions, and keep conversation memory out of the repo."""
    server_app._SESSIONS.clear()
    monkeypatch.setattr(server_app, "SESSIONS_DB", tmp_path / "sessions.db")
    yield
    server_app._SESSIONS.clear()


def test_create_session_rejects_role_that_differs_from_database(clean_sessions) -> None:
    # User 1 is a shopper in the database; claiming "support" must fail.
    with pytest.raises(HTTPException) as exc:
        server_app.create_session(server_app.SessionCreate(user_id=1, role="support"))

    assert exc.value.status_code == 403
    assert server_app._SESSIONS == {}  # no session is created for a false claim


def test_token_for_one_session_cannot_authorize_another(
    clean_sessions, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def agent_must_not_run(*args, **kwargs):
        raise AssertionError("the agent ran for an unauthorized request")

    monkeypatch.setattr(server_app.Runner, "run", agent_must_not_run)

    shopper = server_app.create_session(server_app.SessionCreate(user_id=1, role="shopper"))
    merchant = server_app.create_session(
        server_app.SessionCreate(user_id=9002, role="merchant")
    )

    # The merchant's valid token, sent to the shopper's session.
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            server_app.post_message(
                shopper["session_id"],
                server_app.MessageIn(message="Show my recent orders."),
                authorization=f"Bearer {merchant['token']}",
            )
        )

    assert exc.value.status_code == 403
