from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
import os

from app.db.database import get_db
from app.models.models import Document, Chunk, ChatSession, ChatMessage
from app.api.schemas import (
    DocumentOut, ChatRequest, ChatResponse, StudyToolRequest,
    SessionOut, SessionDetail, MessageOut, StatusOut, Citation,
)
from app.services.document_service import (
    save_upload, process_document, list_documents,
    get_document, delete_document, search_documents,
)
from app.services.rag_service import answer_question, generate_study_content
from app.services.vector_store import get_vector_store
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


# ---------- Documents ----------

@router.post("/documents/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    subject: str = Form("General"),
    db: AsyncSession = Depends(get_db),
):
    path, unique_name, size = await save_upload(file, subject)
    doc = await process_document(
        db,
        file_path=path,
        original_filename=file.filename or "document.pdf",
        unique_filename=unique_name,
        file_size=size,
        subject=subject,
    )
    return doc


@router.get("/documents", response_model=List[DocumentOut])
async def get_documents(db: AsyncSession = Depends(get_db)):
    return await list_documents(db)


@router.get("/documents/search", response_model=List[DocumentOut])
async def search_docs(q: str = Query(...), db: AsyncSession = Depends(get_db)):
    return await search_documents(db, q)


@router.get("/documents/{doc_id}", response_model=DocumentOut)
async def get_doc(doc_id: int, db: AsyncSession = Depends(get_db)):
    doc = await get_document(db, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc


@router.delete("/documents/{doc_id}")
async def remove_document(doc_id: int, db: AsyncSession = Depends(get_db)):
    ok = await delete_document(db, doc_id)
    if not ok:
        raise HTTPException(404, "Document not found")
    return {"status": "deleted", "id": doc_id}


@router.get("/documents/{doc_id}/file")
async def download_document(doc_id: int, db: AsyncSession = Depends(get_db)):
    doc = await get_document(db, doc_id)
    if not doc or not os.path.exists(doc.file_path):
        raise HTTPException(404, "File not found")
    return FileResponse(
        doc.file_path,
        filename=doc.original_filename,
        media_type="application/pdf",
    )


# ---------- Chat ----------

@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    # Session
    if req.session_id:
        result = await db.execute(select(ChatSession).where(ChatSession.id == req.session_id))
        session = result.scalar_one_or_none()
        if not session:
            raise HTTPException(404, "Session not found")
    else:
        session = ChatSession(title=req.question[:60] or "New Chat")
        db.add(session)
        await db.commit()
        await db.refresh(session)
    
    # History
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at)
    )
    history_msgs = result.scalars().all()
    history = [{"role": m.role, "content": m.content} for m in history_msgs]
    
    # Save user message
    user_msg = ChatMessage(session_id=session.id, role="user", content=req.question)
    db.add(user_msg)
    
    # RAG
    answer, citations = await answer_question(
        req.question,
        chat_history=history,
        document_ids=req.document_ids,
    )
    
    # Save assistant message
    asst_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=answer,
        citations=[c for c in citations],
    )
    db.add(asst_msg)
    
    # Update session title if first message
    if not history:
        session.title = req.question[:80]
    
    await db.commit()
    await db.refresh(asst_msg)
    
    return ChatResponse(
        answer=answer,
        citations=[Citation(**c) for c in citations],
        session_id=session.id,
        message_id=asst_msg.id,
    )


@router.post("/study", response_model=ChatResponse)
async def study_tool(req: StudyToolRequest, db: AsyncSession = Depends(get_db)):
    if req.session_id:
        result = await db.execute(select(ChatSession).where(ChatSession.id == req.session_id))
        session = result.scalar_one_or_none()
        if not session:
            raise HTTPException(404, "Session not found")
    else:
        session = ChatSession(title=f"Study: {req.tool}")
        db.add(session)
        await db.commit()
        await db.refresh(session)
    
    answer, citations = await generate_study_content(
        tool=req.tool,
        topic=req.topic,
        document_ids=req.document_ids,
    )
    
    user_content = f"[Study tool: {req.tool}]" + (f" Topic: {req.topic}" if req.topic else "")
    db.add(ChatMessage(session_id=session.id, role="user", content=user_content))
    asst = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=answer,
        citations=citations,
    )
    db.add(asst)
    await db.commit()
    await db.refresh(asst)
    
    return ChatResponse(
        answer=answer,
        citations=[Citation(**c) for c in citations],
        session_id=session.id,
        message_id=asst.id,
    )


# ---------- Sessions ----------

@router.get("/sessions", response_model=List[SessionOut])
async def list_sessions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ChatSession).order_by(ChatSession.updated_at.desc()))
    return result.scalars().all()


@router.get("/sessions/{session_id}", response_model=SessionDetail)
async def get_session(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ChatSession).where(ChatSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(404, "Session not found")
    msg_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
    )
    messages = msg_result.scalars().all()
    return SessionDetail(
        id=session.id,
        title=session.title,
        messages=[MessageOut.model_validate(m) for m in messages],
    )


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ChatSession).where(ChatSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(404, "Session not found")
    await db.delete(session)
    await db.commit()
    return {"status": "deleted"}


# ---------- Status ----------

@router.get("/status", response_model=StatusOut)
async def status(db: AsyncSession = Depends(get_db)):
    doc_count = (await db.execute(select(func.count(Document.id)))).scalar() or 0
    chunk_count = (await db.execute(select(func.count(Chunk.id)))).scalar() or 0
    store = get_vector_store()
    return StatusOut(
        status="ok",
        documents=doc_count,
        chunks=chunk_count,
        embedding_model=settings.EMBEDDING_MODEL,
        ai_provider=settings.AI_PROVIDER,
        vector_count=store.index.ntotal if store.index else 0,
    )
