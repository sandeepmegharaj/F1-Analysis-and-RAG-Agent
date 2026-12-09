from __future__ import annotations

import base64
import os
from pathlib import Path
import threading
import time
import streamlit as st
from dotenv import load_dotenv

from f1_agent.guardrails import (
    get_guardrail_catalog,
    sanitize_llm_output,
    validate_upload_content,
)
from f1_agent.intro import render_intro_splash
from f1_agent.race_track import render_f1_race_track

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")
KB = ROOT / "knowledge_base"
KB.mkdir(exist_ok=True)
HERO_IMAGE = ROOT / "assets" / "f1_hero.jpg"

st.set_page_config(
    page_title="Apex Agent | Formula 1 Intelligence",
    page_icon="🏁",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_hero_data_uri(path_str: str) -> str:
    p = Path(path_str)
    if not p.exists():
        return ""
    encoded = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


HERO_DATA_URI = load_hero_data_uri(str(HERO_IMAGE))
HERO_BG_RULE = (
    f"linear-gradient(90deg, rgba(8,10,15,.94) 0%, rgba(8,10,15,.82) 44%, rgba(8,10,15,.36) 100%), url('{HERO_DATA_URI}') right center / cover no-repeat"
    if HERO_DATA_URI
    else "radial-gradient(ellipse at 90% 0%, rgba(225,6,0,.18), transparent 45%), linear-gradient(135deg, #121722 0%, #090c12 100%)"
)

CSS = f"""
<style>
:root{{
  --bg:#080a0f;
  --panel:#10141e;
  --line:#212838;
  --muted:#94a3b8;
  --text:#f1f5f9;
  --f1red:#e10600;
}}
html,body,[data-testid="stAppViewContainer"]{{
  background:var(--bg);
  color:var(--text);
  font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
}}
[data-testid="stHeader"]{{background:transparent}}
[data-testid="stMainBlockContainer"]{{max-width:1260px;padding:1.25rem 1.8rem 4.8rem}}
[data-testid="stSidebar"]{{background:#0b0e16;border-right:1px solid var(--line)}}
[data-testid="stSidebar"]>div{{padding-top:1.1rem}}
.stMarkdown h1,.stMarkdown h2,.stMarkdown h3{{letter-spacing:-.03em;color:#f8fafc}}
.stMarkdown p,.stMarkdown li{{color:#cbd5e1;line-height:1.65}}

.f1-editorial-hero{{
  position:relative;
  min-height:152px;
  display:flex;
  flex-direction:column;
  justify-content:center;
  padding:1.35rem 1.65rem;
  border:1px solid #242c3d;
  border-left:4px solid var(--f1red);
  border-radius:14px;
  background:{HERO_BG_RULE};
  margin:0 0 .9rem;
  box-shadow:0 16px 36px rgba(0,0,0,.42);
}}
.f1-kicker{{
  font-size:.69rem;
  letter-spacing:.2em;
  text-transform:uppercase;
  color:#f8fafc;
  font-weight:700;
  opacity:.85;
}}
.f1-kicker span{{color:var(--f1red);margin-right:.4rem}}
.f1-editorial-hero h1{{
  font:800 clamp(1.65rem,3.2vw,2.35rem) Inter,ui-sans-serif,system-ui,sans-serif;
  letter-spacing:-.04em;
  margin:.28rem 0 .35rem;
  color:#ffffff;
}}
.f1-editorial-hero p{{
  color:#d3dce8;
  margin:0;
  max-width:600px;
  font-size:.93rem;
  line-height:1.5;
}}

.node{{
  border:1px solid #262f42;
  background:#101521;
  border-radius:11px;
  padding:.85rem .95rem;
  margin:.25rem 0;
  text-align:center;
}}
.node strong{{color:#f8fafc}}
.arrow{{text-align:center;color:#64748b;font-size:1.1rem;line-height:1.2}}
.small{{color:#94a3b8;font-size:.82rem}}
.brand{{font:900 1.25rem Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:.04em;color:#f8fafc}}
.brand span{{color:var(--f1red)}}
.sidebar-sub{{font-size:.7rem;letter-spacing:.16em;color:#8290a6;margin-top:.15rem;text-transform:uppercase}}
.status-pill{{
  display:inline-flex;
  align-items:center;
  gap:.45rem;
  border:1px solid #242c3d;
  background:#111622;
  padding:.35rem .7rem;
  border-radius:999px;
  color:#cbd5e1;
  font-size:.76rem;
}}
.dot{{height:7px;width:7px;border-radius:50%;background:#10b981;display:inline-block}}

[data-testid="stChatMessage"]{{
  background:#0f1420;
  border:1px solid #21293a;
  border-radius:12px;
  padding:.75rem 1rem;
  box-shadow:0 4px 16px rgba(0,0,0,.22);
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){{
  border-left:3px solid var(--f1red);
  background:#111623;
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]){{
  border-left:3px solid #64748b;
}}
[data-testid="stChatInput"]{{
  background:#0e131e;
  border:1px solid #2d374c;
  border-radius:14px;
}}
[data-testid="stChatInput"]:focus-within{{
  border-color:var(--f1red);
  box-shadow:0 0 0 2px rgba(225,6,0,.22);
}}

@media(max-width:700px){{
  [data-testid="stMainBlockContainer"]{{padding:1rem .8rem 4rem}}
  .f1-editorial-hero{{padding:1.1rem;min-height:130px}}
}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

EXAMPLE_QUESTIONS = [
    {
        "category": "2024 Teams & Drivers",
        "question": "Who are all the teams, drivers, and powertrains in the 2024 F1 season?",
    },
    {
        "category": "Points & Regulations",
        "question": "How do Grand Prix points, Fastest Lap bonus, and Sprint Race points work?",
    },
    {
        "category": "2024 Calendar",
        "question": "Which 21 countries and circuits host the 2024 Formula 1 Grand Prix races?",
    },
    {
        "category": "Circuit Classification",
        "question": "Which F1 tracks are permanent classic circuits versus street and hybrid circuits?",
    },
    {
        "category": "All-Time Records",
        "question": "Who holds the all-time F1 records for career points, wins, poles, and championships?",
    },
    {
        "category": "Constructors' Titles",
        "question": "Which Formula 1 constructors have won the most World Constructors' Championships?",
    },
]


@st.cache_resource
def ensure_rag_ready() -> dict:
    """Initialize and cache the RAG knowledge index."""
    from f1_agent.rag import get_rag_stats

    return get_rag_stats()


@st.cache_resource
def start_background_rag_warmup() -> bool:
    """Warm ChromaDB + embeddings silently in a background thread after UI paint."""
    def _warm() -> None:
        try:
            from f1_agent.rag import get_store

            get_store()
        except Exception:
            pass

    threading.Thread(target=_warm, daemon=True, name="rag-warmup").start()
    return True


def count_local_dossiers() -> int:
    if not KB.exists():
        return 0
    return sum(
        1
        for p in KB.rglob("*")
        if p.is_file()
        and p.suffix.lower() in {".md", ".txt"}
        and p.relative_to(KB).as_posix().lower() != "readme.md"
    )


def has_llm_credentials_fast() -> bool:
    if os.getenv("AZURE_OPENAI_KEY") and os.getenv("AZURE_OPENAI_ENDPOINT"):
        return True
    if os.getenv("OPENAI_API_KEY"):
        return True
    try:
        az = st.secrets.get("azure_openai", {})
        if az.get("api_key") and az.get("endpoint"):
            return True
        oa = st.secrets.get("openai", {})
        if oa.get("api_key") or st.secrets.get("OPENAI_API_KEY") or st.secrets.get("AZURE_OPENAI_KEY"):
            return True
    except Exception:
        pass
    return False


def render_hero(kicker: str, title: str, subtitle: str, use_photo: bool = True) -> None:
    if use_photo:
        st.markdown(
            f'<section class="f1-editorial-hero"><div class="f1-kicker"><span>●</span>{kicker}</div><h1>{title}</h1><p>{subtitle}</p></section>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<section class="f1-editorial-hero" style="background:linear-gradient(135deg,#121824,#0a0d14);min-height:118px;"><div class="f1-kicker"><span>●</span>{kicker}</div><h1>{title}</h1><p>{subtitle}</p></section>',
            unsafe_allow_html=True,
        )


def render_retrieval_details(sources: list[dict], tool_calls: list[dict]) -> None:
    if not sources and not tool_calls:
        return
    if tool_calls:
        tools_used = ", ".join(f"`{t['tool']}`" for t in tool_calls)
        st.caption(f"Agent retrieval tools: {tools_used}")
    for idx, hit in enumerate(sources, start=1):
        sim = hit.get("cosine_similarity")
        sim_label = f"cosine similarity `{sim:.3f}`" if isinstance(sim, (int, float)) else "full-file chunk"
        sec = hit.get("section") or hit.get("title") or "Document body"
        st.markdown(f"**{idx}. `{hit.get('source', 'unknown')}`** · {sec} · {sim_label}")
        snippet = (hit.get("text") or "").strip()
        st.caption(snippet[:320] + ("…" if len(snippet) > 320 else ""))


def render_example_questions(compact: bool = False) -> None:
    if not compact:
        with st.container(border=True):
            st.subheader("Ask about Formula 1", icon=":material/forum:")
            st.caption("Select an example prompt below, click a driver on the live circuit above, or enter your own question.")
            cols = st.columns(2)
            for idx, item in enumerate(EXAMPLE_QUESTIONS):
                with cols[idx % 2]:
                    if st.button(
                        item["question"],
                        key=f"example_q_{idx}",
                        icon=":material/arrow_forward:",
                        width="stretch",
                        help=item["category"],
                    ):
                        st.session_state.pending_prompt = item["question"]
                        st.rerun()
    else:
        with st.expander("Example Formula 1 questions", icon=":material/lightbulb:"):
            cols = st.columns(2)
            for idx, item in enumerate(EXAMPLE_QUESTIONS):
                with cols[idx % 2]:
                    if st.button(
                        item["question"],
                        key=f"compact_example_q_{idx}",
                        icon=":material/arrow_forward:",
                        width="stretch",
                    ):
                        st.session_state.pending_prompt = item["question"]
                        st.rerun()


st.session_state.setdefault("messages", [])
st.session_state.setdefault("intro_token", "initial_v1")
st.session_state.setdefault(
    "track_telemetry",
    {
        "radio_message": "Live circuit telemetry synced. Click any driver on the timing tower or track to ask Apex Agent.",
        "pulse_burst": None,
    },
)
st.session_state.setdefault("last_track_trigger_id", None)
st.session_state.setdefault("request_timestamps", [])

RATE_LIMIT_MAX = 20
RATE_LIMIT_WINDOW_SEC = 60.0


def check_session_rate_limit() -> bool:
    """Allow up to RATE_LIMIT_MAX queries per sliding 60-second window per session."""
    now = time.monotonic()
    recent = [t for t in st.session_state.request_timestamps if (now - t) < RATE_LIMIT_WINDOW_SEC]
    if len(recent) >= RATE_LIMIT_MAX:
        st.session_state.request_timestamps = recent
        return False
    recent.append(now)
    st.session_state.request_timestamps = recent
    return True

# Intro sequence: F1 racing mark -> Apex Agent -> smooth reveal of main RAG chat surface
render_intro_splash(token=st.session_state.intro_token)

# Clean, realistic Formula 1 left sidebar (no vector DB / technical jargon here)
with st.sidebar:
    st.markdown(
        '<div class="brand">APEX <span>AGENT</span></div><div class="sidebar-sub">FORMULA 1 INTELLIGENCE</div>',
        unsafe_allow_html=True,
    )
    st.space("small")
    section = st.radio(
        "Navigation",
        ["RAG Agent", "Architecture & Modes", "Knowledge Files"],
        label_visibility="collapsed",
    )
    st.space("small")

    engineer_mode = st.segmented_control(
        "Response style",
        options=["Pit Wall Pro", "Team Radio"],
        default="Pit Wall Pro",
        help="Switch between crisp editorial analysis and authentic F1 race-engineer radio delivery.",
    )
    persona_key = "radio" if engineer_mode == "Team Radio" else "pro"

    st.space("small")
    dossier_count = count_local_dossiers()
    st.markdown(
        f'<span class="status-pill"><i class="dot"></i>{dossier_count} F1 dossiers ready</span>',
        unsafe_allow_html=True,
    )
    st.caption("Grounded exclusively in official F1 2024 season, circuits, and historical records.")

if section == "RAG Agent":
    render_hero(
        "APEX AGENT · FORMULA 1 INTELLIGENCE",
        "Official F1 Knowledge & Telemetry Hub",
        "Ask anything covered in the Formula 1 knowledge dossiers — 2024 teams and drivers, Grand Prix circuits, regulations, and championship records.",
        use_photo=True,
    )

    telemetry = st.session_state.track_telemetry
    track_res = render_f1_race_track(
        key="f1_live_track",
        radio_message=telemetry.get("radio_message"),
        pulse_burst=telemetry.get("pulse_burst"),
    )

    track_event = getattr(track_res, "ask_question", None)
    if isinstance(track_event, dict) and track_event.get("id") and track_event.get("prompt"):
        if track_event["id"] != st.session_state.get("last_track_trigger_id"):
            st.session_state.last_track_trigger_id = track_event["id"]
            st.session_state.pending_prompt = str(track_event["prompt"])
            st.rerun()

    if not has_llm_credentials_fast():
        st.warning(
            "Add Azure OpenAI or OpenAI credentials in `.env` or `.streamlit/secrets.toml` to start asking questions.",
            icon=":material/key:",
        )

    has_history = bool(st.session_state.messages)
    has_pending = bool(st.session_state.get("pending_prompt"))
    if not has_history and not has_pending:
        render_example_questions(compact=False)
    else:
        render_example_questions(compact=True)

    for msg in st.session_state.messages:
        avatar = ":material/sports_motorsports:" if msg["role"] == "user" else ":material/precision_manufacturing:"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and (msg.get("sources") or msg.get("tool_calls")):
                with st.expander("Cited sources", icon=":material/article:"):
                    render_retrieval_details(msg.get("sources", []), msg.get("tool_calls", []))

    typed_prompt = st.chat_input(
        "Ask Apex Agent about 2024 teams, circuits, scoring rules, or F1 records…",
        submit_mode="disable",
    )
    active_prompt = typed_prompt or st.session_state.pop("pending_prompt", None)

    # Start warming ChromaDB + embeddings in the background AFTER landing UI is painted
    start_background_rag_warmup()

    if active_prompt:
        if not check_session_rate_limit():
            st.warning(
                "Rate-limit guardrail active: please wait a few seconds before sending more questions (max 20 requests/min).",
                icon=":material/shield:",
            )
        else:
            history_snapshot = list(st.session_state.messages)
            st.session_state.messages.append({"role": "user", "content": active_prompt})
            with st.chat_message("user", avatar=":material/sports_motorsports:"):
                st.markdown(active_prompt)

            with st.chat_message("assistant", avatar=":material/precision_manufacturing:"):
                with st.status(
                    ":shimmer[Searching F1 knowledge base…]",
                    type="compact",
                ) as status:
                    try:
                        from f1_agent.agent import stream_rag_agent

                        token_stream, meta = stream_rag_agent(
                            active_prompt,
                            chat_history=history_snapshot,
                            persona=persona_key,
                        )
                        sources = meta.get("sources", [])
                        tool_calls = meta.get("tool_calls", [])
                        guardrail_tag = meta.get("guardrail", "passed")
                        render_retrieval_details(sources, tool_calls)
                        if guardrail_tag == "prompt_injection_blocked":
                            label = "Blocked by AI security guardrail"
                        elif guardrail_tag == "low_cosine_similarity_gate":
                            label = "Outside knowledge base threshold"
                        elif sources:
                            label = f"Grounded in {len(sources)} knowledge excerpts"
                        else:
                            label = "Ready"
                        status.update(label=label, state="complete")
                        stream_ok = True
                    except Exception as exc:
                        sources = []
                        tool_calls = []
                        token_stream = iter([f"Request failed: `{type(exc).__name__}` — {exc}"])
                        status.update(label="Request failed", state="error")
                        stream_ok = False

                raw_answer = st.write_stream(token_stream)
                answer = sanitize_llm_output(str(raw_answer or "No answer returned."))
                if stream_ok and (sources or tool_calls):
                    with st.expander("Cited sources", icon=":material/article:"):
                        render_retrieval_details(sources, tool_calls)

            cited_files = sorted({s.get("source", "") for s in sources if s.get("source")})
            source_str = ", ".join(cited_files) if cited_files else "F1 knowledge base"
            st.session_state.track_telemetry = {
                "radio_message": f"Apex Agent response grounded in {source_str}",
                "pulse_burst": f"burst-{time.time_ns()}",
            }

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                    "tool_calls": tool_calls,
                }
            )

    if st.session_state.messages:
        if st.button("Clear conversation", icon=":material/delete_sweep:"):
            st.session_state.messages = []
            st.session_state.track_telemetry = {
                "radio_message": "Live circuit telemetry synced. Click any driver on the timing tower or track to ask Apex Agent.",
                "pulse_burst": None,
            }
            st.rerun()

elif section == "Architecture & Modes":
    from f1_agent.agent import get_agent_tools_catalog
    from f1_agent.rag import build_index, list_indexed_sources, retrieve

    render_hero(
        "INTERVIEWER & TECHNICAL REFERENCE",
        "RAG Architecture, Vector DB & Agent Modes",
        "Full technical internals for engineering review: Markdown chunking, embeddings, ChromaDB cosine similarity, agent tool routing, and runtime diagnostics.",
        use_photo=False,
    )

    try:
        rag_stats = ensure_rag_ready()
    except Exception:
        rag_stats = None

    if rag_stats:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Knowledge files", rag_stats["sources"])
        c2.metric("Vector chunks", rag_stats["chunks"])
        c3.metric("Similarity metric", rag_stats["distance_metric"].capitalize())
        c4.metric("Embedding dimension", rag_stats["embedding_dimension"])
        st.caption(
            f"Collection: `{rag_stats['collection']}` · Embedding model: `{rag_stats['embedding_model']}` · "
            f"Chunking: `{rag_stats['strategy']}` (`chunk_size={rag_stats['chunk_size']}`, `overlap={rag_stats['chunk_overlap']}`)"
        )

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Rebuild / refresh ChromaDB vector index", icon=":material/refresh:", width="stretch"):
            try:
                with st.spinner("Re-chunking, embedding, and rebuilding ChromaDB (cosine)…"):
                    result = build_index()
                ensure_rag_ready.clear()
                st.success(
                    f"Indexed {result['sources']} files into {result['chunks']} chunks using `{result['distance_metric']}` similarity."
                )
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    with col_b:
        if st.button("Replay F1 → Apex Agent intro", icon=":material/replay:", width="stretch"):
            st.session_state.intro_token = f"replay_{time.time_ns()}"
            st.rerun()

    st.subheader("System & agent architecture diagrams", icon=":material/schema:")
    img_sys = ROOT / "docs" / "images" / "f1_system_architecture.png"
    img_agent = ROOT / "docs" / "images" / "f1_agent_architecture.png"
    if img_sys.exists():
        st.image(
            str(img_sys),
            caption="Formula 1 AI Data Engineering & Intelligent Q&A System (Note: live app runs strictly as the RAG pipeline without Gold SQL execution).",
            alt="System architecture diagram illustrating Databricks data engineering and the RAG Q&A assistant",
            width="stretch",
        )
    if img_agent.exists():
        st.image(
            str(img_agent),
            caption="Apex Agent Architecture, Knowledge Retrieval & Grounded Synthesis",
            alt="Agent architecture diagram showing user query flow, ChromaDB retrieval, and LLM synthesis",
            width="stretch",
        )

    st.subheader("End-to-end RAG pipeline", icon=":material/account_tree:")
    flow = [
        ("1 · Knowledge ingestion", "Loads curated F1 Markdown and text files from knowledge_base/."),
        (
            "2 · Markdown-aware chunking",
            "Splits via MarkdownHeaderTextSplitter (#, ##, ###) then RecursiveCharacterTextSplitter with overlap, preserving heading breadcrumbs in every chunk.",
        ),
        (
            "3 · Dense vector embeddings",
            "Encodes chunks and queries into 384d semantic vectors using Local Chroma ONNX (all-MiniLM-L6-v2), or Azure OpenAI / OpenAI embeddings when configured.",
        ),
        (
            "4 · ChromaDB cosine vector database",
            "Persists vectors in ChromaDB explicitly configured with hnsw:space='cosine' and auto-verifies collection metadata and content fingerprints.",
        ),
        (
            "5 · Guarded streaming RAG agent",
            "Runs input prompt-injection guardrails, cosine retrieval + auto full-file expansion in ~10ms, XML context isolation, token streaming via AzureChatOpenAI/ChatOpenAI, and output DLP redaction.",
        ),
    ]
    for idx, (title, desc) in enumerate(flow):
        st.markdown(f'<div class="node"><strong>{title}</strong><br><span class="small">{desc}</span></div>', unsafe_allow_html=True)
        if idx < len(flow) - 1:
            st.markdown('<div class="arrow">↓</div>', unsafe_allow_html=True)

    st.subheader("Apex Agent internals & response modes", icon=":material/tune:")
    with st.container(border=True):
        st.markdown(
            "- **Fast Streaming Synthesis:** Pre-retrieves ChromaDB cosine chunks upfront and streams tokens via `st.write_stream` for sub-second time-to-first-token.\n"
            "- **Exhaustive Coverage Expansion:** Detects list/all queries (`all`, `every`, `21 countries`, `10 teams`) or dominant single-file matches and pulls all ordered chunks from that file in ChromaDB so items are never truncated.\n"
            "- **Pit Wall Pro vs. Team Radio:** Switches response tone between concise editorial analysis and authentic F1 race-engineer radio delivery while enforcing identical source-only grounding.\n"
            "- **Conversation Memory Window:** Retains the last 4 turns in context and augments short follow-up questions with the prior user turn during vector retrieval."
        )
        for t in get_agent_tools_catalog():
            st.markdown(f"- **`{t['name']}`** — {t['purpose']}")

    st.subheader("AI & RAG security guardrails", icon=":material/security:")
    st.caption("Six defense-in-depth controls implemented in `f1_agent/guardrails.py`, `f1_agent/agent.py`, and `app.py`:")
    g_cols = st.columns(2)
    for idx, g in enumerate(get_guardrail_catalog()):
        with g_cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"**{g['layer']}** · `{g['scope']}`")
                st.caption(g["control"])

    st.subheader("Cosine similarity retrieval inspector", icon=":material/search:")
    with st.form("similarity_tester"):
        test_query = st.text_input(
            "Vector search query",
            placeholder="e.g. Which teams use Ferrari powertrains in 2024?",
        )
        top_k = st.slider("Top-K chunks", min_value=1, max_value=10, value=4)
        submitted = st.form_submit_button("Run cosine similarity search", icon=":material/manage_search:")

    if submitted and test_query.strip():
        hits = retrieve(test_query.strip(), k=top_k)
        for rank, hit in enumerate(hits, start=1):
            with st.container(border=True):
                st.markdown(
                    f"**#{rank} · `{hit['source']}`** · {hit.get('section') or hit.get('title') or 'Body'} "
                    f"— cosine similarity: **`{hit['cosine_similarity']:.4f}`** (distance `{hit['cosine_distance']:.4f}`)"
                )
                st.caption(hit["text"])

    with st.expander("Indexed collections & chunk breakdown", icon=":material/inventory_2:"):
        for src in list_indexed_sources():
            secs = ", ".join(src["sections"]) if src["sections"] else "General"
            st.markdown(f"- **`{src['source']}`** — {src['chunks']} chunks · Sections: {secs}")

elif section == "Knowledge Files":
    from f1_agent.rag import build_index, list_indexed_sources, load_source_docs

    render_hero(
        "F1 KNOWLEDGE DOSSIERS",
        "Knowledge Files",
        "Browse the curated Formula 1 source files powering Apex Agent, or upload additional Markdown/text notes to update the knowledge base.",
        use_photo=False,
    )
    uploaded = st.file_uploader(
        "Upload F1 reference notes (.md or .txt)",
        type=["md", "txt"],
        accept_multiple_files=True,
    )
    if uploaded:
        saved_count = 0
        for f in uploaded:
            safe_name = Path(f.name).name
            check = validate_upload_content(safe_name, f.getvalue())
            if not check.allowed:
                st.error(check.reason, icon=":material/security:")
                continue
            (KB / safe_name).write_text(check.cleaned_text, encoding="utf-8")
            saved_count += 1
        if saved_count:
            with st.spinner("Updating knowledge index…"):
                build_index()
            ensure_rag_ready.clear()
            st.success(f"Validated and indexed {saved_count} file(s).")
            st.rerun()

    indexed_map = {item["source"]: item for item in list_indexed_sources()}
    docs = load_source_docs()
    if not docs:
        st.info("No knowledge documents found. Add .md or .txt files to `knowledge_base/` or upload them above.")
    for doc in docs:
        name = doc.metadata["source"]
        text = doc.page_content
        chunk_count = indexed_map.get(name, {}).get("chunks", 0)
        with st.expander(f"{name} · {len(text):,} characters · {chunk_count} indexed chunks", icon=":material/description:"):
            st.code(
                text[:6000] + ("\n… preview truncated" if len(text) > 6000 else ""),
                language="markdown",
            )
