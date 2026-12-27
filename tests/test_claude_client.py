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


def test_session_route_exports_the_same_request_and_never_calls_the_api(tmp_path, monkeypatch):
    """CLAUDE_QUA_PHIEN=1: the request waits in work/phien, the agent's answer is validated, cost 0, no API model named."""
    import json

    import pytest
    from commentary import claude_client as cc
    monkeypatch.setenv("CLAUDE_QUA_PHIEN", "1")
    monkeypatch.setattr(cc, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(cc, "SESSION_DIR", tmp_path / "phien")
    monkeypatch.setattr(cc, "LEDGER", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(cc, "_client", lambda: pytest.fail("the API was called"))
    schema = {"type": "object", "properties": {"score": {"type": "number"}}, "required": ["score"], "additionalProperties": False}
    (tmp_path / "a.jpg").write_bytes(b"anh")
    ask = lambda: cc.ask_json("vision_qa_v3", "HE", [{"type": "text", "text": "Khung 0:"}, cc.image_block(tmp_path / "a.jpg")], schema)
    with pytest.raises(cc.ApiUnavailable, match="waiting for the session"):
        ask()
    d = next((tmp_path / "phien").iterdir())
    assert (d / "image_00.jpg").read_bytes() == b"anh" and "image_00.jpg" in (d / "user.md").read_text()
    (d / "answer.json").write_text('{"score": "bay"}')
    with pytest.raises(Exception):
        ask()
    (d / "answer.json").write_text('{"score": 7.5}')
    data, r = ask()
    assert data == {"score": 7.5} and r.cost_usd == 0 and r.model == cc.SESSION_MODEL
    assert json.loads((tmp_path / "ledger.jsonl").read_text().splitlines()[-1])["model"] == cc.SESSION_MODEL


def test_the_session_judge_is_only_ever_corrected_downwards():
    from quality_control import qa_v3 as Q
    import json
    d = json.loads(Q.SESSION_BIAS.read_text())
    for k, b in d["bias"].items():
        assert abs(b - sum(c["session"][k] - c["api"][k] for c in d["controls"]) / len(d["controls"])) < 0.001
        assert Q.session_score(k, 7.5) <= 7.5 and Q.session_score(k, 7.5) <= 7.5 - b + 1e-9 or b < 0
    assert Q.session_score("mobile", 7.8) == 6.9          # WCL100: just under, not rounded up
