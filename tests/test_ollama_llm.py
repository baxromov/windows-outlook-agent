import json
from unittest.mock import MagicMock, patch

from outlook_agent.adapters.ollama_llm import OllamaClient


def test_complete_sends_chat_request():
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "message": {"content": "Hello, world!"}
    }
    mock_response.raise_for_status = MagicMock()

    with patch("outlook_agent.adapters.ollama_llm.httpx.post", return_value=mock_response) as mock_post:
        client = OllamaClient(model="test-model", base_url="http://localhost:11434")
        result = client.complete("You are helpful.", "Say hello")

    assert result == "Hello, world!"
    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"]
    assert payload["model"] == "test-model"
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][1]["role"] == "user"
    assert payload["stream"] is False


def test_complete_json_enables_json_format():
    response_data = {"category": "urgent", "confidence": 0.95, "reasoning": "test"}
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "message": {"content": json.dumps(response_data)}
    }
    mock_response.raise_for_status = MagicMock()

    with patch("outlook_agent.adapters.ollama_llm.httpx.post", return_value=mock_response) as mock_post:
        client = OllamaClient(model="test-model", base_url="http://localhost:11434")
        result = client.complete_json("system", "user")

    assert result == response_data
    payload = mock_post.call_args[1]["json"]
    assert payload["format"] == "json"
