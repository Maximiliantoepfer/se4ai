import json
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

    def load_anonymized(self, key: str) -> list[dict]:
        path = self.get_path(key).with_name("anonymized.json")
        return json.loads(path.read_text(encoding="utf-8"))

    @contextmanager
    def save_anonymized(self, pdf_path: Path, blocks: list[dict]):
        path = pdf_path.with_name("anonymized.json")
        previous = path.read_bytes() if path.exists() else None
        self._replace(path, json.dumps(blocks, ensure_ascii=False).encode("utf-8"))
        try:
            yield
        except Exception:
            # Restore the file if the database commit fails.
            if previous is None:
                path.unlink(missing_ok=True)
            else:
                self._replace(path, previous)
            raise

    @staticmethod
    def _replace(path: Path, content: bytes) -> None:
        temporary = path.with_name(path.name + ".tmp")
        try:
            temporary.write_bytes(content)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    def delete(self, key: str) -> None:
        self.get_path(key).unlink(missing_ok=True)

    def delete_document(self, seminar_id: str, document_id: str):
        return self._delete_folder(seminar_id, document_id)

    def delete_version(self, seminar_id: str, document_id: str, version_id: str):
        return self._delete_folder(seminar_id, document_id, version_id)

    @contextmanager
    def _delete_folder(self, seminar_id: str, document_id: str, version_id: str | None = None):
        folder = self.root / str(UUID(seminar_id)) / str(UUID(document_id))
        if version_id is not None:
            folder /= str(UUID(version_id))
        if not folder.exists():
            yield
            return

        # Keep the files recoverable until the database commit succeeds.
        pending = folder.with_suffix(".deleting")
        folder.rename(pending)
        try:
            yield
        except Exception:
            pending.rename(folder)
            raise
        rmtree(pending)
