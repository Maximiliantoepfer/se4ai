from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from src.infrastructure.database.database import create_db_engine
from src.modules.documents.anonymizer import Anonymizer


@pytest.fixture(scope="session")
def anonymizer():
    return Anonymizer()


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
