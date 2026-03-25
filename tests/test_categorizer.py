import json
from unittest.mock import MagicMock

from outlook_agent.models.email import EmailMessage
from outlook_agent.services.categorizer import Categorizer


def test_categorize_returns_email_category(sample_email: EmailMessage):
    mock_llm = MagicMock()
    mock_llm.complete_json.return_value = {
        "category": "action-required",
        "confidence": 0.92,
        "reasoning": "Email requests feedback by a specific deadline",
    }

    categorizer = Categorizer(mock_llm)
    result = categorizer.categorize(sample_email)

    assert result.category == "action-required"
    assert result.confidence == 0.92
    assert "deadline" in result.reasoning
    mock_llm.complete_json.assert_called_once()


def test_categorize_sends_email_content_to_llm(sample_email: EmailMessage):
    mock_llm = MagicMock()
    mock_llm.complete_json.return_value = {
        "category": "informational",
        "confidence": 0.85,
        "reasoning": "General update",
    }

    categorizer = Categorizer(mock_llm)
    categorizer.categorize(sample_email)

    call_args = mock_llm.complete_json.call_args
    user_prompt = call_args[0][1]
    assert "Q4 Budget Review" in user_prompt
    assert "john.smith@example.com" in user_prompt
