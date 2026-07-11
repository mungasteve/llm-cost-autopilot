"""Query complexity classifier - determines which model tier to use."""

from enum import Enum


class ComplexityLevel(Enum):
    SIMPLE = "simple"      # Factual, short answers → cheap models
    MEDIUM = "medium"      # Moderate reasoning → mid-tier models
    COMPLEX = "complex"    # Deep reasoning, code, analysis → expensive models


# Indicators of complex queries
COMPLEX_INDICATORS = [
    "analyze", "explain in detail", "write code", "implement",
    "compare and contrast", "step by step", "architecture",
    "design", "optimize", "debug", "refactor", "algorithm",
    "mathematical proof", "research paper", "essay",
]

# Indicators of simple queries
SIMPLE_INDICATORS = [
    "what is", "who is", "when did", "where is",
    "define", "translate", "yes or no", "true or false",
    "list", "name", "how many", "capital of",
]


def classify_complexity(messages: list[dict]) -> ComplexityLevel:
    """Classify the complexity of a conversation based on heuristics.
    
    Factors:
    - Total token estimate (message length)
    - System prompt complexity
    - Presence of code-related keywords
    - Number of messages (multi-turn = more complex)
    - Explicit complexity indicators
    """
    if not messages:
        return ComplexityLevel.SIMPLE

    # Combine all message content
    full_text = " ".join(
        msg.get("content", "") for msg in messages if isinstance(msg.get("content"), str)
    ).lower()

    total_chars = len(full_text)
    num_messages = len(messages)

    # Check for complex indicators
    complex_score = sum(1 for indicator in COMPLEX_INDICATORS if indicator in full_text)
    simple_score = sum(1 for indicator in SIMPLE_INDICATORS if indicator in full_text)

    # System prompt analysis
    system_msgs = [m for m in messages if m.get("role") == "system"]
    has_complex_system = any(len(m.get("content", "")) > 500 for m in system_msgs)

    # Scoring
    if complex_score >= 2 or total_chars > 2000 or has_complex_system or num_messages > 6:
        return ComplexityLevel.COMPLEX
    elif complex_score >= 1 or total_chars > 500 or num_messages > 3:
        return ComplexityLevel.MEDIUM
    elif simple_score >= 1 or total_chars < 200:
        return ComplexityLevel.SIMPLE
    else:
        return ComplexityLevel.MEDIUM
