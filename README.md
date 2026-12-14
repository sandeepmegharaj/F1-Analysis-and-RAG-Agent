# Apex Agent: Formula 1 RAG & Telemetry Hub

Formula 1 AI assistant built on a strict, security-guarded Retrieval-Augmented Generation (RAG) architecture over curated F1 knowledge files.

- Live Application: https://f1agent.streamlit.app/
- GitHub Repository: https://github.com/sandeepmegharaj/F1-Analysis-and-RAG-Agent

---

## Architecture

### Transition: Naive RAG → Modern Hybrid RAG

![Naive RAG](docs/images/naive_rag.png)

![Modern Hybrid RAG with Rerank](docs/images/advanced_rag_rerank.png)

### System Architecture

![Formula 1 AI Data Engineering & Intelligent Q&A System](docs/images/f1_system_architecture.png)

### RAG Pipeline
1. **Knowledge Ingestion (`knowledge_base/`)**: Loads F1 Markdown and text documents (`f1_2024_season_and_regulations.md`, `f1_circuits_and_countries.md`, `f1_records_and_history.md`, `project_architecture.md`).
2. **Markdown-Aware Chunking**: Splits documents by Markdown headers (`#`, `##`, `###`) and recursive character spans (`chunk_size=900`, `overlap=120`), preserving heading context in every chunk.
3. **Dense Embeddings**: Generates 384-dim semantic vectors using local Chroma ONNX (`all-MiniLM-L6-v2`) or configured OpenAI / Azure OpenAI embedding deployments.
4. **Vector Database (ChromaDB + Cosine Similarity)**: Stores vectors in persistent ChromaDB explicitly configured with `hnsw:space="cosine"`.
5. **Streaming Grounded RAG Agent (`f1_agent/agent.py`)**: Performs fast cosine retrieval + automatic full-file expansion for exhaustive lists, and streams grounded responses via `st.write_stream` with `[filename.md]` citations.
6. **Interactive F1 Broadcast UI (`app.py`, `f1_agent/intro.py`, `f1_agent/race_track.py`)**: Features an F1-to-Apex Agent opening intro, photorealistic night-race hero header, clickable FIA Live Circuit tracker (Yas Marina, Silverstone, Monza), and example prompt cards.

### AI & RAG Security Guardrails (`f1_agent/guardrails.py`)
- **Prompt-Injection & Jailbreak Filter**: Blocks instruction overrides, DAN/jailbreak phrases, system-prompt extraction, and oversized queries (`>1,000` chars).
- **Upload & Secret Scanning**: Enforces 2 MB upload limit, strips path traversal, and rejects uploads containing API keys, private keys, script tags, or embedded injection markers.
- **Indirect Injection Isolation**: Neutralizes instruction markers inside retrieved chunks and wraps excerpts inside read-only `<retrieved_knowledge_excerpts>` delimiters.
- **Cosine Relevance Gate & Grounding**: Blocks off-topic hallucination below a `0.22` cosine similarity threshold and enforces inline `[filename.md]` citations.
- **Output DLP Redaction**: Redacts credential/token patterns before rendering responses.
- **Session Rate Limiting**: Enforces a sliding-window limit (20 requests / 60 seconds) per session.

---

## Quick Setup & Run

```bash
git clone https://github.com/sandeepmegharaj/F1-Analysis-and-RAG-Agent.git
cd F1-Analysis-and-RAG-Agent
python -m venv .venv
source .venv/bin/activate  # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Add `AZURE_OPENAI_KEY` / `AZURE_OPENAI_ENDPOINT` (or `OPENAI_API_KEY`) to `.env` or `.streamlit/secrets.toml`.
Missing or stale ChromaDB vector indices are automatically built with cosine similarity on first launch.
