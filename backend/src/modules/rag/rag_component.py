from ...infrastructure.llm.llm_component import LLMComponent
from .chunking import Chunk, chunk_blocks


class RAGComponent:
    def __init__(self, llm_component: LLMComponent):
        self.llm_component = llm_component

    def embed_blocks(self, blocks: list[dict]) -> list[tuple[Chunk, list[float]]]:
        chunks = chunk_blocks(blocks)
        embeddings = self.llm_component.embed([chunk.text for chunk in chunks])
        return list(zip(chunks, embeddings, strict=True))
