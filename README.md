# AI Ops Brain

[![ci](https://github.com/tcoats93/ai-ops-brain/actions/workflows/ci.yml/badge.svg)](https://github.com/tcoats93/ai-ops-brain/actions/workflows/ci.yml)

A self-hosted IT operations assistant. Ask it about an outage in plain English and it answers from your
own tickets, runbooks and knowledge articles, citing where the answer came from. Personal data is masked
before any model sees it, and the default model runs locally, so it costs nothing to run.

I built this at home, on my own PC, to learn how to put an AI assistant in front of IT data safely.
All data in this repo belongs to **Northwind Supply**, a company I made up. No real company, person or
network appears here.

**Case study deck:** [docs/ai-ops-brain-case-study.pdf](docs/ai-ops-brain-case-study.pdf) (7 slides, [.pptx](docs/ai-ops-brain-case-study.pptx))

## How it works

```mermaid
flowchart LR
    U[Tech in browser] --> W[Open WebUI<br/>chat + document search]
    W -->|prompt + retrieved docs| L[LiteLLM proxy<br/>routing, budget, audit log]
    L -->|every message| P[Presidio + regex backstop<br/>mask PII]
    P --> L
    L -->|masked text| O[Ollama on host<br/>llama3.1 8B / qwen 27B]
    L -.->|optional, masked| C[Claude API]
    W -->|embeddings| E[Ollama<br/>nomic-embed-text]
    N[n8n] -->|alerts| L
```

| Service | Version | Job |
|---|---|---|
| Open WebUI | v0.8.12 | Chat UI, knowledge base, retrieval (hybrid BM25 + vector) |
| LiteLLM | v1.82.3-stable.patch.2 | One API for every model, $10 budget cap, audit log, PII hook |
| Presidio analyzer / anonymizer | 2.2.362 | NLP detection and masking of names, emails, phones, SSNs, cards, IPs |
| Ollama (host) | | Local models: chat and embeddings |
| n8n | 2.13.4 | Alert intake (see `alert-simulator.html`) |
| Qdrant | v1.17.1 | Vector store for later phases |

## Security decisions

- **Local by default.** `AIOPS_BASE_MODEL=local-llama`. No API key is needed and data stays on the PC.
- **PII masked before the model, and fail closed.** Every message, including the system prompt and the
  retrieved documents, goes through `engine/pii_filter.py`. If Presidio is down, the request is blocked.
- **Localhost only.** Every published port binds to `127.0.0.1`. A CI test fails the build if one doesn't.
- **Pinned images, no rolling tags.** LiteLLM is held at a release from before the 2026 supply-chain
  compromises (1.82.7 / 1.82.8 in March, 1.107.0 in October). Dependabot is told to ignore LiteLLM, so
  any upgrade is a manual, reviewed change. My other repo, [ai-dev-harness](https://github.com/tcoats93/ai-dev-harness),
  doesn't use LiteLLM at all. This one needs a proxy with a pre-call hook, so the version is pinned instead.
- **No secrets in git.** Keys live in `engine/.env` (ignored). gitleaks scans the full history on every push.

More detail: [engine/SECURITY_NOTES.md](engine/SECURITY_NOTES.md).

## What the demo run found

I ran the stack end to end on my PC with `testing/demo-check.py`. It found a real gap on the first run:

| Check | First run | After fix |
|---|---|---|
| Canary name masked | pass | pass |
| Canary email `@northwind.example` masked | **fail**: Presidio's validator rejects non-public TLDs | pass |
| Canary phone `555-0142` masked | **fail**: 7-digit number not recognized | pass |
| Filter behaviour when Presidio is down | **fails open**, sends unscanned text | blocks the request |

The fix is a small regex backstop (`engine/pii_regex.py`) merged into Presidio's findings, with unit
tests in `tests/test_pii_regex.py`.

Final results, `llama3.1:8b`, fresh volumes, three runs in a row (about 30 seconds each):

| Check | Result |
|---|---|
| Names the expired NW-WEB01 certificate and cites 2+ of the 5 related tickets | 3/3 |
| Returns a fact that only exists in one runbook (renew 21 days before expiry) | 3/3 |
| Canary name, email and phone absent from the model-side log | 3/3 |
| Placeholders (`<PERSON>`, `<EMAIL_ADDRESS>`) present in that log | 3/3 |
| Names the parent ticket TICK-2041 (informational) | 2/3 |
| Presidio analyzer stopped: request blocked (HTTP 500), canary never logged | verified |

Three things I changed along the way, so the numbers are honest:
- The first ticket set didn't say which child tickets belonged to the parent incident, and neither model
  connected them. Writing "child of parent incident TICK-2041" in each child ticket fixed that. Retrieval
  is only as good as the ticket notes.
- My first retrieval check also required the parent ID. I moved that to an informational line rather than
  keep re-running until it passed.
- `qwen3.8:27b` gave more careful answers but took minutes per question and hit LiteLLM's 60-second
  timeout until I raised it. The 8B model is the default for speed.

## Run it

Needs Windows with Docker Desktop and [Ollama](https://ollama.com). About 15 minutes the first time.

```powershell
ollama pull llama3.1:8b
ollama pull nomic-embed-text
cd engine
copy .env.example .env        # then set the two random keys
docker compose -p ai-ops-brain up -d --wait
docker exec ai-ops-open-webui python /app/setup-demo.py
docker exec ai-ops-open-webui python /app/testing/demo-check.py
```

Open http://localhost:3000. Full steps and sample questions: [engine/QUICK_START.md](engine/QUICK_START.md).
`Start AI Ops Brain.bat` wraps the same steps for someone who doesn't use a terminal.

## Verified vs not verified

| Claim | Status | Evidence |
|---|---|---|
| Config rules: localhost ports, pinned tags, LiteLLM version, PII hook, local default | Verified on every push | `tests/test_config_security.py`, CI |
| Demo data uses only documentation IP ranges and `.example` domains | Verified on every push | same |
| Regex backstop masks the canary values | Verified on every push | `tests/test_pii_regex.py` |
| Full stack starts healthy from empty volumes | Verified manually, 2026-12-21 | 6/6 containers healthy |
| Retrieval and PII masking end to end | Verified manually, 2026-12-21 | `testing/demo-check.py`, table above |
| n8n alert workflow | Not verified in this repo | workflow export not included |
| Fail-closed path with Presidio stopped | Verified manually, 2026-12-21 | request blocked, canary absent from log |

## Repo layout

```
engine/              compose stack, LiteLLM config, PII filter, demo setup, Northwind data
engine/test-data/    20 tickets, 12 runbooks, 8 knowledge articles (all fictional)
testing/             demo-check.py (end to end), stress-test.py (load and edge cases)
tests/               CI tests: config security, PII regex, smoke
docs/                case-study deck
*.bat                one-click start / stop / uninstall for Windows
```

## How I built it

I designed the system and the security choices, ran every test on my own hardware, and debugged the
failures (including a Docker Desktop startup fault and an embedding model that couldn't download through
TLS inspection, fixed by moving embeddings to local Ollama). I used Claude as a coding assistant; it
wrote much of the code under my direction and review.

## Limitations

- Single admin user, no SSO. Localhost only, so it's a demo and lab tool, not a production deployment.
- An 8B local model sometimes cites search results as `[1]` instead of ticket numbers. The 27B model is
  better but slower.
- Presidio misses some entity formats; the regex backstop covers emails, phones and SSNs only.
