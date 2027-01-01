"""One function, ask(), for every LLM call: cached on disk, throttled, retried."""
import hashlib
import json
import os
import time
from pathlib import Path

import requests

# Groq limits each model separately (100 calls and 200,000 tokens a day, refilled bit by bit),
# so the jobs are spread over three models.
PLAYER_MODEL = "gemini-3.5-flash-lite"  # used for nothing else, and never swapped
PROPOSE_MODEL = "openai/gpt-oss-20b"
CLUE_MODEL = "qwen/qwen3.8-27b"
LESSON_MODEL = "openai/gpt-oss-120b"
FACT_MODEL = "openai/gpt-oss-20b"       # does the passage support the clue?
BLIND_MODEL = "qwen/qwen3.8-27b"        # can the clue be solved without the news?

GAP_SECONDS = 5                  # at least this long between calls to one model
GROQ_TOKENS_PER_MINUTE = 8000    # a big Groq call must also "pay back" its tokens in time
QWEN_OUTPUT_PER_MINUTE = 1000    # Qwen has a second, tighter limit on what it writes
RETRY_WAITS = [5, 10, 20, 40]
LONGEST_WAIT = 1800              # daily quotas refill bit by bit, so waiting is better than stopping
CACHE = Path("cache/llm")

next_call = {}   # model -> earliest time of its next call
usage = {}       # "job (model)" -> {"calls", "failed", "tokens"} for this run


def ask(model, prompt, job):
    """Send a prompt, return the reply as a dict. The same prompt is never paid for twice."""
    key = hashlib.sha256(f"{model}|temperature=0|{prompt}".encode()).hexdigest()[:24]
    path = CACHE / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    reply = call_with_retries(model, prompt, job)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(reply, ensure_ascii=False), encoding="utf-8")
    return reply


def call_with_retries(model, prompt, job):
    """Retry the same model only. Switching models would change the player mid-experiment."""
    key_name = "GEMINI_API_KEY" if model.startswith("gemini") else "GROQ_API_KEY"
    if not os.environ.get(key_name):
        raise SystemExit(f"{key_name} is missing. Add it to .env")
    counts = usage.setdefault(f"{job} ({model})", {"calls": 0, "failed": 0, "tokens": 0})
    problem = ""
    for wait in RETRY_WAITS + [None]:
        time.sleep(max(0, next_call.get(model, 0) - time.time()))
        counts["calls"] += 1
        try:
            response = send(model, prompt)
            next_call[model] = time.time() + GAP_SECONDS
            if response.status_code == 200:
                text, tokens, written = read(model, response.json())
                counts["tokens"] += tokens
                if not model.startswith("gemini"):
                    pay_back = 60 * tokens / GROQ_TOKENS_PER_MINUTE
                    if model.startswith("qwen"):
                        pay_back = max(pay_back, 60 * written / QWEN_OUTPUT_PER_MINUTE)
                    next_call[model] = time.time() + max(GAP_SECONDS, pay_back)
                reply = json.loads(text)
                if isinstance(reply, dict):
                    return reply
                problem = "reply was not a JSON object"
            else:
                problem = f"status {response.status_code} {error_code(response)}"
                if response.status_code in (401, 403, 404):
                    raise SystemExit(f"{model}: {problem}. Check the key and model name.")
                if wait is not None:
                    wait = max(wait, float(response.headers.get("retry-after", 0)))
        except (requests.RequestException, ValueError, KeyError, IndexError) as error:
            next_call[model] = time.time() + GAP_SECONDS
            problem = type(error).__name__
        counts["failed"] += 1
        if wait is None or wait > LONGEST_WAIT:
            break
        print(f"  {model}: {problem}, retrying in {wait:.0f}s")
        time.sleep(wait)
    raise SystemExit(f"{model} failed: {problem}. Run the same command later; finished calls are cached.")


def error_code(response):
    """The provider's short error name, such as json_validate_failed."""
    try:
        error = response.json()["error"]
        return error.get("code") or error.get("status") or ""
    except (ValueError, KeyError, TypeError, AttributeError):
        return ""


def send(model, prompt):
    if model.startswith("gemini"):
        return requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}},
            timeout=60)
    return requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]},
        json={"model": model, "temperature": 0, "reasoning_effort": "none" if model.startswith("qwen") else "low",
              "max_completion_tokens": 950 if model.startswith("qwen") else 3000, "response_format": {"type": "json_object"},
              "messages": [{"role": "user", "content": prompt}]},
        timeout=60)


def read(model, data):
    """Return the reply text, all tokens used, and tokens written, from each provider's format."""
    if model.startswith("gemini"):
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts)
        return text, data["usageMetadata"]["totalTokenCount"], data["usageMetadata"]["candidatesTokenCount"]
    usage_now = data["usage"]
    return data["choices"][0]["message"]["content"], usage_now["total_tokens"], usage_now["completion_tokens"]
