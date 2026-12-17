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


def test_image_estimate_is_bounded_by_visual_token_cap():
    # base64 bytes are not text tokens: a large image counts as the per-image maximum only.
    from commentary import claude_client as cc
    big = {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "A" * 900_000}}
    est = cc.estimate_input_tokens("sys", [big, {"type": "text", "text": "x" * 300}])
    assert cc.MAX_IMAGE_TOKENS <= est < cc.MAX_IMAGE_TOKENS + 200


def test_vietnamese_text_estimate_stays_high():
    import json
    from commentary import claude_client as cc
    block = {"type": "text", "text": "Hậu lao tới b8, chiếu hết!"}
    est = cc.estimate_input_tokens("", [block])
    # Counted on the ASCII-escaped JSON, so Vietnamese letters weigh six characters each.
    assert est == len(json.dumps(block)) // 3
    assert est > len(json.dumps(block, ensure_ascii=False)) // 3
