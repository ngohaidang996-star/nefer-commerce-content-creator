"""Chroma Vector RAG Store — 500–800 token chunking, top 4–5 retrieval, citation tracking.

Security: Retrieved document content is strictly treated as untrusted DATA, never instructions.
Prompt-injection patterns are sanitized before returning snippets to downstream nodes.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from services.reconciliation.reconciler import sanitize_retrieved_text
from src.config import CONFIG

COLLECTION_NAME = "nefer_knowledge_docs"
EMBED_DIM = 128


def _local_embed_texts(texts: list[str]) -> list[list[float]]:
    """Deterministic local L2-normalized hashing embeddings for Chroma (zero cloud calls, no tokenizers crash)."""
    import math
    import re

    vectors: list[list[float]] = []
    for text in texts:
        vec = [0.0] * EMBED_DIM
        tokens = re.findall(r"[0-9a-zA-ZÀ-ỹ_]+", (text or "").lower())
        for tok in tokens:
            idx = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:8], 16) % EMBED_DIM
            vec[idx] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        vectors.append([v / norm for v in vec])
    return vectors


def _chunk_text(text: str, chunk_size: int | None = None, overlap: int | None = None) -> list[str]:
    size = chunk_size or CONFIG.rag_chunk_size_chars
    ov = overlap or CONFIG.rag_chunk_overlap_chars
    clean = " ".join((text or "").split())
    if not clean:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + size)
        if end < len(clean):
            # break nicely at space boundary
            sp = clean.rfind(" ", start, end)
            if sp > start + size // 2:
                end = sp
        piece = clean[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(clean):
            break
        start = max(end - ov, start + 1)
    return chunks


class ChromaRAGStore:
    """Lazy-initialized persistent Chroma store with graceful in-memory fallback."""

    def __init__(self, persist_dir: Path | None = None) -> None:
        self.persist_dir = Path(persist_dir or CONFIG.chroma_persist_dir)
        self._client = None
        self._collection = None
        self._fallback_docs: list[dict[str, Any]] = []

    def _ensure_collection(self) -> Any:
        if self._collection is not None:
            return self._collection
        try:
            import chromadb

            self.persist_dir.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(self.persist_dir))
            self._collection = self._client.get_or_create_collection(name=COLLECTION_NAME)
            return self._collection
        except Exception:
            return None

    def index_document(self, *, source: str, title: str, content: str) -> int:
        chunks = _chunk_text(content)
        if not chunks:
            return 0
        col = self._ensure_collection()
        ids, docs, metas = [], [], []
        for idx, ch in enumerate(chunks):
            safe_text, flagged = sanitize_retrieved_text(ch)
            doc_id = hashlib.sha256(f"{source}:{idx}:{safe_text[:64]}".encode("utf-8")).hexdigest()[:24]
            ids.append(doc_id)
            docs.append(safe_text)
            metas.append({
                "source": source,
                "title": title,
                "chunk_index": idx,
                "injection_sanitized": bool(flagged),
            })
        if col is not None:
            col.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=_local_embed_texts(docs))
        else:
            for doc_id, doc, meta in zip(ids, docs, metas):
                self._fallback_docs.append({"id": doc_id, "text": doc, "metadata": meta})
        return len(chunks)

    def seed_workspace_docs(self, root_dir: Path | None = None) -> dict[str, Any]:
        """Index project reference docs (.md / .docx) safely if present."""
        root = Path(root_dir or CONFIG.checkpoint_db_path.parent.parent)
        indexed = 0
        files_used: list[str] = []

        # Key markdown knowledge docs
        for name in ("PRODUCT_STRATEGY.md", "AGENT_ARCHITECTURE.md", "DATA_CONTRACT.md", "BUSINESS_RULES_REPORT.md"):
            p = root / name
            if p.exists():
                indexed += self.index_document(
                    source=f"file://{p.name}",
                    title=p.stem,
                    content=p.read_text(encoding="utf-8", errors="ignore"),
                )
                files_used.append(p.name)

        # Reference DOCX handbooks if python-docx available
        try:
            import docx

            for name in ("04-Content-Creator.docx", "Tổng-quan-dự-án.docx"):
                p = root / name
                if p.exists():
                    d = docx.Document(str(p))
                    full_txt = "\n".join(par.text for par in d.paragraphs if par.text.strip())
                    indexed += self.index_document(source=f"file://{p.name}", title=p.stem, content=full_txt)
                    files_used.append(p.name)
        except Exception:
            pass

        return {"files": files_used, "chunks_indexed": indexed, "backend": "chroma" if self._collection is not None else "fallback"}

    def retrieve(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        k = top_k or CONFIG.rag_top_k
        q = (query or "").strip()
        if not q:
            return []
        col = self._ensure_collection()
        if col is not None and col.count() > 0:
            res = col.query(query_embeddings=_local_embed_texts([q]), n_results=min(k, col.count()))
            docs = (res.get("documents") or [[]])[0]
            metas = (res.get("metadatas") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]
            out: list[dict[str, Any]] = []
            for doc, meta, dist in zip(docs, metas, dists):
                safe_text, flagged = sanitize_retrieved_text(str(doc))
                out.append({
                    "source": (meta or {}).get("source", "unknown"),
                    "title": (meta or {}).get("title", ""),
                    "chunk_index": (meta or {}).get("chunk_index", 0),
                    "snippet": safe_text,
                    "distance": round(float(dist), 4) if dist is not None else None,
                    "injection_sanitized": bool(flagged or (meta or {}).get("injection_sanitized")),
                })
            return out

        # Honest keyword fallback if Chroma has no vectors / unavailable
        q_tokens = set(q.lower().split())
        scored: list[tuple[int, dict[str, Any]]] = []
        for item in self._fallback_docs:
            t_low = item["text"].lower()
            score = sum(1 for tok in q_tokens if tok in t_low)
            if score > 0:
                scored.append((score, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "source": x[1]["metadata"]["source"],
                "title": x[1]["metadata"]["title"],
                "chunk_index": x[1]["metadata"]["chunk_index"],
                "snippet": x[1]["text"],
                "distance": None,
                "injection_sanitized": bool(x[1]["metadata"].get("injection_sanitized")),
            }
            for x in scored[:k]
        ]


RAG_STORE = ChromaRAGStore()
