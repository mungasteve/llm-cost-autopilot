"""Budget enforcement - checks and enforces spending limits."""

from datetime import datetime, timezone

import redis.asyncio as redis

from app.core.config import get_settings

settings = get_settings()


class BudgetEnforcer:
    def __init__(self):
        self.redis = redis.from_url(settings.redis_url)

    async def check_budget(self, project_key: str) -> bool:
        """Check if project is within budget. Returns True if request is allowed."""
        budget_key = f"budget:{project_key}:limit"
        usage_key = f"budget:{project_key}:usage:{datetime.now(timezone.utc).strftime('%Y-%m')}"

        limit = await self.redis.get(budget_key)
        if not limit:
            return True  # No budget set = unlimited

        current_usage = await self.redis.get(usage_key)
        current_usage = float(current_usage) if current_usage else 0.0
        limit = float(limit)

        return current_usage < limit

    async def set_budget(self, project_key: str, monthly_limit_usd: float):
        """Set monthly budget for a project."""
        budget_key = f"budget:{project_key}:limit"
        await self.redis.set(budget_key, str(monthly_limit_usd))

    async def get_usage(self, project_key: str) -> dict:
        """Get current month's usage for a project."""
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        usage_key = f"budget:{project_key}:usage:{month}"
        budget_key = f"budget:{project_key}:limit"

        usage = await self.redis.get(usage_key)
        limit = await self.redis.get(budget_key)

        usage_val = float(usage) if usage else 0.0
        limit_val = float(limit) if limit else None

        return {
            "month": month,
            "usage_usd": usage_val,
            "limit_usd": limit_val,
            "utilization_pct": (usage_val / limit_val * 100) if limit_val else 0,
            "remaining_usd": (limit_val - usage_val) if limit_val else None,
        }

    async def record_cost(self, project_key: str, cost_usd: float):
        """Add cost to current month's usage."""
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        usage_key = f"budget:{project_key}:usage:{month}"
        await self.redis.incrbyfloat(usage_key, cost_usd)

        # Set expiry (45 days to cover month boundary)
        await self.redis.expire(usage_key, 45 * 24 * 3600)

    async def check_alerts(self, project_key: str) -> list[str]:
        """Check if any alert thresholds have been crossed."""
        usage = await self.get_usage(project_key)
        alerts = []

        if usage["limit_usd"] is None:
            return alerts

        pct = usage["utilization_pct"]
        if pct >= 100:
            alerts.append("budget_exceeded")
        elif pct >= 80:
            alerts.append("budget_warning_80")
        elif pct >= 50:
            alerts.append("budget_warning_50")

        return alerts
