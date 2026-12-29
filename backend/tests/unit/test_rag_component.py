from unittest.mock import Mock

from src.infrastructure.llm.llm_component import LLMComponent
from src.modules.rag.chunking import Chunk
from src.modules.rag.rag_component import RAGComponent


def test_embed_blocks_pairs_chunks_with_embeddings():
    llm = Mock(spec=LLMComponent)
    llm.embed.return_value = [[0.1], [0.2]]
    blocks = [
        {"source_anchor_id": "a", "text": "Einleitung"},
        {"source_anchor_id": "b", "kind": "heading", "text": "Fazit"},
        {"source_anchor_id": "c", "text": "Ergebnis"},
    ]

    assert RAGComponent(llm, Mock()).embed_blocks(blocks) == [
        (Chunk("Einleitung", ["a"]), [0.1]),
        (Chunk("Fazit\n\nErgebnis", ["b", "c"]), [0.2]),
    ]
    llm.embed.assert_called_once_with(["Einleitung", "Fazit\n\nErgebnis"])
