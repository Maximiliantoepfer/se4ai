from openai import OpenAI

from ...core.config import Settings


class LLMComponent:
    def __init__(self, settings: Settings):
        self.embedding_model = settings.embedding_model
        self.client = None
        if settings.ai_base_url and settings.ai_api_key:
            self.client = OpenAI(
                base_url=settings.ai_base_url,
                api_key=settings.ai_api_key.get_secret_value(),
                timeout=30,
                max_retries=0,
            )

    @property
    def can_embed(self) -> bool:
        return self.client is not None and bool(self.embedding_model)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.can_embed:
            raise RuntimeError("Embedding provider is not configured")

        response = self.client.embeddings.create(
            model=self.embedding_model, input=texts, encoding_format="float"
        )
        data = sorted(response.data, key=lambda item: item.index)
        if [item.index for item in data] != list(range(len(texts))):
            raise ValueError("Embedding indices do not match the input texts")
        return [item.embedding for item in data]
