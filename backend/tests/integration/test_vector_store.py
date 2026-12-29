import pytest

from src.core.config import Settings
from src.infrastructure.vectorstore.vector_store import VectorStore
from src.modules.rag.chunking import Chunk


@pytest.fixture
def store():
    settings = Settings(
        _secrets_dir=(),
        database_url="sqlite://",
        qdrant_url=":memory:",
        ai_provider="test",
        embedding_model="test/model",
    )
    return VectorStore(settings)


def test_replace_version(store):
    first = (Chunk("Einleitung", ["a"]), [1.0, 0.0])
    second = (Chunk("Fazit", ["b"]), [0.0, 1.0])
    store.replace_version("s", "d", "v1", [first, second])
    store.replace_version("s", "d", "v1", [second])

    name = store.client.get_collections().collections[0].name
    points, _ = store.client.scroll(name, with_vectors=True)
    assert len(points) == 1
    assert points[0].vector == [0.0, 1.0]
    assert points[0].payload == {
        "seminar_id": "s",
        "document_id": "d",
        "version_id": "v1",
        "chunk_index": 0,
        "source_anchor_ids": ["b"],
        "text": "Fazit",
    }


def test_delete_version_and_document(store):
    embeddings = [(Chunk("Text", ["a"]), [1.0, 0.0])]
    for version_id in ("v1", "v2", "v3"):
        store.replace_version("s", "d1", version_id, embeddings)
    store.replace_version("s", "d2", "v4", embeddings)
    name = store.client.get_collections().collections[0].name

    store.delete_version("v1")
    points, _ = store.client.scroll(name)
    assert {p.payload["version_id"] for p in points} == {"v2", "v3", "v4"}

    store.delete_document("d1")
    points, _ = store.client.scroll(name)
    assert [p.payload["version_id"] for p in points] == ["v4"]
