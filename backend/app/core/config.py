from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Literal
import os


class Settings(BaseSettings):
    # AI Provider
    AI_PROVIDER: Literal["grok", "openai", "ollama", "mock"] = "mock"
    
    GROK_API_KEY: str = ""
    GROK_BASE_URL: str = "https://api.x.ai/v1"
    GROK_MODEL: str = "grok-beta"
    
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    
    # Embeddings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    
    # RAG
    CHUNK_SIZE: int = 700
    CHUNK_OVERLAP: int = 120
    TOP_K: int = 5
    SIMILARITY_THRESHOLD: float = 0.35
    
    # App
    SECRET_KEY: str = "change-this-to-a-random-secret-key"
    DATABASE_URL: str = "sqlite+aiosqlite:///./notes_assistant.db"
    UPLOAD_DIR: str = "./uploads"
    VECTOR_STORE_DIR: str = "./vector_store"
    MAX_UPLOAD_SIZE_MB: int = 50
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
