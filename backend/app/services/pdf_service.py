"""PDF text extraction with optional OCR for scanned pages."""
import os
import fitz  # PyMuPDF
from typing import List, Dict, Tuple, Optional
from PIL import Image
import io
import logging

logger = logging.getLogger(__name__)

# Optional OCR
try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logger.warning("pytesseract not available – OCR disabled")


def extract_text_from_pdf(file_path: str, use_ocr: bool = True) -> List[Dict]:
    """
    Extract text from each page of a PDF.
    Returns list of {page_number, text, is_ocr}.
    """
    pages = []
    try:
        doc = fitz.open(file_path)
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text").strip()
            is_ocr = False
            
            # If little/no text and OCR enabled, try OCR
            if use_ocr and OCR_AVAILABLE and len(text) < 50:
                try:
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # higher res
                    img_data = pix.tobytes("png")
                    image = Image.open(io.BytesIO(img_data))
                    ocr_text = pytesseract.image_to_string(image)
                    if ocr_text and len(ocr_text.strip()) > len(text):
                        text = ocr_text.strip()
                        is_ocr = True
                except Exception as e:
                    logger.warning(f"OCR failed on page {page_num + 1}: {e}")
            
            pages.append({
                "page_number": page_num + 1,
                "text": text,
                "is_ocr": is_ocr,
            })
        doc.close()
    except Exception as e:
        logger.error(f"Failed to extract PDF {file_path}: {e}")
        raise
    
    return pages


def get_pdf_metadata(file_path: str) -> Dict:
    """Return basic PDF metadata."""
    try:
        doc = fitz.open(file_path)
        meta = {
            "page_count": len(doc),
            "title": doc.metadata.get("title") or "",
            "author": doc.metadata.get("author") or "",
        }
        doc.close()
        return meta
    except Exception as e:
        logger.error(f"Metadata error: {e}")
        return {"page_count": 0, "title": "", "author": ""}
