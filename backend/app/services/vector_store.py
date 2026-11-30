"""FAISS-based vector store with metadata."""
import os
import json
import pickle
import numpy as np
import faiss
from typing import List, Dict, Optional, Tuple
import logging
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class VectorStore:
    def __init__(self, store_dir: str = None):
        self.store_dir = store_dir or settings.VECTOR_STORE_DIR
        os.makedirs(self.store_dir, exist_ok=True)
        self.index_path = os.path.join(self.store_dir, "faiss.index")
        self.meta_path = os.path.join(self.store_dir, "metadata.pkl")
        self.id_map_path = os.path.join(self.store_dir, "id_map.json")
        
        self.index: Optional[faiss.Index] = None
        self.metadata: List[Dict] = []  # parallel to FAISS ids
        self.id_to_pos: Dict[str, int] = {}  # chunk_id -> position in index
        
        self._load()
    
    def _load(self):
        if os.path.exists(self.index_path) and os.path.exists(self.meta_path):
            try:
                self.index = faiss.read_index(self.index_path)
                with open(self.meta_path, "rb") as f:
                    self.metadata = pickle.load(f)
                if os.path.exists(self.id_map_path):
                    with open(self.id_map_path, "r") as f:
                        self.id_to_pos = json.load(f)
                logger.info(f"Loaded FAISS index with {self.index.ntotal} vectors")
            except Exception as e:
                logger.warning(f"Could not load existing index: {e}. Starting fresh.")
                self._create_empty()
        else:
            self._create_empty()
    
    def _create_empty(self, dim: int = 384):
        # all-MiniLM-L6-v2 is 384-dim
        self.index = faiss.IndexFlatIP(dim)  # Inner product (cosine after normalize)
        self.metadata = []
        self.id_to_pos = {}
    
    def _save(self):
        faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "wb") as f:
            pickle.dump(self.metadata, f)
        with open(self.id_map_path, "w") as f:
            json.dump(self.id_to_pos, f)
    
    def add_embeddings(
        self,
        embeddings: np.ndarray,
        metadatas: List[Dict],
    ):
        """Add vectors + metadata. embeddings shape (N, dim)."""
        if embeddings is None or len(embeddings) == 0:
            return
        
        if self.index is None or self.index.ntotal == 0:
            dim = embeddings.shape[1]
            self._create_empty(dim)
        
        # Ensure normalized for IP = cosine
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1
        embeddings = embeddings / norms
        
        start_pos = self.index.ntotal
        self.index.add(embeddings)
        
        for i, meta in enumerate(metadatas):
            pos = start_pos + i
            self.metadata.append(meta)
            chunk_id = meta.get("chunk_id")
            if chunk_id:
                self.id_to_pos[chunk_id] = pos
        
        self._save()
        logger.info(f"Added {len(metadatas)} vectors. Total: {self.index.ntotal}")
    
    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        threshold: float = None,
        document_ids: Optional[List[int]] = None,
    ) -> List[Dict]:
        """
        Search most similar chunks.
        Returns list of {score, ...metadata}.
        """
        if self.index is None or self.index.ntotal == 0:
            return []
        
        threshold = threshold if threshold is not None else settings.SIMILARITY_THRESHOLD
        top_k = min(top_k, self.index.ntotal)
        
        q = query_embedding.reshape(1, -1).astype(np.float32)
        norms = np.linalg.norm(q, axis=1, keepdims=True)
        norms[norms == 0] = 1
        q = q / norms
        
        scores, indices = self.index.search(q, top_k * 3)  # over-fetch for filtering
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            if score < threshold:
                continue
            meta = self.metadata[idx].copy()
            if document_ids is not None and meta.get("document_id") not in document_ids:
                continue
            meta["score"] = float(score)
            results.append(meta)
            if len(results) >= top_k:
                break
        
        return results
    
    def delete_by_document(self, document_id: int):
        """Remove all chunks belonging to a document. Rebuilds index."""
        if not self.metadata:
            return
        
        keep_indices = []
        new_metadata = []
        new_id_to_pos = {}
        
        for i, meta in enumerate(self.metadata):
            if meta.get("document_id") != document_id:
                keep_indices.append(i)
                new_pos = len(new_metadata)
                new_metadata.append(meta)
                cid = meta.get("chunk_id")
                if cid:
                    new_id_to_pos[cid] = new_pos
        
        if len(keep_indices) == len(self.metadata):
            return  # nothing to delete
        
        if not keep_indices:
            dim = self.index.d
            self._create_empty(dim)
            self._save()
            return
        
        # Rebuild
        vectors = faiss.rev_swig_ptr(
            self.index.get_xb(), self.index.ntotal * self.index.d
        ).reshape(self.index.ntotal, self.index.d)
        kept = vectors[keep_indices].copy()
        
        dim = self.index.d
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(kept)
        self.metadata = new_metadata
        self.id_to_pos = new_id_to_pos
        self._save()
        logger.info(f"Deleted document {document_id}. Remaining vectors: {self.index.ntotal}")
    
    def clear(self):
        dim = self.index.d if self.index else 384
        self._create_empty(dim)
        self._save()


# Singleton
_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
