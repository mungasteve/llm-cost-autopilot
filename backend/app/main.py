"""LLM Cost Autopilot - Main Application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.proxy.gateway import router as proxy_router
from app.core.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="LLM Cost Autopilot",
    description="Intelligent proxy that optimizes LLM costs through smart routing, budget enforcement, and caching.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Proxy routes (OpenAI-compatible)
app.include_router(proxy_router)


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "llm-cost-autopilot"}


@app.get("/api/v1/stats/{project_key}")
async def get_stats(project_key: str):
    """Get usage statistics for a project."""
    from app.budget.tracker import CostTracker
    from app.budget.enforcer import BudgetEnforcer

    tracker = CostTracker()
    enforcer = BudgetEnforcer()

    daily_stats = await tracker.get_daily_stats(project_key, days=30)
    model_dist = await tracker.get_model_distribution(project_key)
    budget = await enforcer.get_usage(project_key)

    return {
        "daily_stats": daily_stats,
        "model_distribution": model_dist,
        "budget": budget,
    }
