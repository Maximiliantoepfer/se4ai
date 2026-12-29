from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from .api.v1 import document_controller, grading_controller, seminar_controller
from .core.config import Settings
from .core.logging import configure_logging
from .infrastructure.database.database import create_db_engine
from .infrastructure.llm.llm_component import LLMComponent
from .infrastructure.objectstore.object_store import ObjectStore
from .infrastructure.vectorstore.vector_store import VectorStore
from .modules.documents.anonymizer import Anonymizer
from .modules.documents.document_component import DocumentComponent
from .modules.grading.grading_component import GradingComponent
from .modules.rag.rag_component import RAGComponent
from .modules.seminars.seminar_component import SeminarComponent

settings = Settings()
configure_logging(settings.log_level)

app = FastAPI(title="Randnotiz API", version="0.1.0")
app.state.session_factory = sessionmaker(create_db_engine(settings.database_url))
app.state.llm_component = LLMComponent(settings)
app.state.vector_store = VectorStore(settings)
app.state.rag_component = RAGComponent(app.state.llm_component, app.state.vector_store)
app.state.seminar_component = SeminarComponent(app.state.session_factory)
app.state.document_component = DocumentComponent(
    app.state.session_factory, ObjectStore(), Anonymizer(), app.state.rag_component
)
app.state.grading_component = GradingComponent(
    app.state.session_factory, app.state.document_component, app.state.llm_component
)

app.include_router(seminar_controller.router, prefix="/api/v1")
app.include_router(document_controller.router, prefix="/api/v1")
app.include_router(grading_controller.router, prefix="/api/v1")
