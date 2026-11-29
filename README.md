# Personal AI Notes Assistant (RAG)

A fully functional **Retrieval-Augmented Generation (RAG)** personal study assistant.  
Upload your PDF notes, textbooks, and question papers. Ask questions in natural language — the AI answers **only** from your uploaded documents and always cites sources (filename + page number).

---

## Features

- **Complete RAG pipeline**: Upload → Extract (OCR supported) → Chunk → Embed → FAISS vector store → Retrieve → Generate with strict system prompt → Cite
- **Strict no-hallucination policy**: If the answer is not in your notes, the assistant says so
- **Multi-PDF support** with subject tagging, search, and delete
- **Study tools**: Summarize, Explain simply, MCQs, 2/5/10-mark questions, Flashcards, Revision notes, Important topics, Quiz me
- **Chat history** and conversational follow-ups (still constrained to your notes)
- **Modern UI**: ChatGPT-style, light/dark mode, responsive
- **Configurable AI**: Grok (xAI), OpenAI-compatible, Ollama (local), or Mock (offline)
- **Local embeddings**: `all-MiniLM-L6-v2` via sentence-transformers (no external embedding API required)
- **Privacy**: Documents stay on your machine; only retrieved chunks are sent to the LLM API

---

## Architecture

```
PDF Upload
    ↓
PDF Text Extraction (PyMuPDF + optional Tesseract OCR)
    ↓
Text Cleaning + Chunking (≈700 tokens, 120 overlap)
    ↓
Embedding Generation (sentence-transformers)
    ↓
Vector Database (FAISS)
    ↓
User Question → Question Embedding → Semantic Search (Top-K)
    ↓
Retrieved Chunks + Strict System Prompt → LLM
    ↓
Answer + Source Citations (filename + page)
```

---

## Requirements

- **Python 3.10+**
- **Node.js 18+** (for the frontend)
- **(Optional)** Tesseract OCR for scanned PDFs
- **(Optional)** Ollama or an OpenAI/Grok API key for generative answers

### Windows notes

- Install [Python](https://www.python.org/downloads/) and check “Add to PATH”
- Install [Node.js LTS](https://nodejs.org/)
- For OCR: install [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) and add it to PATH

---

## Quick Start (Local)

### 1. Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# Install dependencies (first run downloads the embedding model ~90 MB)
pip install -r requirements.txt

# Copy environment file
copy .env.example .env          # Windows
# cp .env.example .env          # macOS / Linux

# Edit .env if you want a real LLM (default is "mock")
# AI_PROVIDER=mock | openai | grok | ollama

# Start the API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend runs at: http://127.0.0.1:8000  
API docs: http://127.0.0.1:8000/docs

### 2. Frontend

Open a **new terminal**:

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: http://127.0.0.1:5173

### 3. Use the app

1. Open http://127.0.0.1:5173
2. Click **Upload PDF Notes** and select one or more PDFs
3. Wait until status becomes `ready`
4. Ask questions or use the **Study Tools** buttons
5. Every answer shows source citations

---

## Configuration (`.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `AI_PROVIDER` | `mock` / `openai` / `grok` / `ollama` | `mock` |
| `OPENAI_API_KEY` | OpenAI or compatible key | — |
| `OPENAI_BASE_URL` | e.g. `https://api.openai.com/v1` | OpenAI |
| `OPENAI_MODEL` | Model name | `gpt-4o-mini` |
| `GROK_API_KEY` | xAI Grok key | — |
| `OLLAMA_BASE_URL` | Local Ollama | `http://localhost:11434` |
| `EMBEDDING_MODEL` | sentence-transformers model | `all-MiniLM-L6-v2` |
| `CHUNK_SIZE` | Tokens per chunk | `700` |
| `CHUNK_OVERLAP` | Overlap tokens | `120` |
| `TOP_K` | Chunks retrieved | `5` |
| `SIMILARITY_THRESHOLD` | Min cosine similarity | `0.35` |

**Mock mode** works completely offline and returns extractive answers from the top retrieved chunk — perfect for testing the RAG pipeline without an API key.

---

## Project Structure

```
personal-ai-notes-assistant/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes & schemas
│   │   ├── core/         # Settings
│   │   ├── db/           # SQLAlchemy + SQLite
│   │   ├── models/       # Document, Chunk, Chat models
│   │   ├── services/     # PDF, chunking, embeddings, FAISS, RAG, LLM
│   │   └── main.py
│   ├── uploads/          # Stored PDFs
│   ├── vector_store/     # FAISS index + metadata
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx       # Full UI
│   │   ├── services/api.js
│   │   └── ...
│   ├── package.json
│   └── vite.config.js
├── sample_data/          # Example text for testing
├── README.md
└── start scripts
```

---

## Strict System Prompt

The LLM is instructed:

> You must answer questions exclusively using the information retrieved from the user's uploaded documents.  
> Never use pretrained knowledge.  
> If the retrieved context does not contain the answer, respond: “The answer is not available in your uploaded notes.”

---

## Testing the RAG Pipeline

1. Upload a sample PDF (or create one from `sample_data/`).
2. Ask a question that appears in the PDF → you should get an answer + citations.
3. Ask something unrelated → you should get: *“The answer is not available in your uploaded notes.”*
4. Check `/api/status` for document / vector counts.

---

## Privacy

- PDFs and embeddings are stored only on the machine running the backend.
- When using an external LLM API, **only the retrieved text chunks** (not the full PDF) are sent.
- Delete a document from the UI to remove the file, database rows, and FAISS vectors.

---

## License

MIT — free for personal and educational use.
