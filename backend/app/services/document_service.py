"""Document upload, processing, and management."""
import os
import uuid
import shutil
import logging
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from fastapi import UploadFile, HTTPException

from app.core.config import get_settings
from app.models.models import Document, Chunk
from app.services.pdf_service import extract_text_from_pdf, get_pdf_metadata
from app.services.chunking_service import chunk_pages
from app.services.embedding_service import embed_texts
from app.services.vector_store import get_vector_store

logger = logging.getLogger(__name__)
settings = get_settings()


async def save_upload(file: UploadFile, subject: str = "General") -> str:
    """Save uploaded file to disk, return absolute path."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    ext = os.path.splitext(file.filename or "doc.pdf")[1].lower()
    if ext != ".pdf":
        raise HTTPException(400, "Only PDF files are supported")
    
    unique_name = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(settings.UPLOAD_DIR, unique_name)
    
    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(400, f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit")
    
    with open(path, "wb") as f:
        f.write(content)
    
    return path, unique_name, len(content)


async def process_document(
    db: AsyncSession,
    file_path: str,
    original_filename: str,
    unique_filename: str,
    file_size: int,
    subject: str = "General",
) -> Document:
    """Full pipeline: extract → chunk → embed → store → DB."""
    # Create DB record
    doc = Document(
        filename=unique_filename,
        original_filename=original_filename,
        file_path=file_path,
        file_size=file_size,
        subject=subject or "General",
        status="processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    
    try:
        # Metadata
        meta = get_pdf_metadata(file_path)
        doc.page_count = meta.get("page_count", 0)
        
        # Extract
        pages = extract_text_from_pdf(file_path, use_ocr=True)
        if not any(p.get("text") for p in pages):
            raise ValueError("No text could be extracted from the PDF")
        
        # Chunk
        chunks_data = chunk_pages(pages, original_filename, doc.id)
        if not chunks_data:
            raise ValueError("No chunks produced from the PDF")
        
        # Embed
        texts = [c["text"] for c in chunks_data]
        embeddings = embed_texts(texts)
        
        # Vector store
        store = get_vector_store()
        store.add_embeddings(embeddings, chunks_data)
        
        # Save chunks to DB
        for c in chunks_data:
            chunk = Chunk(
                document_id=doc.id,
                chunk_id=c["chunk_id"],
                text=c["text"],
                page_number=c["page_number"],
                chunk_index=c["chunk_index"],
                token_count=c["token_count"],
            )
            db.add(chunk)
        
        doc.chunk_count = len(chunks_data)
        doc.status = "ready"
        await db.commit()
        await db.refresh(doc)
        logger.info(f"Processed {original_filename}: {len(chunks_data)} chunks")
        return doc
    
    except Exception as e:
        logger.exception(f"Processing failed for {original_filename}")
        doc.status = "error"
        doc.error_message = str(e)
        await db.commit()
        raise HTTPException(500, f"Failed to process PDF: {str(e)}")


async def list_documents(db: AsyncSession) -> List[Document]:
    result = await db.execute(select(Document).order_by(Document.created_at.desc()))
    return result.scalars().all()


async def get_document(db: AsyncSession, doc_id: int) -> Optional[Document]:
    result = await db.execute(select(Document).where(Document.id == doc_id))
    return result.scalar_one_or_none()


async def delete_document(db: AsyncSession, doc_id: int) -> bool:
    doc = await get_document(db, doc_id)
    if not doc:
        return False
    
    # Remove from vector store
    store = get_vector_store()
    store.delete_by_document(doc_id)
    
    # Delete file
    if doc.file_path and os.path.exists(doc.file_path):
        try:
            os.remove(doc.file_path)
        except OSError:
            pass
    
    # DB cascade deletes chunks
    await db.delete(doc)
    await db.commit()
    return True


async def search_documents(db: AsyncSession, query: str) -> List[Document]:
    q = f"%{query}%"
    result = await db.execute(
        select(Document).where(
            (Document.original_filename.ilike(q)) | (Document.subject.ilike(q))
        ).order_by(Document.created_at.desc())
    )
    return result.scalars().all()
