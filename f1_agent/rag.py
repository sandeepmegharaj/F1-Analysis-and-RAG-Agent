"""Persistent ChromaDB vector retrieval with Markdown chunking, embeddings, and cosine similarity."""
from __future__ import annotations

import functools
import hashlib
import json
import shutil
import threading
from pathlib import Path
from typing import Any

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from .config import (
    ROOT,
    chroma_collection,
    chroma_dir,
    rag_chunk_overlap,
    rag_chunk_size,
    rag_chunking_strategy,
    secret,
)

KB = ROOT / "knowledge_base"
DISTANCE_SPACE = "cosine"
_STORE_CACHE: dict[str, Chroma] = {}
_RAG_LOCK = threading.RLock()


class LocalChromaEmbeddings(Embeddings):
    """Local ONNX MiniLM-L6-v2 embeddings provided by ChromaDB (384 dimensions)."""

    def __init__(self):
        self._fn = None

    def _get_fn(self):
        if self._fn is None:
            import chromadb.utils.embedding_functions as ef

            self._fn = ef.DefaultEmbeddingFunction()
        return self._fn

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        res = self._get_fn()(texts)
        return [[float(v) for v in row] for row in res]

    def embed_query(self, text: str) -> list[float]:
        res = self._get_fn()([text])
        return [float(v) for v in res[0]]


@functools.lru_cache(maxsize=1)
def _resolve_embeddings() -> tuple[Embeddings, str, int]:
    """Resolve and cache the active embedding provider, name, and vector dimension."""
    azure_key = secret("AZURE_OPENAI_KEY", "azure_openai")
    azure_endpoint = secret("AZURE_OPENAI_ENDPOINT", "azure_openai")
    azure_deployment = secret("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "azure_openai")
    if azure_key and azure_endpoint and azure_deployment:
        from langchain_openai import AzureOpenAIEmbeddings

        api_ver = secret("AZURE_OPENAI_API_VERSION", "azure_openai", default="2024-02-15-preview")
        try:
            emb = AzureOpenAIEmbeddings(
                azure_endpoint=azure_endpoint,
                api_key=azure_key,
                azure_deployment=azure_deployment,
                api_version=api_ver,
            )
            vec = emb.embed_query("test")
            return emb, f"Azure OpenAI ({azure_deployment})", len(vec)
        except Exception:
            pass

    openai_key = secret("OPENAI_API_KEY", "openai", "api_key")
    # Only try standard OpenAIEmbeddings when the key is distinct from an Azure key.
    if openai_key and openai_key != azure_key and openai_key.startswith("sk-"):
        from langchain_openai import OpenAIEmbeddings

        model_name = secret("OPENAI_EMBEDDING_MODEL", "openai", "embedding_model", "text-embedding-3-small")
        try:
            emb = OpenAIEmbeddings(model=model_name, api_key=openai_key)
            vec = emb.embed_query("test")
            return emb, f"OpenAI ({model_name})", len(vec)
        except Exception:
            pass

    emb = LocalChromaEmbeddings()
    return emb, "Local Chroma ONNX (all-MiniLM-L6-v2)", 384


def embeddings() -> Embeddings:
    return _resolve_embeddings()[0]


def embedding_info() -> dict[str, Any]:
    _, name, dim = _resolve_embeddings()
    return {"model": name, "dimension": dim}


def load_source_docs() -> list[Document]:
    """Load all .md/.txt files from knowledge_base/, excluding README.md instructions."""
    docs: list[Document] = []
    if not KB.exists():
        return docs
    for p in sorted(KB.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in {".md", ".txt"}:
            continue
        rel = p.relative_to(KB).as_posix()
        if rel.lower() == "readme.md":
            continue
        text = p.read_text(encoding="utf-8", errors="ignore").strip()
        if text:
            docs.append(Document(page_content=text, metadata={"source": rel}))
    return docs


def _split(docs: list[Document]) -> list[Document]:
    """Split documents into contextualized chunks preserving Markdown heading hierarchy."""
    strategy = rag_chunking_strategy()
    chunk_size = rag_chunk_size()
    chunk_overlap = rag_chunk_overlap()

    if strategy == "semantic":
        try:
            from langchain_experimental.text_splitter import SemanticChunker

            chunks = SemanticChunker(embeddings(), breakpoint_threshold_type="percentile").split_documents(docs)
            for idx, c in enumerate(chunks):
                c.metadata["chunk_index"] = idx
                c.metadata["char_count"] = len(c.page_content)
            return chunks
        except Exception as e:
            raise RuntimeError(
                "Semantic chunking failed. Check embedding access/dependencies, or use markdown_recursive chunking."
            ) from e

    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "title"), ("##", "section"), ("###", "subsection")],
        strip_headers=False,
    )
    rec_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
    )

    all_chunks: list[Document] = []
    for doc in docs:
        source = doc.metadata.get("source", "unknown")
        if source.lower().endswith(".md"):
            header_docs = md_splitter.split_text(doc.page_content)
            for hdoc in header_docs:
                hdoc.metadata["source"] = source
                sub_chunks = rec_splitter.split_documents([hdoc])
                for sc in sub_chunks:
                    title = sc.metadata.get("title", "")
                    section = sc.metadata.get("section", "")
                    subsection = sc.metadata.get("subsection", "")
                    breadcrumb = " > ".join(part for part in (title, section, subsection) if part)
                    body = sc.page_content.strip()
                    # Ensure sub-chunks carry parent heading context even after a mid-section split.
                    if breadcrumb and not body.startswith("#"):
                        body = f"[{breadcrumb}]\n{body}"
                    sc.page_content = body
                    all_chunks.append(sc)
        else:
            for sc in rec_splitter.split_documents([doc]):
                all_chunks.append(sc)

    for idx, chunk in enumerate(all_chunks):
        chunk.metadata["chunk_index"] = idx
        chunk.metadata["char_count"] = len(chunk.page_content)
    return all_chunks


def _effective_strategy() -> str:
    raw = rag_chunking_strategy()
    return "semantic" if raw == "semantic" else "markdown_recursive"


def _compute_fingerprint(docs: list[Document]) -> str:
    h = hashlib.sha256()
    info = embedding_info()
    h.update(f"{DISTANCE_SPACE}|{_effective_strategy()}|{rag_chunk_size()}|{rag_chunk_overlap()}|{info['model']}".encode())
    for d in docs:
        h.update(d.metadata.get("source", "").encode("utf-8"))
        h.update(d.page_content.encode("utf-8"))
    return h.hexdigest()


def _meta_path() -> Path:
    return chroma_dir() / ".index_meta.json"


def _read_meta() -> dict[str, Any]:
    p = _meta_path()
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def build_index() -> dict[str, Any]:
    """Chunk knowledge files, generate embeddings, and persist a cosine-similarity ChromaDB index."""
    with _RAG_LOCK:
        docs = load_source_docs()
        if not docs:
            raise RuntimeError(f"No .md/.txt knowledge files found in {KB}.")
        chunks = _split(docs)
        if not chunks:
            raise RuntimeError("Chunking produced no documents.")

        db_path = chroma_dir()
        collection_name = chroma_collection()
        emb = embeddings()
        emb_info = embedding_info()
        fingerprint = _compute_fingerprint(docs)

        _STORE_CACHE.clear()
        db_path.mkdir(parents=True, exist_ok=True)

        # Delete existing collection (and rebuild cleanly with cosine distance space).
        try:
            client = chromadb.PersistentClient(path=str(db_path))
            existing = [c.name for c in client.list_collections()]
            if collection_name in existing:
                client.delete_collection(name=collection_name)
        except Exception:
            # If ChromaDB state was corrupted or locked on an old layout, reset cleanly.
            for child in db_path.iterdir():
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                elif child.name != ".index_meta.json":
                    child.unlink(missing_ok=True)

        store = Chroma.from_documents(
            documents=chunks,
            embedding=emb,
            collection_name=collection_name,
            persist_directory=str(db_path),
            collection_metadata={"hnsw:space": DISTANCE_SPACE},
        )
        _STORE_CACHE[collection_name] = store

        source_summary: dict[str, int] = {}
        for ch in chunks:
            src = ch.metadata.get("source", "unknown")
            source_summary[src] = source_summary.get(src, 0) + 1

        summary = {
            "sources": len(docs),
            "chunks": len(chunks),
            "path": str(db_path),
            "collection": collection_name,
            "strategy": _effective_strategy(),
            "chunk_size": rag_chunk_size(),
            "chunk_overlap": rag_chunk_overlap(),
            "distance_metric": DISTANCE_SPACE,
            "embedding_model": emb_info["model"],
            "embedding_dimension": emb_info["dimension"],
            "source_files": source_summary,
            "fingerprint": fingerprint,
        }
        _meta_path().write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary


def _needs_rebuild(db_path: Path, collection_name: str, docs: list[Document]) -> bool:
    if not db_path.exists() or not any(db_path.iterdir()):
        return True
    try:
        client = chromadb.PersistentClient(path=str(db_path))
        col = client.get_collection(name=collection_name)
        meta = col.metadata or {}
        if meta.get("hnsw:space") != DISTANCE_SPACE:
            return True
        if col.count() == 0:
            return True
    except Exception:
        return True

    saved = _read_meta()
    if not saved or saved.get("fingerprint") != _compute_fingerprint(docs):
        return True
    return False


def get_store() -> Chroma:
    """Return the persistent ChromaDB store, ensuring cosine similarity and fresh index state."""
    with _RAG_LOCK:
        db_path = chroma_dir()
        collection_name = chroma_collection()
        docs = load_source_docs()

        if _needs_rebuild(db_path, collection_name, docs):
            build_index()

        if collection_name not in _STORE_CACHE:
            _STORE_CACHE[collection_name] = Chroma(
                collection_name=collection_name,
                embedding_function=embeddings(),
                persist_directory=str(db_path),
                collection_metadata={"hnsw:space": DISTANCE_SPACE},
            )
        return _STORE_CACHE[collection_name]


def retrieve(query: str, k: int = 5) -> list[dict[str, Any]]:
    """Retrieve top-k chunks ranked by ChromaDB cosine similarity."""
    store = get_store()
    results = store.similarity_search_with_score(query, k=int(k))
    hits: list[dict[str, Any]] = []
    for doc, distance in results:
        dist = float(distance)
        cosine_sim = round(max(0.0, min(1.0, 1.0 - dist)), 4)
        hits.append(
            {
                "text": doc.page_content,
                "source": doc.metadata.get("source", "unknown"),
                "title": doc.metadata.get("title", ""),
                "section": doc.metadata.get("section", ""),
                "subsection": doc.metadata.get("subsection", ""),
                "chunk_index": doc.metadata.get("chunk_index", 0),
                "cosine_similarity": cosine_sim,
                "cosine_distance": round(dist, 4),
            }
        )
    return hits


def list_indexed_sources() -> list[dict[str, Any]]:
    """List every source document currently stored in ChromaDB with its sections and chunk counts."""
    store = get_store()
    data = store._collection.get(include=["metadatas"])
    by_source: dict[str, dict[str, Any]] = {}
    for meta in data.get("metadatas") or []:
        src = meta.get("source", "unknown")
        entry = by_source.setdefault(
            src,
            {"source": src, "chunks": 0, "title": meta.get("title", ""), "sections": []},
        )
        entry["chunks"] += 1
        sec = meta.get("section")
        if sec and sec not in entry["sections"]:
            entry["sections"].append(sec)
    return [by_source[k] for k in sorted(by_source)]


def get_source_chunks(source: str) -> list[dict[str, Any]]:
    """Return all ordered chunks for a specific indexed file from ChromaDB."""
    store = get_store()
    data = store._collection.get(where={"source": source}, include=["documents", "metadatas"])
    items: list[dict[str, Any]] = []
    for text, meta in zip(data.get("documents") or [], data.get("metadatas") or []):
        items.append(
            {
                "text": text,
                "source": meta.get("source", source),
                "title": meta.get("title", ""),
                "section": meta.get("section", ""),
                "chunk_index": int(meta.get("chunk_index", 0)),
            }
        )
    items.sort(key=lambda x: x["chunk_index"])
    return items


def get_rag_stats() -> dict[str, Any]:
    """Return live vector database status and configuration metadata."""
    store = get_store()
    col = store._collection
    meta = _read_meta()
    emb = embedding_info()
    return {
        "collection": col.name,
        "chunks": col.count(),
        "sources": meta.get("sources", len(load_source_docs())),
        "distance_metric": (col.metadata or {}).get("hnsw:space", "unknown"),
        "strategy": meta.get("strategy", _effective_strategy()),
        "chunk_size": meta.get("chunk_size", rag_chunk_size()),
        "chunk_overlap": meta.get("chunk_overlap", rag_chunk_overlap()),
        "embedding_model": emb["model"],
        "embedding_dimension": emb["dimension"],
        "source_files": meta.get("source_files", {}),
    }
