import re
from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    source_anchor_ids: list[str]


def chunk_blocks(blocks: list[dict], max_chars: int = 1500) -> list[Chunk]:
    if max_chars < 1:
        raise ValueError("max_chars must be positive")

    chunks = []
    chunk = None
    heading_only = False
    i = 0
    while i < len(blocks):
        block = blocks[i]
        i += 1
        text = block["text"].strip()
        kind = block.get("kind", "text")
        if not text or kind == "margin":
            continue

        following = blocks[i] if i < len(blocks) else {}
        pair = {kind, following.get("kind")}
        same_page = block.get("page_number") == following.get("page_number")
        group = [block]
        if pair == {"caption", "table"} and same_page:
            caption = block if kind == "caption" else following
            if not caption["text"].strip().lower().startswith(("abb", "fig")):
                group.append(following)
                i += 1
                kind = "table"

        anchors = [b["source_anchor_id"] for b in group]
        prefix = suffix = ""
        if kind == "table":
            prefix, text, suffix = _prepare_table(group, max_chars)

        capacity = max_chars - len(prefix) - len(suffix)
        required = len(text)
        if heading_only:
            # Keep at least the first data row with the table header.
            required = len(text.partition("\n")[0]) if kind == "table" else 1
        elif pair == {"caption", "figure"}:
            required += 2 + len(following["text"])
        starts_section = kind == "heading" and not heading_only
        if chunk and (starts_section or len(chunk.text) + 2 + required > capacity):
            chunk = None
        while text:
            if chunk is None:
                chunk = Chunk("", [])
                chunks.append(chunk)

            separator = "\n\n" if chunk.text else ""
            end = _split_at(text, capacity - len(chunk.text) - len(separator), kind)
            chunk.text += separator + prefix + text[:end] + suffix
            chunk.source_anchor_ids.extend(anchors)
            heading_only = kind == "heading"
            text = text[end:].lstrip()
            if text:
                chunk = None
    return chunks


def _prepare_table(group: list[dict], max_chars: int) -> tuple[str, str, str]:
    """Return the repeated prefix, data rows and repeated suffix."""
    first, last = group[0], group[-1]
    prefix = first["text"].strip() + "\n\n" if first["kind"] == "caption" else ""
    suffix = "\n\n" + last["text"].strip() if last["kind"] == "caption" else ""
    table = last if first["kind"] == "caption" else first
    text = table["text"].strip()
    header, _, rows = text.partition("\n")
    if rows and len(prefix + header + "\n" + suffix) < max_chars:
        return prefix + header + "\n", rows, suffix
    return "", prefix + text + suffix, ""


def _split_at(text: str, limit: int, kind: str) -> int:
    if len(text) <= limit:
        return len(text)
    if kind in ("list", "table"):
        row = text.rfind("\n", 0, limit + 1)
        if row > 0:
            return row
        # Avoid splitting a long reference immediately after its number.
        word = text.rfind(" ", 0, limit + 1)
        return word if word > 0 and " " in text[:word] else limit
    for pattern in (r"(?<=[.!?])\s+", r"\s+"):
        matches = list(re.finditer(pattern, text[:limit + 1]))
        if matches:
            return matches[-1].start()
    return limit
