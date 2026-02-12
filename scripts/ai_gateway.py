"""AI Gateway client module for Chimera Council.

Enhanced version with temperature control and configurable parameters.
Uses only Python stdlib.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = "https://ai-gateway.happycapy.ai/api/v1"
CHAT_ENDPOINT = f"{BASE_URL}/chat/completions"
DEFAULT_TIMEOUT = 120


def _log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print(f"[{ts}] ai_gateway: {msg}", file=sys.stderr, flush=True)


def _build_headers(api_key: str) -> dict:
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "Origin": "https://trickle.so",
        "User-Agent": "Mozilla/5.0 (compatible; Chimera-Council/1.0)",
    }


def _make_request(model_id: str, messages: list, api_key: str,
                  stream: bool = False, max_tokens: int = 4096,
                  temperature: float = None) -> dict:
    """Send a chat completion request and return parsed JSON response."""
    body_dict = {
        "model": model_id,
        "messages": messages,
        "stream": stream,
        "max_tokens": max_tokens,
    }
    if temperature is not None:
        body_dict["temperature"] = temperature

    body = json.dumps(body_dict).encode("utf-8")
    req = urllib.request.Request(
        CHAT_ENDPOINT, data=body,
        headers=_build_headers(api_key), method="POST",
    )

    with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT) as resp:
        if not stream:
            return json.loads(resp.read().decode("utf-8"))

        content_parts = []
        for raw_line in resp:
            line = raw_line.decode("utf-8").strip()
            if not line.startswith("data: "):
                continue
            payload = line[len("data: "):]
            if payload == "[DONE]":
                break
            chunk = json.loads(payload)
            delta = chunk.get("choices", [{}])[0].get("delta", {})
            if "content" in delta:
                content_parts.append(delta["content"])

        return {
            "choices": [{"message": {"content": "".join(content_parts)}}],
            "usage": {"completion_tokens": 0},
        }


def query_model(prompt: str, model_id: str, api_key: str,
                system_prompt: str = None, stream: bool = False,
                temperature: float = None, max_tokens: int = 4096) -> dict:
    """Query a single model and return a standardised result dict.

    Returns:
        {
            "model": model_id, "content": str, "status": "success"|"error",
            "duration": float, "token_count": int,
        }
    """
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    t0 = time.monotonic()
    try:
        temp_str = f", T={temperature}" if temperature is not None else ""
        _log(f"querying {model_id} (stream={stream}{temp_str})")
        data = _make_request(model_id, messages, api_key, stream=stream,
                             max_tokens=max_tokens, temperature=temperature)
        duration = time.monotonic() - t0

        content = data["choices"][0]["message"]["content"]
        token_count = data.get("usage", {}).get("completion_tokens", 0)
        _log(f"{model_id} responded in {duration:.2f}s ({token_count} tokens)")
        return {
            "model": model_id, "content": content, "status": "success",
            "duration": round(duration, 3), "token_count": token_count,
        }
    except urllib.error.HTTPError as exc:
        duration = time.monotonic() - t0
        body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        msg = f"HTTP {exc.code}: {body[:300]}"
        _log(f"{model_id} HTTP error: {msg}")
        return {"model": model_id, "content": msg, "status": "error",
                "duration": round(duration, 3), "token_count": 0}
    except urllib.error.URLError as exc:
        duration = time.monotonic() - t0
        msg = f"URL error: {exc.reason}"
        _log(f"{model_id} URL error: {msg}")
        return {"model": model_id, "content": msg, "status": "error",
                "duration": round(duration, 3), "token_count": 0}
    except (json.JSONDecodeError, KeyError, IndexError) as exc:
        duration = time.monotonic() - t0
        msg = f"Parse error: {exc}"
        _log(f"{model_id} parse error: {msg}")
        return {"model": model_id, "content": msg, "status": "error",
                "duration": round(duration, 3), "token_count": 0}
    except Exception as exc:
        duration = time.monotonic() - t0
        msg = f"{type(exc).__name__}: {exc}"
        _log(f"{model_id} unexpected error: {msg}")
        return {"model": model_id, "content": msg, "status": "error",
                "duration": round(duration, 3), "token_count": 0}


def query_models_parallel(prompt: str, model_ids: list, api_key: str,
                          system_prompts: dict = None,
                          temperature: float = None) -> list:
    """Query multiple models in parallel, optionally with per-model system prompts.

    Args:
        system_prompts: Optional dict mapping model_id -> system_prompt string.
                        If a plain string is passed, it's used for all models.
    """
    results = []
    with ThreadPoolExecutor(max_workers=len(model_ids)) as pool:
        futures = {}
        for mid in model_ids:
            sp = None
            if isinstance(system_prompts, dict):
                sp = system_prompts.get(mid)
            elif isinstance(system_prompts, str):
                sp = system_prompts
            f = pool.submit(query_model, prompt, mid, api_key,
                            system_prompt=sp, temperature=temperature)
            futures[f] = mid
        for future in as_completed(futures):
            results.append(future.result())
    return results
