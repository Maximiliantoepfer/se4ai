from unittest.mock import MagicMock, patch

import pytest
from openai import AuthenticationError
from openai.types import Embedding
from pydantic import SecretStr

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
