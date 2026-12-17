"""Cost-control and parsing guards of the Claude client (no network: `ask` is stubbed)."""
import pytest

from commentary import claude_client as cc


def _stub(text, stop):
    return lambda *a, **k: cc.Result(text, "claude-haiku-5-5", {"output_tokens": 2500}, 0.001, False, stop)


def test_truncated_json_is_an_explicit_error(monkeypatch):
    monkeypatch.setattr(cc, "ask", _stub('{"title": "cut of', "max_tokens"))
    with pytest.raises(cc.Truncated):
        cc.ask_json("seo", "s", "c", {"type": "object"})


def test_complete_json_parses(monkeypatch):
    monkeypatch.setattr(cc, "ask", _stub('{"title": "ok"}', "end_turn"))
    data, r = cc.ask_json("seo", "s", "c", {"type": "object"})
    assert data == {"title": "ok"} and r.stop_reason == "end_turn"


def test_budget_never_unlimited(monkeypatch):
    monkeypatch.delenv("API_BUDGET_USD", raising=False)
    assert 0 < cc.budget_usd() < float("inf")
