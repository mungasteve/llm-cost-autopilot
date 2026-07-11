# LLM Cost Autopilot

> Intelligent proxy that reduces LLM costs by 30-60% through smart routing, budget enforcement, and caching.

[![CI](https://github.com/steve-maranga/llm-cost-autopilot/actions/workflows/ci.yml/badge.svg)](https://github.com/steve-maranga/llm-cost-autopilot/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com)

---

## Problem

Organizations using LLMs face unpredictable costs. Teams send every request to GPT-4 when 70% of queries could be handled by cheaper models. There's no visibility into spend, no budget controls, and no automated optimization.

## Solution

A drop-in proxy that sits between your app and LLM providers:

```python
# Before (direct OpenAI)
client = OpenAI(api_key="sk-...")

# After (through Cost Autopilot - just change base_url)
client = OpenAI(api_key="your-project-key", base_url="http://localhost:8000")
```

The proxy automatically:
- **Routes** simple queries to cheap models, complex ones to expensive models
- **Tracks** cost per request, per project, per model
- **Enforces** monthly budgets with alerts
- **Caches** repeated queries to avoid redundant API calls

---

## Architecture

```
┌──────────────┐     ┌─────────────────────────────────┐     ┌──────────┐
│  Your App    │────▶│       Cost Autopilot Proxy       │────▶│  OpenAI  │
│  (OpenAI SDK)│     │  ┌────────┐ ┌────────┐ ┌─────┐ │     │ Anthropic│
└──────────────┘     │  │Classify│→│ Route  │→│Track│ │     │  Ollama  │
                     │  └────────┘ └────────┘ └─────┘ │     └──────────┘
                     └─────────────────────────────────┘
```

## Features

- **Zero-config routing** — Automatically classifies query complexity and routes to optimal model
- **OpenAI-compatible** — Drop-in replacement, just change `base_url`
- **Real-time cost tracking** — Per-request, per-project, per-model analytics
- **Budget enforcement** — Hard/soft limits with alerts at 50%, 80%, 100%
- **Streaming support** — Full SSE streaming pass-through
- **Cost dashboard** — Visualize spend, savings, and trends

---

## Quick Start

```bash
git clone https://github.com/steve-maranga/llm-cost-autopilot.git
cd llm-cost-autopilot

cp .env.example .env
# Add your OPENAI_API_KEY

docker compose -f docker/docker-compose.dev.yml up -d

# Use it (just change base_url in your OpenAI client)
curl http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer your-project-key" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "Hello"}]}'
```

---

## Cost Savings Example

| Query Type | Without Autopilot | With Autopilot | Savings |
|-----------|-------------------|----------------|---------|
| "What is 2+2?" | GPT-4 ($0.03) | GPT-4o-mini ($0.0002) | 99% |
| "Write a REST API" | GPT-4 ($0.09) | GPT-4 ($0.09) | 0% (complex, stays on GPT-4) |
| "Translate hello" | GPT-4 ($0.01) | GPT-4o-mini ($0.0001) | 99% |

**Typical savings: 30-60% on mixed workloads.**

---

## Documentation

| Document | Description |
|----------|-------------|
| [Overview](docs/00_Project_Overview.md) | Problem & solution |
| [PRD](docs/01_PRD.md) | Product requirements |
| [TRD](docs/02_TRD.md) | Technical architecture |
| [MVP](docs/04_MVP.md) | Scope & roadmap |

---

**Built by [Steve Maranga](https://github.com/steve-maranga)** — AI Engineering Portfolio Project
