from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime


class DocumentOut(BaseModel):
    id: int
    original_filename: str
    filename: str
    file_size: int
    page_count: int
    subject: str
    status: str
    error_message: Optional[str] = None
    chunk_count: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class Citation(BaseModel):
    filename: str
    page_number: int
    excerpt: str
    score: float = 0.0
    document_id: Optional[int] = None
    chunk_id: Optional[str] = None


class ChatRequest(BaseModel):
    question: str
    session_id: Optional[int] = None
    document_ids: Optional[List[int]] = None  # restrict to specific docs


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]
    session_id: int
    message_id: Optional[int] = None


class StudyToolRequest(BaseModel):
    tool: str  # summarize, explain, mcq, 2mark, 5mark, 10mark, exam, flashcards, revision, quiz, important
    topic: Optional[str] = None
    document_ids: Optional[List[int]] = None
    session_id: Optional[int] = None


class SessionOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    citations: Optional[Any] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class SessionDetail(BaseModel):
    id: int
    title: str
    messages: List[MessageOut]
    
    class Config:
        from_attributes = True


class StatusOut(BaseModel):
    status: str
    documents: int
    chunks: int
    embedding_model: str
    ai_provider: str
    vector_count: int
