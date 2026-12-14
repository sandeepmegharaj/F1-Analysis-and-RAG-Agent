"""Lightweight pure-Python BM25, Reciprocal Rank Fusion (RRF), and multi-signal reranking."""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "does",
        "for", "from", "how", "in", "is", "it", "list", "me", "of", "on", "or",
        "show", "tell", "the", "their", "them", "this", "to", "was", "what",
        "when", "where", "which", "who", "with", "work", "all", "every",
    }
)
RRF_K = 60


def normalize_text(text: str) -> str:
    """Fold accents (e.g., Montmeló -> montmelo, Hülkenberg -> hulkenberg) and lowercase."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    ascii_folded = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return ascii_folded.lower()


def tokenize(text: str) -> list[str]:
    """Tokenize text into normalized alphanumeric terms."""
    return _TOKEN_RE.findall(normalize_text(text))


class BM25Index:
    """Okapi BM25 lexical index over chunk records stored in ChromaDB."""

    def __init__(self, records: list[dict[str, Any]], k1: float = 1.5, b: float = 0.75):
        self.records = records
        self.k1 = k1
        self.b = b
        self.n_docs = len(records)
        self.doc_freqs: list[Counter[str]] = []
        self.doc_lens: list[int] = []
        df_counts: Counter[str] = Counter()

        for rec in records:
            tokens = tokenize(rec.get("text", ""))
            counts = Counter(tokens)
            self.doc_freqs.append(counts)
            self.doc_lens.append(len(tokens))
            for term in counts:
                df_counts[term] += 1

        self.avgdl = (sum(self.doc_lens) / self.n_docs) if self.n_docs else 0.0
        self.idf: dict[str, float] = {
            term: math.log(((self.n_docs - df + 0.5) / (df + 0.5)) + 1.0)
            for term, df in df_counts.items()
        }

    def search(self, query: str, top_k: int = 12) -> list[tuple[dict[str, Any], float]]:
        """Return top-k (record, bm25_score) pairs with positive lexical score."""
        if self.n_docs == 0 or self.avgdl == 0.0:
            return []

        q_terms = tokenize(query)
        if not q_terms:
            return []

        scored: list[tuple[dict[str, Any], float]] = []
        for idx, rec in enumerate(self.records):
            tf_map = self.doc_freqs[idx]
            dl = self.doc_lens[idx]
            score = 0.0
            for term in q_terms:
                tf = tf_map.get(term, 0)
                if tf == 0:
                    continue
                idf = self.idf.get(term, 0.0)
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                score += idf * ((tf * (self.k1 + 1.0)) / denom)
            if score > 0.0:
                scored.append((rec, score))

        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_k]


def hybrid_fuse_and_rerank(
    query: str,
    dense_hits: list[dict[str, Any]],
    bm25_hits: list[tuple[dict[str, Any], float]],
    *,
    top_k: int = 4,
    rrf_k: int = RRF_K,
) -> list[dict[str, Any]]:
    """Fuse dense cosine hits and BM25 lexical hits via RRF, then apply multi-signal reranking."""
    def _key(item: dict[str, Any]) -> tuple[str, int]:
        return (str(item.get("source", "unknown")), int(item.get("chunk_index", 0)))

    candidates: dict[tuple[str, int], dict[str, Any]] = {}
    rrf_scores: dict[tuple[str, int], float] = {}
    bm25_scores: dict[tuple[str, int], float] = {}

    for rank, hit in enumerate(dense_hits, start=1):
        k = _key(hit)
        candidates[k] = dict(hit)
        rrf_scores[k] = rrf_scores.get(k, 0.0) + (1.0 / (rrf_k + rank))

    for rank, (rec, score) in enumerate(bm25_hits, start=1):
        k = _key(rec)
        bm25_scores[k] = score
        rrf_scores[k] = rrf_scores.get(k, 0.0) + (1.0 / (rrf_k + rank))
        if k not in candidates:
            candidates[k] = {
                **rec,
                "cosine_similarity": 0.0,
                "cosine_distance": 1.0,
            }

    if not candidates:
        return []

    max_bm25 = max(bm25_scores.values(), default=0.0)
    raw_q_terms = [t for t in tokenize(query) if t not in _STOPWORDS]
    q_term_set = set(raw_q_terms) if raw_q_terms else set(tokenize(query))
    norm_phrase = " ".join(tokenize(query))

    fused: list[dict[str, Any]] = []
    for k, item in candidates.items():
        dense_sim = float(item.get("cosine_similarity", 0.0))
        bm25_raw = bm25_scores.get(k, 0.0)
        bm25_norm = (bm25_raw / max_bm25) if max_bm25 > 0.0 else 0.0
        rrf_val = rrf_scores.get(k, 0.0)

        header_text = " ".join(
            part for part in (item.get("title", ""), item.get("section", ""), item.get("subsection", "")) if part
        )
        header_tokens = set(tokenize(header_text))
        body_norm = " ".join(tokenize(item.get("text", "")))

        if q_term_set:
            header_overlap = len(q_term_set & header_tokens) / len(q_term_set)
            term_coverage = len(q_term_set & set(body_norm.split())) / len(q_term_set)
        else:
            header_overlap = 0.0
            term_coverage = 0.0

        phrase_bonus = 0.25 if (len(raw_q_terms) >= 2 and norm_phrase and norm_phrase in body_norm) else 0.0
        header_boost = min(1.0, 0.55 * header_overlap + 0.25 * term_coverage + phrase_bonus)

        rerank_score = 0.50 * dense_sim + 0.30 * bm25_norm + 0.20 * header_boost

        fused.append(
            {
                **item,
                "bm25_score": round(bm25_raw, 4),
                "rrf_score": round(rrf_val, 5),
                "rerank_score": round(rerank_score, 4),
                "retrieval_mode": "hybrid_rrf_rerank",
            }
        )

    fused.sort(
        key=lambda x: (x["rerank_score"], x["rrf_score"], x.get("cosine_similarity", 0.0)),
        reverse=True,
    )
    return fused[: int(top_k)]
