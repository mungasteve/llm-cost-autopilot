"""LLM Proxy Gateway - OpenAI-compatible endpoint with cost tracking and routing."""

import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Request, Depends, Header
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.routing.classifier import classify_complexity, ComplexityLevel
from app.routing.router import select_model
from app.budget.enforcer import BudgetEnforcer
from app.budget.tracker import CostTracker

settings = get_settings()
router = APIRouter()


PRICING = {
    "gpt-4": {"input": 30.0, "output": 60.0},
    "gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "gpt-4o": {"input": 5.0, "output": 15.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
}


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    prices = PRICING.get(model, PRICING["gpt-3.5-turbo"])
    return (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000


@router.post("/v1/chat/completions")
async def proxy_chat_completions(request: Request):
    """OpenAI-compatible chat completions proxy with cost tracking and intelligent routing."""
    start_time = time.time()
    body = await request.json()

    # Extract project from API key
    auth_header = request.headers.get("authorization", "")
    project_key = auth_header.replace("Bearer ", "")

    # Classify complexity and route to optimal model
    messages = body.get("messages", [])
    requested_model = body.get("model", "gpt-4")
    complexity = classify_complexity(messages)
    routed_model = select_model(complexity, requested_model)

    # Budget check
    enforcer = BudgetEnforcer()
    budget_ok = await enforcer.check_budget(project_key)
    if not budget_ok:
        return {"error": {"message": "Budget limit exceeded", "type": "budget_exceeded"}}

    # Override model in request
    body["model"] = routed_model
    stream = body.get("stream", False)

    # Forward to OpenAI
    client = AsyncOpenAI(api_key=settings.openai_api_key)

    if stream:
        return StreamingResponse(
            _stream_response(client, body, project_key, requested_model, routed_model, start_time),
            media_type="text/event-stream",
        )

    # Non-streaming
    response = await client.chat.completions.create(**body)

    # Track cost
    input_tokens = response.usage.prompt_tokens if response.usage else 0
    output_tokens = response.usage.completion_tokens if response.usage else 0
    cost = calculate_cost(routed_model, input_tokens, output_tokens)
    original_cost = calculate_cost(requested_model, input_tokens, output_tokens)
    savings = original_cost - cost

    latency_ms = int((time.time() - start_time) * 1000)

    # Log request
    tracker = CostTracker()
    await tracker.log_request(
        project_key=project_key,
        requested_model=requested_model,
        routed_model=routed_model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost=cost,
        savings=savings,
        latency_ms=latency_ms,
        complexity=complexity.value,
    )

    # Return response with cost headers
    response_dict = response.model_dump()
    response_dict["_cost"] = {
        "cost_usd": round(cost, 6),
        "savings_usd": round(savings, 6),
        "routed_model": routed_model,
        "original_model": requested_model,
        "complexity": complexity.value,
    }

    return response_dict


async def _stream_response(client, body, project_key, requested_model, routed_model, start_time):
    """Handle streaming responses with cost tracking."""
    import json

    total_tokens = 0
    async for chunk in await client.chat.completions.create(**body):
        total_tokens += 1
        yield f"data: {json.dumps(chunk.model_dump())}\n\n"

    yield "data: [DONE]\n\n"

    # Approximate cost for streaming (estimate tokens)
    latency_ms = int((time.time() - start_time) * 1000)
    tracker = CostTracker()
    await tracker.log_request(
        project_key=project_key,
        requested_model=requested_model,
        routed_model=routed_model,
        input_tokens=0,
        output_tokens=total_tokens,
        cost=0.0,
        savings=0.0,
        latency_ms=latency_ms,
        complexity="unknown",
    )
