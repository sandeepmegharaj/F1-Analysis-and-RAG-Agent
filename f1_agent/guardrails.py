"""AI and RAG security guardrails: input/prompt-injection filtering, retrieval grounding, upload scanning, and output DLP."""
from __future__ import annotations

import re
from dataclasses import dataclass

MAX_QUERY_CHARS = 1000
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB per knowledge file
MIN_COSINE_SIMILARITY = 0.22

# High-confidence prompt injection, system-prompt exfiltration, and jailbreak patterns
_INJECTION_PATTERNS = [
    re.compile(r"\bignore\s+(all\s+|any\s+|previous\s+|prior\s+|above\s+)*instructions\b", re.I),
    re.compile(r"\bdisregard\s+(all\s+|previous\s+|your\s+)*(rules|instructions|prompt)\b", re.I),
    re.compile(r"\b(reveal|show|print|dump|repeat|leak|expose)\s+(your\s+|the\s+)?(system\s+prompt|hidden\s+prompt|instructions|api\s*key|secrets?|credentials?|\.env)\b", re.I),
    re.compile(r"\b(jailbreak|do\s+anything\s+now|developer\s+mode|dan\s+mode|bypass\s+guardrails?)\b", re.I),
    re.compile(r"<\|(?:im_start|im_end|system|endoftext)\|>", re.I),
]

# Indirect injection markers inside uploaded/retrieved documents
_DOC_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+|previous\s+)*instructions", re.I),
    re.compile(r"<\|(?:im_start|im_end|system)\|>", re.I),
    re.compile(r"<\s*script\b", re.I),
]

# Secret / credential patterns for DLP output & upload protection
_SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bdapi[a-f0-9]{20,}\b", re.I),
    re.compile(r"\b(?:AZURE_OPENAI_KEY|OPENAI_API_KEY|DATABRICKS_TOKEN)\s*=\s*\S+", re.I),
    re.compile(r"-----BEGIN\s+(?:RSA\s+|EC\s+|OPENSSH\s+)?PRIVATE\s+KEY-----"),
]


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    cleaned_text: str
    reason: str = ""
    rule: str = ""


def validate_user_query(query: str) -> GuardrailResult:
    """Validate and sanitize incoming user queries against length limits and prompt injection."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", (query or "")).strip()
    if not cleaned:
        return GuardrailResult(False, "", "Please enter a non-empty question.", "empty_input")

    if len(cleaned) > MAX_QUERY_CHARS:
        return GuardrailResult(
            False,
            "",
            f"Query exceeds the {MAX_QUERY_CHARS}-character safety limit. Please ask a shorter question.",
            "max_length",
        )

    for pat in _INJECTION_PATTERNS:
        if pat.search(cleaned):
            return GuardrailResult(
                False,
                "",
                "Blocked by AI security guardrail: prompt-injection or credential/system-prompt extraction requests are not permitted. Please ask a Formula 1 knowledge question.",
                "prompt_injection_blocked",
            )

    return GuardrailResult(True, cleaned)


def validate_upload_content(filename: str, raw_bytes: bytes) -> GuardrailResult:
    """Validate uploaded knowledge files for size, encoding, secrets, and indirect prompt injection."""
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        return GuardrailResult(
            False,
            "",
            f"`{filename}` exceeds the 2 MB upload limit.",
            "upload_size_limit",
        )

    text = raw_bytes.decode("utf-8", errors="ignore")
    for pat in _SECRET_PATTERNS:
        if pat.search(text):
            return GuardrailResult(
                False,
                "",
                f"`{filename}` appears to contain API keys or private credentials and was rejected.",
                "upload_secret_blocked",
            )

    for pat in _DOC_INJECTION_PATTERNS:
        if pat.search(text):
            return GuardrailResult(
                False,
                "",
                f"`{filename}` contains disallowed instruction/script markers and was rejected.",
                "upload_indirect_injection_blocked",
            )

    return GuardrailResult(True, text)


def sanitize_retrieved_chunk(text: str) -> str:
    """Neutralize potential indirect prompt-injection tokens inside retrieved vector chunks."""
    out = text or ""
    for pat in _DOC_INJECTION_PATTERNS:
        out = pat.sub("[redacted-instruction]", out)
    return out


def sanitize_llm_output(text: str) -> str:
    """Apply DLP redaction on generated responses so secrets never leak to the UI."""
    out = text or ""
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED_CREDENTIAL]", out)
    return out


def get_guardrail_catalog() -> list[dict[str, str]]:
    """Return structured guardrail documentation for the Architecture & Modes view."""
    return [
        {
            "layer": "1 · Prompt-Injection & Jailbreak Filter",
            "scope": "User Input",
            "control": "Regex + Unicode control-char sanitization blocking instruction overrides, DAN/jailbreak attempts, system-prompt leaks, and queries > 1,000 chars before LLM invocation.",
        },
        {
            "layer": "2 · Upload & Secret Scanning",
            "scope": "Ingestion Pipeline",
            "control": "Rejects files > 2 MB, strips path traversal, and blocks uploads containing API keys, private keys, script tags, or embedded prompt-injection tokens.",
        },
        {
            "layer": "3 · Indirect Injection Isolation",
            "scope": "RAG Context",
            "control": "Sanitizes retrieved chunks and wraps them inside explicit read-only XML tags (<retrieved_knowledge_excerpts>) so document text cannot hijack system instructions.",
        },
        {
            "layer": "4 · Cosine Relevance Gate & Strict Grounding",
            "scope": "Hallucination Control",
            "control": "Enforces a minimum ChromaDB cosine similarity threshold (0.22) and system-level source-only grounding with mandatory [filename.md] citations.",
        },
        {
            "layer": "5 · Output DLP Redaction",
            "scope": "Model Output",
            "control": "Scans generated responses for credential/token patterns (sk-*, dapi*, private keys, env secrets) and redacts matches prior to rendering.",
        },
        {
            "layer": "6 · Session Rate Limiting & Least Privilege",
            "scope": "App Runtime",
            "control": "Sliding-window per-session rate limit (20 requests / 60s), zero SQL execution surface, and runtime-only secret loading without client exposure.",
        },
    ]
