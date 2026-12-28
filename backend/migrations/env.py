import os
from pathlib import Path

from alembic import context

from src.infrastructure.database.database import create_db_engine
from src.infrastructure.database.models import Base

local_db = Path(__file__).resolve().parents[2] / "data" / "alembic.db"
url = context.config.get_main_option("sqlalchemy.url") or os.getenv("DATABASE_URL")
engine = create_db_engine(url or f"sqlite:///{local_db}")

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()

engine.dispose()
