from contextlib import contextmanager
from pathlib import Path
from shutil import rmtree
from uuid import UUID


class ObjectStore:
    def __init__(self, root: Path = Path("/data/documents")):
        self.root = root

    def get_path(self, key: str) -> Path:
        return self.root / key

    def save(self, key: str, content: bytes) -> None:
        path = self.get_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def delete(self, key: str) -> None:
        self.get_path(key).unlink(missing_ok=True)

    @contextmanager
    def delete_document(self, seminar_id: str, document_id: str):
        folder = self.root / str(UUID(seminar_id)) / str(UUID(document_id))
        if not folder.exists():
            yield
            return

        # Keep all versions recoverable until the database commit succeeds.
        pending = folder.with_suffix(".deleting")
        folder.rename(pending)
        try:
            yield
        except Exception:
            pending.rename(folder)
            raise
        rmtree(pending)
