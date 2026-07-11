"""Model router - selects the optimal model based on complexity and configuration."""

from app.routing.classifier import ComplexityLevel


# Default routing table: complexity → model
DEFAULT_ROUTING = {
    ComplexityLevel.SIMPLE: "gpt-4o-mini",
    ComplexityLevel.MEDIUM: "gpt-4o",
    ComplexityLevel.COMPLEX: "gpt-4",
}

# Models that should never be downgraded (user explicitly wants this model)
PINNED_MODELS = {"gpt-4", "gpt-4-turbo"}


def select_model(
    complexity: ComplexityLevel,
    requested_model: str,
    routing_config: dict | None = None,
    force_downgrade: bool = False,
) -> str:
    """Select the optimal model based on query complexity.
    
    Args:
        complexity: Classified complexity level
        requested_model: Model the user originally requested
        routing_config: Custom routing rules (optional)
        force_downgrade: If True, always route to cheapest (budget exceeded)
    
    Returns:
        Model name to use for this request
    """
    if force_downgrade:
        return "gpt-4o-mini"

    # If user pinned a specific expensive model, respect it
    if requested_model in PINNED_MODELS and not force_downgrade:
        return requested_model

    # Use custom routing config if provided
    if routing_config:
        return routing_config.get(complexity.value, requested_model)

    # Default intelligent routing
    return DEFAULT_ROUTING.get(complexity, requested_model)


def estimate_savings(requested_model: str, routed_model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate cost savings from routing to a cheaper model."""
    from app.proxy.gateway import PRICING, calculate_cost

    original_cost = calculate_cost(requested_model, input_tokens, output_tokens)
    actual_cost = calculate_cost(routed_model, input_tokens, output_tokens)
    return max(0, original_cost - actual_cost)
