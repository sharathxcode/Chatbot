"""Text chunking with overlap, preserving page numbers and metadata."""
from typing import List, Dict
import re
from app.core.config import get_settings

settings = get_settings()


def estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 chars per token)."""
    return max(1, len(text) // 4)


def clean_text(text: str) -> str:
    """Basic cleaning while preserving meaning."""
    # Normalize whitespace
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def chunk_pages(
    pages: List[Dict],
    document_filename: str,
    document_id: int,
    chunk_size: int = None,
    chunk_overlap: int = None,
) -> List[Dict]:
    """
    Split page texts into overlapping chunks.
    Each chunk keeps: document name, page number, chunk index, text.
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
    
    chunks = []
    global_chunk_index = 0
    
    for page in pages:
        page_num = page["page_number"]
        text = clean_text(page.get("text", ""))
        if not text:
            continue
        
        # Split by paragraphs first for better semantic boundaries
        paragraphs = re.split(r'\n\s*\n', text)
        current = ""
        current_tokens = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            para_tokens = estimate_tokens(para)
            
            if current_tokens + para_tokens > chunk_size and current:
                # Emit current chunk
                chunks.append(_make_chunk(
                    current.strip(),
                    document_filename,
                    document_id,
                    page_num,
                    global_chunk_index,
                ))
                global_chunk_index += 1
                
                # Start new with overlap
                if chunk_overlap > 0:
                    overlap_text = _get_overlap(current, chunk_overlap)
                    current = overlap_text + "\n\n" + para
                    current_tokens = estimate_tokens(current)
                else:
                    current = para
                    current_tokens = para_tokens
            else:
                if current:
                    current += "\n\n" + para
                else:
                    current = para
                current_tokens = estimate_tokens(current)
        
        # Last chunk for this page
        if current.strip():
            chunks.append(_make_chunk(
                current.strip(),
                document_filename,
                document_id,
                page_num,
                global_chunk_index,
            ))
            global_chunk_index += 1
    
    return chunks


def _make_chunk(text: str, filename: str, doc_id: int, page: int, idx: int) -> Dict:
    return {
        "chunk_id": f"doc{doc_id}_p{page}_c{idx}",
        "document_id": doc_id,
        "filename": filename,
        "page_number": page,
        "chunk_index": idx,
        "text": text,
        "token_count": estimate_tokens(text),
    }


def _get_overlap(text: str, overlap_tokens: int) -> str:
    """Take roughly the last `overlap_tokens` from text."""
    words = text.split()
    # ~1.3 words per token rough
    n_words = max(10, int(overlap_tokens * 1.3))
    if len(words) <= n_words:
        return text
    return " ".join(words[-n_words:])
