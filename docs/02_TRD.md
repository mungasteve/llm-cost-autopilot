# Technical Requirements Document (TRD)
## Intelligent LLM Cost Autopilot

**Version:** 1.0  
**Author:** Steve Maranga  
**Date:** 2025

---

## 1. System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     CLIENT APPLICATIONS                           │
│  (Any app using OpenAI SDK - just change base_url)               │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    COST AUTOPILOT PROXY                           │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────────┐    │
│  │ Router   │ │ Budget   │ │ Cache    │ │ Cost Tracker   │    │
│  │ Engine   │ │ Enforcer │ │ Layer    │ │                │    │
│  └──────────┘ └──────────┘ └──────────┘ └────────────────┘    │
└──────────────────────────────┬──────────────────────────────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
     ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
     │   OpenAI     │ │  Anthropic   │ │   Ollama     │
     └──────────────┘ └──────────────┘ └──────────────┘
```

---

## 2. Folder Structure

```
llm-cost-autopilot/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── proxy/
│   │   │   ├── gateway.py          # Main proxy handler
│   │   │   ├── streaming.py        # SSE streaming support
│   │   │   └── providers/
│   │   │       ├── base.py         # Provider interface
│   │   │       ├── openai.py       # OpenAI adapter
│   │   │       ├── anthropic.py    # Anthropic adapter
│   │   │       └── ollama.py       # Ollama adapter
│   │   ├── routing/
│   │   │   ├── classifier.py       # Query complexity classifier
│   │   │   ├── router.py           # Model selection logic
│   │   │   └── rules.py            # Routing rule engine
│   │   ├── budget/
│   │   │   ├── tracker.py          # Cost accumulation
│   │   │   ├── enforcer.py         # Budget limit enforcement
│   │   │   └── alerts.py           # Alert dispatching
│   │   ├── cache/
│   │   │   ├── exact.py            # Exact match cache
│   │   │   └── semantic.py         # Semantic similarity cache
│   │   ├── analytics/
│   │   │   ├── aggregator.py       # Cost aggregation
│   │   │   └── forecaster.py       # Spend forecasting
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── proxy.py        # Proxy endpoints
│   │   │   │   ├── projects.py     # Project management
│   │   │   │   ├── budgets.py      # Budget configuration
│   │   │   │   ├── analytics.py    # Analytics endpoints
│   │   │   │   └── auth.py         # Authentication
│   │   │   └── router.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── core/
│   │   └── db/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (dashboard)/
│   │   │   │   ├── page.tsx         # Cost overview
│   │   │   │   ├── projects/
│   │   │   │   ├── budgets/
│   │   │   │   ├── analytics/
│   │   │   │   └── settings/
│   │   ├── components/
│   │   └── lib/
│   └── package.json
├── docker/
├── docs/
├── .github/workflows/
└── README.md
```

---

## 3. Core Components

### Proxy Gateway
- OpenAI-compatible `/v1/chat/completions` endpoint
- Transparent pass-through with cost instrumentation
- Streaming support (Server-Sent Events)
- Request/response logging

### Complexity Classifier
```python
# Classifies queries into complexity tiers
class ComplexityLevel(Enum):
    SIMPLE = "simple"      # Factual, short answers → GPT-3.5 / Haiku
    MEDIUM = "medium"      # Moderate reasoning → GPT-4-mini
    COMPLEX = "complex"    # Deep reasoning, code gen → GPT-4 / Opus

def classify_complexity(messages: list[dict]) -> ComplexityLevel:
    # Heuristics: message length, system prompt complexity, 
    # presence of code, multi-step instructions
    ...
```

### Cost Calculator
```python
# Model pricing (per 1M tokens)
PRICING = {
    "gpt-4": {"input": 30.0, "output": 60.0},
    "gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
    "claude-3-opus": {"input": 15.0, "output": 75.0},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},
}

def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    prices = PRICING[model]
    return (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000
```

### Budget Enforcer
- Pre-request: Check if budget allows the request
- Post-request: Deduct cost from budget
- Threshold alerts: Notify at 50%, 80%, 100%
- Hard limit: Reject requests or auto-downgrade model

---

## 4. API Design

### Proxy Endpoint (OpenAI-compatible)
```
POST /v1/chat/completions
Headers:
  Authorization: Bearer <project-api-key>
  X-Project-Id: my-project (optional, derived from key)
Body: Standard OpenAI chat completion request
```

### Management API
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/projects | Create project |
| GET | /api/v1/projects/{id}/usage | Get usage stats |
| POST | /api/v1/budgets | Set budget |
| GET | /api/v1/analytics/costs | Cost breakdown |
| GET | /api/v1/analytics/savings | Savings report |
| GET | /api/v1/analytics/trends | Usage trends |

---

## 5. Database Schema

### Core Tables
- `projects` — Project/team configuration
- `api_keys` — Per-project API keys
- `requests` — Request log (model, tokens, cost, latency)
- `budgets` — Budget configuration per project
- `budget_usage` — Daily budget consumption
- `routing_rules` — Custom routing configuration
- `alerts` — Alert configuration and history
- `cache_entries` — Cached responses

---

## 6. Key Metrics

| Metric | Description |
|--------|-------------|
| `proxy_requests_total` | Total proxied requests |
| `proxy_latency_overhead_ms` | Added latency by proxy |
| `cost_per_request_usd` | Cost of each request |
| `budget_utilization_pct` | Budget usage percentage |
| `cache_hit_rate` | Cache effectiveness |
| `routing_savings_usd` | Money saved by routing |
| `model_distribution` | Requests per model |
