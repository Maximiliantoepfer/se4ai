from pathlib import Path


class ObjectStore:
    def __init__(self, root: Path = Path("/data/documents")):
        self.root = root

    def save(self, key: str, content: bytes) -> None:
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def delete(self, key: str) -> None:
        (self.root / key).unlink(missing_ok=True)
