"""Budget-tracked Claude API client for the chess video factory.

Rules (see API_COST.md):
- Key comes from ANTHROPIC_API_KEY or CLAUDE_API_KEY (env / GitHub Secrets). Never logged.
- Calls go to the first-party endpoint https://api.anthropic.com. The session-level
  ANTHROPIC_BASE_URL (used by tooling) is deliberately ignored; override only with
  CLAUDE_API_BASE_URL.
- Every call is priced and appended to evidence/api_cost_ledger.jsonl (no secrets, no prompts).
- Identical requests are served from a disk cache (.cache/claude/) -> no duplicate spend.
- A hard budget (API_BUDGET_USD, default 5.00) is checked BEFORE each call using a
  worst-case estimate; the call is refused if it could exceed the budget.
- The LLM never chooses chess moves; it only writes text from engine facts.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "evidence" / "api_cost_ledger.jsonl"
CACHE_DIR = ROOT / ".cache" / "claude"

# USD per 1M tokens (first-party API, cached reference table 2026-11).
# cache_write = 5-minute ephemeral write (1.25x input); cache_read as published.
PRICING = {
    "claude-opus-5-5":   {"input": 4.00, "output": 20.00, "cache_write": 5.00,  "cache_read": 0.20},
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "cache_write": 2.50,  "cache_read": 0.10},
    "claude-haiku-5-5":  {"input": 0.10, "output": 0.50,  "cache_write": 0.125, "cache_read": 0.01},
}

# Task tier -> model. Strong model for script/vision/complex; cheap model for simple text.
MODEL_FOR = {
    "commentary": "claude-opus-5-5",
    "storyboard": "claude-opus-5-5",
    "vision_qa": "claude-opus-5-5",
    "vision_qa_v3": "claude-opus-5-5",
    "vision_qa_short": "claude-opus-5-5",
    "fact_check": "claude-haiku-5-5",
    "seo": "claude-haiku-5-5",
    "simple": "claude-haiku-5-5",
}


class BudgetExceeded(RuntimeError):
    pass


class ApiUnavailable(RuntimeError):
    pass


@dataclass
class Result:
    text: str
    model: str
    usage: dict
    cost_usd: float
    cached: bool
    stop_reason: str


def _api_key() -> str | None:
    return os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY")


def budget_usd() -> float:
    try:
        return float(os.environ.get("API_BUDGET_USD", "5.00"))
    except ValueError:
        return 5.00


def spent_usd() -> float:
    total = 0.0
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not rec.get("cached"):
                total += float(rec.get("cost_usd", 0.0))
    return round(total, 6)


def price(model: str, usage: dict) -> float:
    p = PRICING.get(model)
    if p is None:  # unknown model (e.g. a fallback): price at Opus rates, conservative
        p = PRICING["claude-opus-5-5"]
    return (
        usage.get("input_tokens", 0) * p["input"]
        + usage.get("output_tokens", 0) * p["output"]
        + usage.get("cache_creation_input_tokens", 0) * p["cache_write"]
        + usage.get("cache_read_input_tokens", 0) * p["cache_read"]
    ) / 1_000_000


def _ledger(rec: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")


def _client():
    try:
        import anthropic
    except ImportError as e:  # pragma: no cover
        raise ApiUnavailable("anthropic SDK not installed: pip install anthropic") from e
    key = _api_key()
    if not key:
        raise ApiUnavailable("No ANTHROPIC_API_KEY / CLAUDE_API_KEY in environment")
    base = os.environ.get("CLAUDE_API_BASE_URL", "https://api.anthropic.com")
    return anthropic, anthropic.Anthropic(api_key=key, base_url=base, max_retries=2, timeout=600)


def image_block(path: str | Path) -> dict:
    data = Path(path).read_bytes()
    media = "image/png" if str(path).lower().endswith(".png") else "image/jpeg"
    return {"type": "image", "source": {"type": "base64", "media_type": media,
                                         "data": base64.standard_b64encode(data).decode()}}


# Upper bound of visual tokens for one image on the high-resolution tier (Opus 4.7 and later,
# Opus 5.5 included): larger images are downscaled to fit 2576 px and 4784 tokens before billing.
MAX_IMAGE_TOKENS = 4784


def estimate_input_tokens(system: str, user_content: list) -> int:
    """Conservative input-token bound for the budget pre-check.

    Text counts as one token per 3 characters of its ASCII-escaped JSON (each Vietnamese letter
    becomes a 6-character escape, so the bound stays high for Vietnamese).
    An image counts as the per-image maximum: its base64 bytes are not text tokens, and counting
    them as text inflated a 10-frame vision call about fifty-fold.
    """
    n = len(system) // 3
    for block in user_content:
        if isinstance(block, dict) and block.get("type") == "image":
            n += MAX_IMAGE_TOKENS
        else:
            n += len(json.dumps(block)) // 3
    return n


SESSION_DIR = CACHE_DIR.parent.parent / "work" / "phien"
SESSION_MODEL = "claude-code-session"


def _qua_phien(key: str, task: str, label: str, system: str, user_content: list, schema: dict | None) -> Result:
    """CLAUDE_QUA_PHIEN=1 (owner, 27/12/2026: the API account is at its limit, use the quota of the Claude Code account).
    The same request is written to work/phien/<key>/ for an agent of the session, which writes answer.json; the next run
    reads it. No API call and no cost; reports and ledger name SESSION_MODEL, never an API model."""
    d = SESSION_DIR / key[:16]
    ans = d / "answer.json"
    if ans.exists():
        text = ans.read_text()
        if schema is not None:
            import jsonschema
            jsonschema.validate(json.loads(text), schema)
        _ledger({"ts": time.time(), "task": task, "label": label, "model": SESSION_MODEL, "cached": False,
                 "usage": {}, "cost_usd": 0.0, "request_sha": key[:16]})
        return Result(text, SESSION_MODEL, {}, 0.0, False, "end_turn")
    d.mkdir(parents=True, exist_ok=True)
    parts, n = [], 0
    for b in user_content:
        if b.get("type") == "image":
            f = d / f"image_{n:02d}.{'png' if b['source']['media_type'].endswith('png') else 'jpg'}"
            f.write_bytes(base64.standard_b64decode(b["source"]["data"]))
            parts.append(f"[image: {f}]")
            n += 1
        else:
            parts.append(b["text"])
    (d / "system.md").write_text(system)
    (d / "user.md").write_text("\n\n".join(parts))
    (d / "schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=1))
    (d / "about.json").write_text(json.dumps({"task": task, "label": label, "images": n}, ensure_ascii=False))
    raise ApiUnavailable(f"waiting for the session's answer: {d}")


def ask(
    task: str,
    system: str,
    content: str | list,
    *,
    max_tokens: int = 4000,
    effort: str = "medium",
    json_schema: dict | None = None,
    model: str | None = None,
    label: str = "",
    use_cache: bool = True,
) -> Result:
    """One Messages API call with cost control. `task` selects the model tier."""
    model = model or MODEL_FOR.get(task, "claude-haiku-5-5")
    user_content = content if isinstance(content, list) else [{"type": "text", "text": content}]
    request = {
        "model": model,
        "max_tokens": max_tokens,
        # Stable system prompt first, cached; volatile content goes in the user turn.
        "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": user_content}],
        "output_config": {"effort": effort},
    }
    if json_schema is not None:
        request["output_config"]["format"] = {"type": "json_schema", "schema": json_schema}

    key = hashlib.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    cache_file = CACHE_DIR / f"{key}.json"
    if use_cache and cache_file.exists():
        c = json.loads(cache_file.read_text())
        _ledger({"ts": time.time(), "task": task, "label": label, "model": c["model"], "cached": True,
                 "usage": c["usage"], "cost_usd": 0.0, "request_sha": key[:16]})
        return Result(c["text"], c["model"], c["usage"], 0.0, True, c["stop_reason"])

    if os.environ.get("CLAUDE_QUA_PHIEN") == "1":
        return _qua_phien(key, task, label, system, user_content, json_schema)

    # Worst-case pre-check: all input uncached + full max_tokens output.
    est_in = estimate_input_tokens(system, user_content)
    p = PRICING.get(model, PRICING["claude-opus-5-5"])
    worst = (est_in * p["cache_write"] + max_tokens * p["output"]) / 1_000_000
    if spent_usd() + worst > budget_usd():
        raise BudgetExceeded(f"budget {budget_usd():.2f} USD, spent {spent_usd():.4f}, "
                             f"worst-case next call {worst:.4f}")

    anthropic, client = _client()
    kwargs = dict(request)
    t0 = time.time()
    try:
        if model in ("claude-opus-5-5", "claude-sonnet-5-5"):
            # Server-side refusal fallback (beta) — routes by refusal category.
            with client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"],
                                             fallbacks="default", **kwargs) as s:
                msg = s.get_final_message()
        else:
            with client.messages.stream(**kwargs) as s:
                msg = s.get_final_message()
    except anthropic.AuthenticationError as e:
        raise ApiUnavailable("authentication failed (check key)") from e
    except anthropic.PermissionDeniedError as e:
        raise ApiUnavailable("key lacks permission for this model") from e
    except anthropic.NotFoundError as e:
        raise ApiUnavailable(f"model not found: {model}") from e
    except anthropic.RateLimitError as e:
        raise ApiUnavailable("rate limited after retries") from e
    except anthropic.APIStatusError as e:
        raise ApiUnavailable(f"API error {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise ApiUnavailable("network error") from e

    u = msg.usage
    usage = {k: int(getattr(u, k, 0) or 0) for k in
             ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}
    served = getattr(msg, "model", model) or model
    cost = price(served, usage)
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    stop = msg.stop_reason or ""
    _ledger({"ts": time.time(), "task": task, "label": label, "model": served, "cached": False,
             "usage": usage, "cost_usd": round(cost, 6), "stop_reason": stop,
             "seconds": round(time.time() - t0, 2), "request_sha": key[:16],
             "request_id": getattr(msg, "_request_id", None)})
    if stop == "refusal":
        raise ApiUnavailable("request declined (refusal)")
    if use_cache and stop in ("end_turn", "stop_sequence"):
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps({"text": text, "model": served, "usage": usage,
                                          "stop_reason": stop}, ensure_ascii=False))
    return Result(text, served, usage, cost, False, stop)


class Truncated(RuntimeError):
    """The reply hit max_tokens, so its JSON is cut off. On Haiku 5.5 and Opus 5.5 thinking is on by default and
    counts toward max_tokens: raise max_tokens or lower effort instead of parsing a partial object."""


def ask_json(task: str, system: str, content, schema: dict, **kw) -> tuple[dict, Result]:
    r = ask(task, system, content, json_schema=schema, **kw)
    if r.stop_reason == "max_tokens":
        raise Truncated(f"{task}: reply stopped at max_tokens ({r.usage.get('output_tokens')} output tokens)")
    return json.loads(r.text), r


def summary() -> dict:
    by_model: dict[str, dict] = {}
    calls = cached = 0
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            rec = json.loads(line)
            m = by_model.setdefault(rec["model"], {"calls": 0, "cached_hits": 0, "input_tokens": 0,
                                                   "output_tokens": 0, "cache_read_input_tokens": 0,
                                                   "cache_creation_input_tokens": 0, "cost_usd": 0.0})
            if rec.get("cached"):
                m["cached_hits"] += 1
                cached += 1
                continue
            calls += 1
            m["calls"] += 1
            for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
                m[k] += rec["usage"].get(k, 0)
            m["cost_usd"] = round(m["cost_usd"] + rec["cost_usd"], 6)
    return {"budget_usd": budget_usd(), "spent_usd": spent_usd(),
            "remaining_usd": round(budget_usd() - spent_usd(), 6),
            "api_calls": calls, "cache_hits": cached, "by_model": by_model}


if __name__ == "__main__":
    r = ask("simple", "Bạn là trợ lý kiểm tra kết nối. Trả lời đúng một dòng.",
            "Trả lời: 'API hoạt động' và tên model của bạn.", max_tokens=200, effort="low",
            label="connectivity_test")
    print(r.text.strip(), "|", r.model, "| cost", f"{r.cost_usd:.6f}", "| cached", r.cached)
    print(json.dumps(summary(), indent=1))
