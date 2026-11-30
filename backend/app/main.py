import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.db.database import init_db
from app.api.routes import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.VECTOR_STORE_DIR, exist_ok=True)
    await init_db()
    logger.info("Database initialized")
    logger.info(f"AI Provider: {settings.AI_PROVIDER}")
    logger.info(f"Embedding model: {settings.EMBEDDING_MODEL}")
    # Warm up embedding model (optional, can be slow first time)
    try:
        from app.services.embedding_service import get_embedding_model
        get_embedding_model()
        logger.info("Embedding model ready")
    except Exception as e:
        logger.warning(f"Embedding model not loaded yet: {e}")
    yield
    # Shutdown
    logger.info("Shutting down")


app = FastAPI(
    title="Personal AI Notes Assistant",
    description="RAG-powered study assistant that answers only from your uploaded PDFs",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "Personal AI Notes Assistant",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "/api/status",
    }
