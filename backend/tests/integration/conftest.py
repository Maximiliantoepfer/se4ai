from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from src.core.config import Settings
from src.infrastructure.database.database import create_db_engine
from src.infrastructure.vectorstore.vector_store import VectorStore
from src.modules.documents.anonymizer import Anonymizer


@pytest.fixture(scope="session")
def anonymizer():
    return Anonymizer()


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


@pytest.fixture
def session(tmp_path):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    config = Config(Path(__file__).parents[2] / "alembic.ini")
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")

    engine = create_db_engine(url)
    with Session(engine) as session:
        yield session
    engine.dispose()
