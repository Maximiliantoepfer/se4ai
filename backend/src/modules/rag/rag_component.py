from openai import OpenAIError
from qdrant_client.http.exceptions import ApiException

from ...core.exceptions import SearchUnavailable
from ...infrastructure.llm.llm_component import LLMComponent
from ...infrastructure.vectorstore.vector_store import VectorStore
from .chunking import Chunk, chunk_blocks


class RAGComponent:
    def __init__(self, llm_component: LLMComponent, vector_store: VectorStore):
        self.llm_component = llm_component
        self.vector_store = vector_store

    @property
    def can_index(self) -> bool:
        return self.llm_component.can_embed and bool(self.vector_store.provider)

    def embed_blocks(self, blocks: list[dict]) -> list[tuple[Chunk, list[float]]]:
        chunks = chunk_blocks(blocks)
        embeddings = self.llm_component.embed([chunk.text for chunk in chunks])
        return list(zip(chunks, embeddings, strict=True))

    def index_version(
        self, seminar_id: str, document_id: str, version_id: str, blocks: list[dict]
    ) -> bool:
        embeddings = self.embed_blocks(blocks)
        self.vector_store.replace_version(seminar_id, document_id, version_id, embeddings)
        return bool(embeddings)

    def retrieve(
        self, seminar_id: str, document_id: str, version_id: str, query: str, limit: int
    ) -> list[dict]:
        if not self.can_index:
            raise SearchUnavailable
        try:
            vector = self.llm_component.embed([query])[0]
            return self.vector_store.search(seminar_id, document_id, version_id, vector, limit)
        except (OpenAIError, ApiException, ValueError) as exc:
            raise SearchUnavailable from exc

    def delete_document(self, document_id: str) -> None:
        self.vector_store.delete_document(document_id)

    def delete_version(self, version_id: str) -> None:
        try:
            self.vector_store.delete_version(version_id)
        except ApiException as exc:
            raise SearchUnavailable from exc
