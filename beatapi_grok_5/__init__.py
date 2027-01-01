"""Single-turn text calls and local estimates for the three listed models."""
import argparse
import http.client
import json
import os

MODELS = ("grok-4.5", "grok-4.6", "grok-4.7")
HOST = "direct.beatapi.io"


def count(value, maximum=10**9):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("Expected a nonnegative integer within limits")
    return value


def check_model(model):
    if model not in MODELS:
        raise ValueError("Select grok-4.5, grok-4.6 or grok-4.7")


def estimate(model, prompt, completion, cached=0):
    """USD estimate. Cached tokens are a subset of the prompt."""
    check_model(model)
    count(prompt)
    count(completion)
    count(cached, prompt)
    # Integer nano-USD, derived from the 2027-01-01 BeatAPI price snapshot.
    base = 700 * (prompt - cached) + (105 if model == MODELS[0] else 175) * cached + 2100 * completion
    high = prompt >= 200000
    budget = base * (2 if high else 1) / 1e9
    return {"minimum_usd": budget, "maximum_usd": budget, "budget_usd": budget,
            "tier": "200k_plus" if high else "standard", "estimate_only": True}


def chat(model, prompt, *, max_tokens=2000, confirm_paid=False):
    check_model(model)
    if not isinstance(prompt, str) or not prompt.strip() or not count(max_tokens, 8192):
        raise ValueError("Provide text and max_tokens from 1 to 8192")
    if confirm_paid is not True:
        raise ValueError("Paid call requires confirm_paid=True")
    key = os.getenv("BEATAPI_API_KEY", "").strip()
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise ValueError("Set BEATAPI_API_KEY privately")
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
               "max_tokens": max_tokens, "stream": False}
    conn = http.client.HTTPSConnection(HOST, timeout=150)
    try:
        conn.request("POST", "/v1/chat/completions", json.dumps(payload),
                     {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"BeatAPI HTTP {response.status}")
        obj = json.loads(response.read())
    except (OSError, http.client.HTTPException, ValueError):
        raise RuntimeError("Transport or JSON error. Check usage before retrying.") from None
    finally:
        conn.close()
    try:
        if "error" in obj or obj.get("model", model) != model:
            raise RuntimeError("Unexpected response or returned model")
        first = obj["choices"][0]
        if first.get("finish_reason") != "stop":
            raise RuntimeError("Incomplete generation. Check usage and output limit.")
        text = first["message"]["content"]
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("Empty answer")
        usage = obj.get("usage") or {}
        cost = None
        p, c = usage.get("prompt_tokens"), usage.get("completion_tokens")
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
        if p is not None and c is not None:
            cost = estimate(model, p, c, 0 if cached is None else cached)
        return {"model": model, "text": text, "prompt": p, "completion": c,
                "cached": cached, "estimate": cost}
    except (KeyError, TypeError, IndexError, AttributeError, ValueError):
        raise RuntimeError("Malformed completion") from None


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    calc = sub.add_parser("estimate")
    calc.add_argument("model", choices=MODELS)
    for name in ("prompt", "completion"):
        calc.add_argument(name, type=int)
    calc.add_argument("--cached", type=int, default=0)
    call = sub.add_parser("chat")
    call.add_argument("model", choices=MODELS)
    call.add_argument("prompt")
    call.add_argument("--max-tokens", type=int, default=2000)
    call.add_argument("--confirm-paid", action="store_true")
    args = vars(parser.parse_args())
    func = estimate if args.pop("action") == "estimate" else chat
    try:
        print(json.dumps(func(**args), ensure_ascii=False))
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))
