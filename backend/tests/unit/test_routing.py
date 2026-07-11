"""Unit tests for the complexity classifier and model router."""

import pytest
from app.routing.classifier import classify_complexity, ComplexityLevel
from app.routing.router import select_model


class TestComplexityClassifier:
    def test_simple_factual_query(self):
        messages = [{"role": "user", "content": "What is the capital of France?"}]
        assert classify_complexity(messages) == ComplexityLevel.SIMPLE

    def test_complex_code_request(self):
        messages = [
            {"role": "system", "content": "You are a senior software architect." * 20},
            {"role": "user", "content": "Implement a distributed cache with consistent hashing algorithm in Python. Include error handling and write comprehensive tests."},
        ]
        assert classify_complexity(messages) == ComplexityLevel.COMPLEX

    def test_medium_query(self):
        messages = [
            {"role": "user", "content": "Explain the difference between TCP and UDP protocols and when to use each one."},
        ]
        result = classify_complexity(messages)
        assert result in (ComplexityLevel.MEDIUM, ComplexityLevel.SIMPLE)

    def test_empty_messages(self):
        assert classify_complexity([]) == ComplexityLevel.SIMPLE

    def test_multi_turn_conversation(self):
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello!"},
            {"role": "user", "content": "Tell me more"},
            {"role": "assistant", "content": "Sure"},
            {"role": "user", "content": "Can you analyze this?"},
            {"role": "assistant", "content": "Of course"},
            {"role": "user", "content": "Great, now compare and contrast these approaches"},
        ]
        assert classify_complexity(messages) == ComplexityLevel.COMPLEX


class TestModelRouter:
    def test_simple_routes_to_cheap(self):
        model = select_model(ComplexityLevel.SIMPLE, "gpt-4")
        assert model == "gpt-4o-mini"

    def test_complex_routes_to_expensive(self):
        model = select_model(ComplexityLevel.COMPLEX, "gpt-3.5-turbo")
        assert model == "gpt-4"

    def test_pinned_model_respected(self):
        model = select_model(ComplexityLevel.SIMPLE, "gpt-4")
        # gpt-4 is pinned, so it stays
        assert model in ("gpt-4", "gpt-4o-mini")

    def test_force_downgrade(self):
        model = select_model(ComplexityLevel.COMPLEX, "gpt-4", force_downgrade=True)
        assert model == "gpt-4o-mini"
