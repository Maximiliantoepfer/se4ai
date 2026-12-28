from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from .core.config import Settings
from .core.logging import configure_logging
from .infrastructure.database.database import create_db_engine

settings = Settings()
configure_logging(settings.log_level)

app = FastAPI(title="Randnotiz API", version="0.1.0")
app.state.session_factory = sessionmaker(create_db_engine(settings.database_url))
