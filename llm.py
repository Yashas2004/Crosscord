"""One function, ask(), for every LLM call: cached on disk, throttled, retried."""
import hashlib
import json
import os
import time
from pathlib import Path

import requests

PLAYER_MODEL = "gemini-3.5-flash-lite"
PROPOSE_MODEL = "gemini-3.5-flash-lite"
CLUE_MODEL = "openai/gpt-oss-120b"

GAP_SECONDS = {"gemini-3.5-flash-lite": 5, "openai/gpt-oss-120b": 20}
RETRY_WAITS = [5, 10, 20, 40]
CACHE = Path("cache/llm")

last_call = {}   # model -> time of its last call
usage = {}       # model -> {"calls", "failed", "tokens"} for this run


def ask(model, prompt):
    """Send a prompt, return the reply as a dict. The same prompt is never paid for twice."""
    key = hashlib.sha256(f"{model}|temperature=0|{prompt}".encode()).hexdigest()[:24]
    path = CACHE / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    reply = call_with_retries(model, prompt)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(reply, ensure_ascii=False), encoding="utf-8")
    return reply


def call_with_retries(model, prompt):
    """Retry the same model only. Switching models would change the player mid-experiment."""
    counts = usage.setdefault(model, {"calls": 0, "failed": 0, "tokens": 0})
    problem = ""
    for wait in RETRY_WAITS + [None]:
        pause = last_call.get(model, 0) + GAP_SECONDS[model] - time.time()
        time.sleep(max(0, pause))
        counts["calls"] += 1
        try:
            response = send(model, prompt)
            last_call[model] = time.time()
            if response.status_code == 200:
                text, tokens = read(model, response.json())
                counts["tokens"] += tokens
                reply = json.loads(text)
                if isinstance(reply, dict):
                    return reply
                problem = "reply was not a JSON object"
            else:
                problem = f"status {response.status_code}"
                if response.status_code in (401, 403, 404):
                    raise SystemExit(f"{model}: {problem}. Check the key and model name.")
                if wait is not None:
                    wait = max(wait, float(response.headers.get("retry-after", 0)))
        except (requests.RequestException, ValueError, KeyError, IndexError) as error:
            last_call[model] = time.time()
            problem = type(error).__name__
        counts["failed"] += 1
        if wait is None or wait > 120:
            break
        print(f"  {model}: {problem}, retrying in {wait:.0f}s")
        time.sleep(wait)
    raise SystemExit(f"{model} failed: {problem}. Run the same command later; finished calls are cached.")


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
        json={"model": model, "temperature": 0, "reasoning_effort": "low",
              "max_completion_tokens": 3000, "response_format": {"type": "json_object"},
              "messages": [{"role": "user", "content": prompt}]},
        timeout=60)


def read(model, data):
    """Pull the reply text and token count out of each provider's format."""
    if model.startswith("gemini"):
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(part.get("text", "") for part in parts), data["usageMetadata"]["totalTokenCount"]
    return data["choices"][0]["message"]["content"], data["usage"]["total_tokens"]
