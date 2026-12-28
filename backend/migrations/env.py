from alembic import context

from src.core.config import Settings
from src.infrastructure.database.database import create_db_engine
from src.infrastructure.database.models import Base

url = context.config.get_main_option("sqlalchemy.url") or Settings().database_url
engine = create_db_engine(url)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()

engine.dispose()
