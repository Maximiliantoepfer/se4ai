import json

from openai import OpenAI
from pydantic import BaseModel

from ...core.config import Settings


class LLMComponent:
    def __init__(self, settings: Settings):
        self.embedding_model = settings.embedding_model
        self.llm_model = settings.llm_model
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

    @property
    def can_generate(self) -> bool:
        return self.client is not None and bool(self.llm_model)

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

    def generate(self, system_prompt: str, prompt: str) -> str:
        if not self.can_generate:
            raise RuntimeError("LLM provider is not configured")

        response = self.client.chat.completions.create(
            model=self.llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
        )
        if not response.choices or response.choices[0].finish_reason != "stop":
            raise ValueError("Incomplete LLM response")
        message = response.choices[0].message
        if message.refusal or not message.content or not message.content.strip():
            raise ValueError("Empty or refused LLM response")
        return message.content

    def generate_structured[T: BaseModel](self, system_prompt: str, prompt: str, schema: type[T]) -> T:
        json_schema = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        instructions = f"{system_prompt}\n\nReturn only JSON matching this schema.\n{json_schema}"
        return schema.model_validate_json(self.generate(instructions, prompt))
