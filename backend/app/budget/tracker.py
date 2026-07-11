"""Cost tracker - logs all requests and their costs."""

from datetime import datetime, timezone
from uuid import uuid4

import redis.asyncio as redis

from app.core.config import get_settings

settings = get_settings()


class CostTracker:
    def __init__(self):
        self.redis = redis.from_url(settings.redis_url)

    async def log_request(
        self,
        project_key: str,
        requested_model: str,
        routed_model: str,
        input_tokens: int,
        output_tokens: int,
        cost: float,
        savings: float,
        latency_ms: int,
        complexity: str,
    ):
        """Log a proxied request with cost information."""
        import json

        request_id = str(uuid4())
        now = datetime.now(timezone.utc)

        record = {
            "id": request_id,
            "project_key": project_key,
            "requested_model": requested_model,
            "routed_model": routed_model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": cost,
            "savings_usd": savings,
            "latency_ms": latency_ms,
            "complexity": complexity,
            "timestamp": now.isoformat(),
        }

        # Store in Redis sorted set (by timestamp) for recent queries
        await self.redis.zadd(
            f"requests:{project_key}",
            {json.dumps(record): now.timestamp()},
        )

        # Trim to last 10000 requests
        await self.redis.zremrangebyrank(f"requests:{project_key}", 0, -10001)

        # Update daily aggregates
        day_key = f"daily:{project_key}:{now.strftime('%Y-%m-%d')}"
        await self.redis.hincrby(day_key, "request_count", 1)
        await self.redis.hincrbyfloat(day_key, "total_cost", cost)
        await self.redis.hincrbyfloat(day_key, "total_savings", savings)
        await self.redis.hincrby(day_key, "total_input_tokens", input_tokens)
        await self.redis.hincrby(day_key, "total_output_tokens", output_tokens)
        await self.redis.expire(day_key, 90 * 24 * 3600)  # 90 day retention

        # Update model distribution
        await self.redis.hincrby(f"models:{project_key}:{now.strftime('%Y-%m')}", routed_model, 1)

        # Record cost for budget tracking
        from app.budget.enforcer import BudgetEnforcer
        enforcer = BudgetEnforcer()
        await enforcer.record_cost(project_key, cost)

    async def get_daily_stats(self, project_key: str, days: int = 30) -> list[dict]:
        """Get daily cost statistics for the last N days."""
        from datetime import timedelta

        stats = []
        now = datetime.now(timezone.utc)

        for i in range(days):
            day = now - timedelta(days=i)
            day_key = f"daily:{project_key}:{day.strftime('%Y-%m-%d')}"
            data = await self.redis.hgetall(day_key)

            if data:
                stats.append({
                    "date": day.strftime("%Y-%m-%d"),
                    "request_count": int(data.get(b"request_count", 0)),
                    "total_cost": float(data.get(b"total_cost", 0)),
                    "total_savings": float(data.get(b"total_savings", 0)),
                    "total_input_tokens": int(data.get(b"total_input_tokens", 0)),
                    "total_output_tokens": int(data.get(b"total_output_tokens", 0)),
                })
            else:
                stats.append({
                    "date": day.strftime("%Y-%m-%d"),
                    "request_count": 0,
                    "total_cost": 0.0,
                    "total_savings": 0.0,
                    "total_input_tokens": 0,
                    "total_output_tokens": 0,
                })

        return list(reversed(stats))

    async def get_model_distribution(self, project_key: str) -> dict:
        """Get model usage distribution for current month."""
        now = datetime.now(timezone.utc)
        key = f"models:{project_key}:{now.strftime('%Y-%m')}"
        data = await self.redis.hgetall(key)
        return {k.decode(): int(v) for k, v in data.items()} if data else {}
