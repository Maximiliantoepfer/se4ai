from unittest.mock import MagicMock, patch

import pytest
from openai import AuthenticationError
from openai.types import Embedding
from openai.types.chat import ChatCompletionMessage
from pydantic import BaseModel, SecretStr, ValidationError

from src.core.config import Settings
from src.infrastructure.llm.llm_component import LLMComponent


@pytest.fixture
def llm():
    settings = Settings(
        _secrets_dir=(),
        database_url="sqlite://",
        qdrant_url="http://qdrant:6333",
        ai_base_url="https://example.org/v1/",
        ai_api_key=SecretStr("test-key"),
        llm_model="test-llm",
        embedding_model="test-model",
    )
    return LLMComponent(settings)


@patch("openai.resources.Embeddings.create")
def test_embed_returns_vectors_in_input_order(create, llm):
    create.return_value.data = [
        Embedding(index=1, embedding=[0.2], object="embedding"),
        Embedding(index=0, embedding=[0.1], object="embedding"),
    ]
    assert llm.embed(["a", "b"]) == [[0.1], [0.2]]
    create.assert_called_once_with(
        model="test-model", input=["a", "b"], encoding_format="float"
    )


@patch("openai.resources.Embeddings.create")
def test_embed_propagates_authentication_error(create, llm):
    create.side_effect = AuthenticationError(
        "Unauthorized", response=MagicMock(status_code=401), body=None
    )
    with pytest.raises(AuthenticationError):
        llm.embed(["a"])


@patch("openai.resources.chat.Completions.create")
def test_generate(create, llm):
    choice = create.return_value.choices[0]
    choice.finish_reason = "stop"
    choice.message = ChatCompletionMessage(role="assistant", content="Antwort")
    assert llm.generate("Anweisung", "Frage") == "Antwort"
    create.assert_called_once_with(
        model="test-llm",
        messages=[{"role": "system", "content": "Anweisung"}, {"role": "user", "content": "Frage"}],
    )


@patch.object(LLMComponent, "generate", side_effect=['{"points": 8}', "kein JSON"])
def test_generate_structured(generate, llm):
    class Result(BaseModel):
        points: int

    assert llm.generate_structured("Bewerte", "Text", Result) == Result(points=8)
    assert '"points"' in generate.call_args.args[0]
    with pytest.raises(ValidationError):
        llm.generate_structured("Bewerte", "Text", Result)
