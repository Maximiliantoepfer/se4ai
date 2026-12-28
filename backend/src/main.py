from fastapi import FastAPI

from .core.config import Settings
from .core.logging import configure_logging

settings = Settings()
configure_logging(settings.log_level)

app = FastAPI(title="Randnotiz API", version="0.1.0")
