"""Configuration helpers for the F1 RAG assistant. Secrets are read at runtime."""
from __future__ import annotations
import os
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]


def secret(name: str, section: str | None = None, key: str | None = None, default=None):
    val = os.getenv(name)
    if val:
        return val
    try:
        if section and section in st.secrets:
            sec = st.secrets[section]
            if key and key in sec:
                return sec[key]
            if key and key.lower() in sec:
                return sec[key.lower()]
            if name.lower() in sec:
                return sec[name.lower()]
            if name in sec:
                return sec[name]
        if name in st.secrets:
            return st.secrets[name]
        if name.lower() in st.secrets:
            return st.secrets[name.lower()]
    except Exception:
        pass
    return default


def rag_chunking_strategy() -> str:
    return (secret("CHUNKING_STRATEGY", "rag", "chunking_strategy", "markdown_recursive") or "markdown_recursive").lower()


def rag_chunk_size() -> int:
    return int(secret("CHUNK_SIZE", "rag", "chunk_size", 900))


def rag_chunk_overlap() -> int:
    return int(secret("CHUNK_OVERLAP", "rag", "chunk_overlap", 120))


def chroma_dir() -> Path:
    return Path(secret("CHROMA_DIR", "rag", "chroma_dir", str(ROOT / "chroma_db")))


def chroma_collection() -> str:
    return str(secret("CHROMA_COLLECTION", "rag", "chroma_collection", "f1_knowledge"))
