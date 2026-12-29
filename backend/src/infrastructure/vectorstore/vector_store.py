from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from ...core.config import Settings
from ...modules.rag.chunking import Chunk

COLLECTION_PREFIX = "randnotiz_chunks_"


class VectorStore:
    def __init__(self, settings: Settings):
        self.client = QdrantClient(settings.qdrant_url, check_compatibility=False)
        self.provider = settings.ai_provider
        self.model = settings.embedding_model

    def _collection_name(self, size: int) -> str:
        if not self.provider or not self.model:
            raise RuntimeError("Embedding provider is not configured")

        model_id = uuid5(NAMESPACE_URL, f"{self.provider}/{self.model}")
        return f"{COLLECTION_PREFIX}{model_id}_{size}"

    def _ensure_collection(self, size: int) -> str:
        name = self._collection_name(size)
        if not self.client.collection_exists(name):
            self.client.create_collection(
                name, vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE)
            )
        return name

    def replace_version(
        self,
        seminar_id: str,
        document_id: str,
        version_id: str,
        embeddings: list[tuple[Chunk, list[float]]],
    ) -> None:
        if not embeddings:
            self.delete_version(version_id)
            return

        size = len(embeddings[0][1])
        if not size or any(len(vector) != size for _, vector in embeddings):
            raise ValueError("Embeddings must have the same non-zero dimension")

        collection = self._ensure_collection(size)
        points = [
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, f"{version_id}:{index}")),
                vector=vector,
                payload={
                    "seminar_id": seminar_id,
                    "document_id": document_id,
                    "version_id": version_id,
                    "chunk_index": index,
                    "source_anchor_ids": chunk.source_anchor_ids,
                    "text": chunk.text,
                },
            )
            for index, (chunk, vector) in enumerate(embeddings)
        ]
        self.client.upsert(collection, points)

        # A shorter replacement leaves old chunks beyond the new last index.
        stale = models.Filter(
            must=[
                models.FieldCondition(key="version_id", match=models.MatchValue(value=version_id)),
                models.FieldCondition(key="chunk_index", range=models.Range(gte=len(points))),
            ]
        )
        self.client.delete(collection, stale)

    def search(
        self, seminar_id: str, document_id: str, version_id: str, vector: list[float], limit: int
    ) -> list[dict]:
        name = self._collection_name(len(vector))
        if not self.client.collection_exists(name):
            return []

        scope = {"seminar_id": seminar_id, "document_id": document_id, "version_id": version_id}
        conditions = [
            models.FieldCondition(key=key, match=models.MatchValue(value=value))
            for key, value in scope.items()
        ]
        result = self.client.query_points(
            name,
            query=vector,
            query_filter=models.Filter(must=conditions),
            limit=limit,
            with_payload=["chunk_index", "text", "source_anchor_ids"],
        )
        return [dict(point.payload or {}, score=point.score) for point in result.points]

    def delete_version(self, version_id: str) -> None:
        self._delete("version_id", version_id)

    def delete_document(self, document_id: str) -> None:
        self._delete("document_id", document_id)

    def _delete(self, key: str, value: str) -> None:
        condition = models.FieldCondition(key=key, match=models.MatchValue(value=value))
        for collection in self.client.get_collections().collections:
            if collection.name.startswith(COLLECTION_PREFIX):
                self.client.delete(collection.name, models.Filter(must=[condition]))
