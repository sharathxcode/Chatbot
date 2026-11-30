"""Full RAG pipeline: retrieve + generate + cite."""
from typing import List, Dict, Optional, Tuple
import logging
from app.services.embedding_service import embed_query
from app.services.vector_store import get_vector_store
from app.services.llm_service import generate_answer
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def answer_question(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    document_ids: Optional[List[int]] = None,
    top_k: int = None,
) -> Tuple[str, List[Dict]]:
    """
    Complete RAG flow.
    Returns (answer_text, citations_list)
    """
    top_k = top_k or settings.TOP_K
    
    # 1. Embed question
    try:
        q_emb = embed_query(question)
    except Exception as e:
        logger.error(f"Embedding failed: {e}")
        return (
            "Sorry, the embedding model is not available. Please check the server logs.",
            [],
        )
    
    # 2. Retrieve
    store = get_vector_store()
    results = store.search(
        q_emb,
        top_k=top_k,
        threshold=settings.SIMILARITY_THRESHOLD,
        document_ids=document_ids,
    )
    
    if not results:
        return (
            "The answer is not available in your uploaded notes. I can answer only from the documents you upload.",
            [],
        )
    
    # 3. Generate
    answer = await generate_answer(question, results, chat_history)
    
    # 4. Build clean citations
    citations = []
    seen = set()
    for r in results:
        key = (r.get("filename"), r.get("page_number"))
        if key in seen:
            continue
        seen.add(key)
        citations.append({
            "filename": r.get("filename"),
            "page_number": r.get("page_number"),
            "excerpt": (r.get("text") or "")[:250] + "...",
            "score": round(r.get("score", 0), 3),
            "document_id": r.get("document_id"),
            "chunk_id": r.get("chunk_id"),
        })
    
    return answer, citations


async def generate_study_content(
    tool: str,
    topic: Optional[str] = None,
    document_ids: Optional[List[int]] = None,
) -> Tuple[str, List[Dict]]:
    """
    Study tools that also go through RAG.
    tool: summarize | explain | mcq | 2mark | 5mark | 10mark | exam | flashcards | revision | quiz | important
    """
    prompts = {
        "summarize": "Provide a clear, structured summary of the key points from the retrieved notes.",
        "explain": f"Explain the following topic in simple student-friendly language using only the retrieved notes: {topic or 'the main concepts'}",
        "mcq": "Generate 5 multiple-choice questions (with 4 options each and the correct answer marked) based strictly on the retrieved notes.",
        "2mark": "Generate 5 short-answer questions (2-mark style) based on the retrieved notes. Include brief expected answers.",
        "5mark": "Generate 3 medium-length questions (5-mark style) based on the retrieved notes. Include outline answers.",
        "10mark": "Generate 2 long-answer questions (10-mark style) based on the retrieved notes. Include detailed outline answers.",
        "exam": "Generate a short practice exam (mix of short and long questions) based on the retrieved notes.",
        "flashcards": "Create 8 flashcards (Front / Back) covering the most important facts from the retrieved notes.",
        "revision": "Create concise revision notes / bullet points of the most important concepts from the retrieved notes.",
        "quiz": "Generate one quiz question (any type) from the retrieved notes. Wait for the student answer in the next turn.",
        "important": "List the most important topics and concepts that appear in the retrieved notes, ranked by relevance for exams.",
    }
    
    question = prompts.get(tool, prompts["summarize"])
    if topic and tool not in ("explain",):
        question = f"Regarding the topic '{topic}': {question}"
    
    return await answer_question(question, document_ids=document_ids, top_k=8)
