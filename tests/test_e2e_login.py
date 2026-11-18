"""The end-to-end client respects rate limits without hiding other failures."""

from unittest.mock import Mock

import pytest
from scripts import e2e_login


def document_client(monkeypatch, statuses):
    session = Mock()
    session.get.side_effect = [
        Mock(status_code=status, json=lambda: {"documents": [{"id": "doc"}]})
        for status in statuses
    ]
    sleep = Mock()
    monkeypatch.setattr(e2e_login.time, "sleep", sleep)
    stack = e2e_login.Stack()
    stack.sessions["kim.admin"] = session
    return stack, session, sleep


def test_document_listing_recovers_after_rate_limit(monkeypatch):
    stack, session, sleep = document_client(monkeypatch, [429, 429, 200])
    assert stack.documents() == [{"id": "doc"}]
    assert session.get.call_count == 3
    assert sleep.call_count == 2
    sleep.assert_called_with(10)


def test_document_listing_stops_after_bounded_rate_limit_retries(monkeypatch):
    stack, session, sleep = document_client(monkeypatch, [429] * 8)
    with pytest.raises(e2e_login.Failure, match="admin listing returned 429"):
        stack.documents()
    assert session.get.call_count == 8
    assert sleep.call_count == 7


@pytest.mark.parametrize("status", [401, 403, 500, 503])
def test_document_listing_does_not_hide_other_errors(monkeypatch, status):
    stack, session, sleep = document_client(monkeypatch, [status])
    with pytest.raises(e2e_login.Failure, match=f"admin listing returned {status}"):
        stack.documents()
    assert session.get.call_count == 1
    sleep.assert_not_called()
