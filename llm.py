"""llm.py: one tiny client for any OpenAI-compatible chat API (Groq, Gemini, OpenAI...).

Standard library only, so the project runs with no `pip install`.

Config comes from environment variables (or a local .env file, see .env.example):
  LLM_PROVIDER   groq | gemini | openai | mock   (mock = offline, fake answers, for testing the pipeline)
  LLM_API_KEY    your key (never commit it)
  LLM_BASE_URL   optional override of the provider's base URL
  BIG_MODEL      model used by the baseline (and by Brew Buddy for hard questions)
  SMALL_MODEL    cheap model used by Brew Buddy for simple questions
  MIN_GAP_S      minimum seconds between two calls (free tiers have low tokens-per-minute limits)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request


def _load_dotenv(path=".env"):
    """Minimal .env reader: KEY=VALUE lines, # comments. Real env vars win."""
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.split(" #", 1)[0]  # allow "KEY=value   # comment" like .env.example uses
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()
# Windows consoles default to cp1252, which cannot print "₹" or Hindi text.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROVIDERS = {
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "openai": "https://api.openai.com/v1",
}

PROVIDER = os.environ.get("LLM_PROVIDER", "groq").lower()
BASE_URL = os.environ.get("LLM_BASE_URL") or PROVIDERS.get(PROVIDER, "")
API_KEY = os.environ.get("LLM_API_KEY", "")
BIG_MODEL = os.environ.get("BIG_MODEL", "openai/gpt-oss-120b")
SMALL_MODEL = os.environ.get("SMALL_MODEL", "openai/gpt-oss-20b")
MIN_GAP_S = float(os.environ.get("MIN_GAP_S", "0" if PROVIDER == "mock" else "12"))
REASONING_EFFORT = os.environ.get("REASONING_EFFORT", "low")
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "600"))

# Filled after every call so callers can record it without changing the
# (text, input_tokens, output_tokens) return shape the starter code expects.
LAST_CALL = {}
_last_call_started = 0.0


def call_llm(system, user, model=None, max_tokens=None):
    """Returns (answer_text, input_tokens, output_tokens), using the provider's own usage numbers.

    LAST_CALL["wait_s"] holds time spent sleeping (rate-limit pacing + retry back-off),
    so callers can subtract it and report the model's real latency.
    """
    global _last_call_started
    model = model or BIG_MODEL
    LAST_CALL.clear()
    LAST_CALL.update(model=model, retries=0, wait_s=0.0)

    gap = MIN_GAP_S - (time.time() - _last_call_started)
    if gap > 0:
        time.sleep(gap)
        LAST_CALL["wait_s"] += gap
    _last_call_started = time.time()

    if PROVIDER == "mock":
        return _mock(system, user)
    if not API_KEY:
        raise RuntimeError("LLM_API_KEY is not set. Copy .env.example to .env and add your key "
                           "(or set LLM_PROVIDER=mock for an offline dry run).")

    body = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0.2,
        "max_tokens": max_tokens or MAX_TOKENS,
    }
    if "gpt-oss" in model:
        # gpt-oss models "think" before answering and bill those tokens as output.
        # Low effort keeps that small; the hidden reasoning is still counted in output_tokens.
        body["reasoning_effort"] = REASONING_EFFORT

    data = _post(f"{BASE_URL}/chat/completions", body)
    text = (data["choices"][0]["message"].get("content") or "").strip()
    usage = data.get("usage") or {}
    return text, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)


def _post(url, body, max_retries=6):
    payload = json.dumps(body).encode("utf-8")
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, data=payload, method="POST", headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
            # Some providers sit behind a CDN that rejects the default "Python-urllib" agent.
            "User-Agent": "daily-brew-eval/1.0",
        })
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            if e.code in (429, 500, 502, 503) and attempt < max_retries:
                wait = float(e.headers.get("retry-after") or 2 ** (attempt + 1))
                wait = min(wait, 65)
                print(f"  [llm] HTTP {e.code}, retrying in {wait:.0f}s")
                time.sleep(wait)
                LAST_CALL["retries"] += 1
                LAST_CALL["wait_s"] += wait
                continue
            raise RuntimeError(f"LLM call failed: HTTP {e.code}: {detail}") from None
    raise RuntimeError("LLM call failed after retries")


def _mock(system, user):
    """Offline stand-in: fake answer, token counts estimated as chars/4. Never use for reported numbers."""
    time.sleep(0.01)
    return f"[mock answer to: {user[:60]}]", (len(system) + len(user)) // 4, 30
