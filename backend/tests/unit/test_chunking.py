from src.modules.rag.chunking import Chunk, chunk_blocks


def test_merge_blocks_across_pages():
    blocks = [
        {"source_anchor_id": "a", "page_number": 1, "text": "Ende"},
        {"source_anchor_id": "b", "page_number": 2, "text": "Anfang"},
        {"source_anchor_id": "c", "page_number": 2, "text": "Fazit"},
    ]
    assert chunk_blocks(blocks, max_chars=12) == [
        Chunk("Ende\n\nAnfang", ["a", "b"]),
        Chunk("Fazit", ["c"]),
    ]


def test_split_long_block_keeps_anchor():
    blocks = [{"source_anchor_id": "a", "text": "Ein Satz. Es folgen viele Worte."}]
    assert chunk_blocks(blocks, max_chars=12) == [
        Chunk("Ein Satz.", ["a"]),
        Chunk("Es folgen", ["a"]),
        Chunk("viele Worte.", ["a"]),
    ]


def test_heading_stays_with_first_reference():
    blocks = [
        {"source_anchor_id": "a", "text": "Fazit"},
        {"source_anchor_id": "b", "kind": "heading", "text": "Quellen"},
        {"source_anchor_id": "c", "kind": "list", "text": "1. Buch\n2. Artikel"},
    ]
    assert chunk_blocks(blocks, max_chars=20) == [
        Chunk("Fazit", ["a"]),
        Chunk("Quellen\n\n1. Buch", ["b", "c"]),
        Chunk("2. Artikel", ["c"]),
    ]


def test_split_table_repeats_caption_and_header():
    blocks = [
        {"source_anchor_id": "a", "kind": "caption", "text": "Tabelle 1"},
        {"source_anchor_id": "b", "kind": "table", "text": "A | B\n1 | 2\n3 | 4\n5 | 6"},
    ]
    assert chunk_blocks(blocks, max_chars=28) == [
        Chunk("Tabelle 1\n\nA | B\n1 | 2\n3 | 4", ["a", "b"]),
        Chunk("Tabelle 1\n\nA | B\n5 | 6", ["a", "b"]),
    ]


def test_caption_belongs_to_table_on_same_page():
    blocks = [
        {"source_anchor_id": "a", "page_number": 1, "kind": "table", "text": "A | B\n1 | 2"},
        {"source_anchor_id": "b", "page_number": 2, "kind": "caption", "text": "Tabelle 2"},
        {"source_anchor_id": "c", "page_number": 2, "kind": "table", "text": "C | D\n3 | 4"},
    ]
    assert chunk_blocks(blocks, max_chars=22) == [
        Chunk("A | B\n1 | 2", ["a"]),
        Chunk("Tabelle 2\n\nC | D\n3 | 4", ["b", "c"]),
    ]
