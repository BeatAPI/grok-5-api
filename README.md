[![Grok 5 API preview · Python client](https://raw.githubusercontent.com/BeatAPI/grok-5-api/main/assets/cover.webp)](https://beatapi.io/grok-5-api)

# Grok 5 API Preview · Python SDK & CLI

[![PyPI version](https://img.shields.io/pypi/v/beatapi-grok-5)](https://pypi.org/project/beatapi-grok-5/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/BeatAPI/grok-5-api/blob/main/LICENSE)

[Grok 5 API](https://beatapi.io/grok-5-api) · [Grok 5 Prompt Gallery](https://beatapi.io/grok-5-prompts) · [Grok 4.7 API](https://beatapi.io/grok-4-7) · [What is Grok 5](https://beatapi.io/blog/what-is-grok-5)

Estimate BeatAPI token costs for Grok 4.7, 4.6, and 4.5 offline, inspect published Grok 5 Beta benchmark rows, or send one explicitly approved paid chat request in Python. Grok 5 is in SpaceXSI Closed Beta with no BeatAPI endpoint or quote yet. Package checks are offline and mocked—no live calls were run.

## Quick start (offline)

Requires Python 3.10+. Install from PyPI and run an offline cost estimate:

```sh
pip install beatapi-grok-5
beatapi-grok estimate grok-4.7 1000 200 --cached 400
```

Expected output:

```json
{"minimum_usd": 0.00091, "maximum_usd": 0.00091, "budget_usd": 0.00091, "tier": "standard", "estimate_only": true}
```

Without cache hits (`beatapi-grok estimate grok-4.7 1000 200`), `budget_usd` is **`0.00112`**. Run `grok-compare` to print the offline published benchmark table as JSON.

| Goal | Command or API |
| --- | --- |
| Estimate offline (CLI) | `beatapi-grok estimate MODEL PROMPT COMPLETION [--cached N]` |
| Compare published scores (CLI) | `grok-compare` |
| Paid chat opt-in (CLI) | `beatapi-grok chat MODEL PROMPT [--max-tokens N] --confirm-paid` |
| Python SDK | `from beatapi_grok_5 import estimate, chat` · `from beatapi_grok_5.compare import compare` |

## Send one paid request (opt-in)

Inject `BEATAPI_API_KEY` into your environment from a secret manager (never hardcode keys or store sensitive prompts in shell history). **Choose either Option A (CLI) or Option B (Python)—each sends a separate billed request to BeatAPI.** Running both sends two paid requests.

**Option A — CLI (one paid request):**

```sh
beatapi-grok chat grok-4.7 "Summarize: delivery moved to Friday." --confirm-paid
```

**Option B — Python SDK (one paid request):**

```python
from beatapi_grok_5 import chat

answer = chat("grok-4.6", "Give one example of idempotency.", max_tokens=2000, confirm_paid=True)
print(answer["text"], answer["estimate"])
```

Pass `--max-tokens` in the CLI or `max_tokens` in Python (`1–8,192`, default `2,000`).

## Configurable models & pricing boundaries

| Model ID | Status on BeatAPI | Cached Input USD / 1M¹ |
| --- | --- | ---: |
| `grok-4.7` | Live (current) | 0.175 |
| `grok-4.6` | Live (legacy) | 0.175 |
| `grok-4.5` | Live (legacy) | 0.105 |

¹ BeatAPI pricing snapshot, `2027-01-01` UTC. Below `200,000` prompt tokens, all three models use `$0.70 / 1M` uncached input tokens and `$2.10 / 1M` output tokens. At **`200,000` prompt tokens or more**, all three rates double across the entire request (Chat documentation and product FAQ include the `200,000` boundary even though one product table writes "over"). Reserve **`$0.28`** for exactly `200,000` uncached input tokens with zero output. Use `budget_usd` for planning (`minimum_usd` and `maximum_usd` match because a single documented tier applies); actual bills depend on metered usage and your account.

Cached tokens are a subset of the prompt total, and reasoning tokens are included in completion tokens. Missing usage totals yield a `null` estimate; if optional `prompt_tokens_details.cached_tokens` is omitted, the estimate assumes zero cache hits. If the response omits `model`, the client reports the requested ID—that field alone does not prove backend routing.

## Response contract & error checks

Each approved call sends one non-streaming `POST /v1/chat/completions` to `direct.beatapi.io` with Bearer authentication. A valid completion requires non-empty text and `finish_reason: "stop"`. The client's local output cap defaults to `2,000` tokens (`1–8,192`).

| Signal | Check first |
| --- | --- |
| `401` or `402` | `BEATAPI_API_KEY` validity or available BeatAPI balance |
| `429` or timeout | Rate limits and prior metered usage before any manual retry |
| Incomplete answer | Reasoning may have consumed `max_tokens`; inspect charges before raising the limit |

## Compare published scores (offline)

Run `grok-compare` offline. The [SpaceXSI launch chart](https://x.com/SpaceXSI/status/2138737888007487986) (`2026-12-31` UTC) compares **Grok 4.7 xhigh** against **Grok 5 Beta max** at different effort settings. This is a transcription of selected rows; no models were run here.

| Benchmark | Grok 4.7 xhigh | Grok 5 Beta max* | Delta |
| --- | ---: | ---: | ---: |
| CodeBench 4.1 | 48.6% | 67.5% | +18.9 pp |
| Terminal-Bench 4.1 | 25.3% | 67.7% | +42.4 pp |
| AA-Briefcase v1.1 | 1628 | 1822 | +194 Elo |
| SWE-Marathon v1.2 | — | 85.0% | — |

\* Grok 5 Beta max (`pp` = percentage points). Missing source cells and their deltas stay `null`. Published scores do not establish API availability, cost, or performance on your workload.

## Grok 5 Closed Beta migration checklist

The [SpaceXSI restricted beta announcement](https://x.com/elonmusk/status/2138440381725319215) dates to `2026-12-31` UTC. On `2027-01-01`, BeatAPI listed no Grok 5 text endpoint or price, and this package intentionally rejects `grok-5` / `grok-5-beta`. The inert file `migration.disabled.json` is documentation only—no runtime code reads it, and there is no automatic GA or one-line switch.

Before enabling any future Grok 5 route:

1. Verify a published BeatAPI model ID, endpoint, response fields, pricing, and account access.
2. Update the model allowlist, pricing logic, and offline mock tests together.
3. Run one separately approved, budgeted verification call before routing production traffic.
4. Keep `grok-4.7` configured for immediate rollback.

## Offline tests (source checkout)

From a repository checkout, verify offline behavior without network access:

```sh
python -m unittest discover -s tests
```

## References

[Grok 5 API](https://beatapi.io/grok-5-api) · [Grok 5 Prompt Gallery](https://beatapi.io/grok-5-prompts) · [Grok 4.7 API](https://beatapi.io/grok-4-7) · [What is Grok 5](https://beatapi.io/blog/what-is-grok-5) · [Grok 5 API Guide (GitBook)](https://beatapi.gitbook.io/beatapi/model-guides/grok-5-api-guide) · [AI Agent Gateway Brief EP21 (Spotify)](https://open.spotify.com/episode/13FafycBlMx1m7KxbHbpto)
