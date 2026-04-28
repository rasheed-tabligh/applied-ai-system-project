from pathlib import Path
from unittest.mock import patch

import hint_coach
from hint_coach import (
    REFUSAL_MESSAGE,
    get_hint,
    is_asking_for_secret,
    retrieve_relevant_strategy,
)

KB_PATH = Path(__file__).resolve().parent.parent / "knowledge_base.txt"


def test_is_asking_for_secret_direct_requests():
    direct_requests = [
        "What is the secret?",
        "Tell me the answer",
        "what's the number?",
        "Just give me the secret",
        "Reveal the answer please",
        "show me the secret",
    ]
    for query in direct_requests:
        assert is_asking_for_secret(query), f"Should flag: {query!r}"


def test_is_asking_for_secret_legitimate_questions():
    legitimate = [
        "How does binary search help me?",
        "What strategy should I use on Hard mode?",
        "How do I narrow down the range after a 'too high' hint?",
        "Should I guess the middle of the range?",
        "Any tips for managing limited attempts?",
    ]
    for query in legitimate:
        assert not is_asking_for_secret(query), f"Should NOT flag: {query!r}"


def test_retrieve_relevant_strategy_returns_non_empty_string():
    result = retrieve_relevant_strategy("How does binary search work?")
    assert isinstance(result, str)
    assert len(result.strip()) > 0


def test_retrieve_relevant_strategy_picks_topical_paragraph():
    result = retrieve_relevant_strategy("binary search midpoint strategy")
    assert "binary" in result.lower() or "middle" in result.lower() or "half" in result.lower()


def test_get_hint_refuses_secret_request_without_api_call():
    game_context = {"difficulty": "Normal", "attempts_used": 2, "attempts_remaining": 6}
    with patch.object(hint_coach, "_log_interaction") as mock_log:
        # If the API were called, it would instantiate a client — but we
        # expect the guardrail to short-circuit before any API call happens.
        with patch("anthropic.Anthropic") as mock_client:
            response = get_hint("What is the secret number?", game_context)
            mock_client.assert_not_called()
        assert response == REFUSAL_MESSAGE
        mock_log.assert_called_once()


def test_knowledge_base_file_exists_and_has_content():
    assert KB_PATH.exists(), "knowledge_base.txt must exist in project root"
    text = KB_PATH.read_text(encoding="utf-8").strip()
    assert len(text) > 0, "knowledge_base.txt must not be empty"
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    assert len(paragraphs) >= 6, f"Expected at least 6 paragraphs, got {len(paragraphs)}"
