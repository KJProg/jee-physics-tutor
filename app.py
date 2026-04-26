# app.py
# ─────────────────────────────────────────────────────────────
# PURPOSE: The main Streamlit UI for the JEE Physics Tutor.
#
# HOW STREAMLIT WORKS (quick primer):
#   • Streamlit reruns the ENTIRE script top-to-bottom on every
#     interaction (button click, file upload, etc.)
#   • st.session_state is a dictionary that PERSISTS across reruns
#     (like a global variable that survives page refresh)
#   • st.cache_resource stores things that are expensive to recreate
#     (like the knowledge base) — created once, reused across reruns
#
# UI FLOW:
#   1. User lands → sees file uploader + demo button
#   2. Upload or demo → file processed → knowledge base built
#   3. Chat interface appears with suggested question chips
#   4. Student asks questions → tutor responds
#   5. After each answer → 3 new suggested questions generated
# ─────────────────────────────────────────────────────────────

import streamlit as st
from groq import Groq

from file_handler import universal_extract
from rag_pipeline import PhysicsKnowledgeBase, generate_chapter_summary, generate_suggestions
from tutor_engine import get_tutor_response
from demo_content import DEMO_CHAPTER_TEXT, DEMO_SUMMARY, DEMO_SUGGESTIONS

# ── Page Configuration ────────────────────────────────────────
st.set_page_config(
    page_title="JEE Physics Tutor",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ────────────────────────────────────────────────
# Makes the app look polished — not like a default Streamlit app
st.markdown("""
<style>
    /* Main background */
    .main { background-color: #0e1117; }
    
    /* Suggestion chip buttons */
    .stButton > button {
        background-color: #1e2530;
        color: #a0b0c0;
        border: 1px solid #2d3748;
        border-radius: 20px;
        padding: 6px 16px;
        font-size: 13px;
        width: 100%;
        text-align: left;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        background-color: #2d3f55;
        color: #ffffff;
        border-color: #4a90d9;
    }
    
    /* Chat messages */
    .chat-message {
        padding: 16px;
        border-radius: 12px;
        margin: 8px 0;
        line-height: 1.7;
    }
    
    /* File uploader */
    .uploadedFile { border-radius: 8px; }
    
    /* Reduce top padding */
    .block-container { padding-top: 1rem; }
</style>
""", unsafe_allow_html=True)


# ── Session State Initialization ──────────────────────────────
# These variables persist across Streamlit reruns.
# Think of them as app-level global variables.

def init_session():
    defaults = {
        "messages": [],              # Full chat history [{role, content}]
        "chapter_loaded": False,     # Has a chapter been loaded?
        "chapter_text": "",          # Raw extracted text
        "chapter_summary": "",       # AI-generated chapter summary
        "covered_topics": [],        # List of questions asked so far
        "suggestions": DEMO_SUGGESTIONS,  # Current 3 suggested questions
        "knowledge_base": None,      # PhysicsKnowledgeBase instance
        "user_input": "",            # Pre-filled input (from chip click)
        "using_demo": False,         # Is demo mode active?
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

init_session()


# ── Groq Client ───────────────────────────────────────────────
@st.cache_resource
def get_groq():
    return Groq(api_key=st.secrets["GROQ_API_KEY"])


# ── Document Processing Function ──────────────────────────────
def process_document(text: str, is_demo: bool = False):
    """
    Called when a file is uploaded or demo is loaded.
    1. Builds the knowledge base (ChromaDB + BM25)
    2. Generates chapter summary (called once, stored in session)
    3. Sets chapter_loaded = True to show the chat interface
    
    We use st.spinner to show loading feedback — important for UX
    since this can take 10-30 seconds for large PDFs.
    """
    with st.spinner("📚 Building knowledge base..."):
        kb = PhysicsKnowledgeBase()
        kb.add_document(text)
        st.session_state.knowledge_base = kb

    if is_demo:
        st.session_state.chapter_summary = DEMO_SUMMARY
    else:
        with st.spinner("🧠 Generating chapter summary..."):
            groq_client = get_groq()
            summary = generate_chapter_summary(text, groq_client)
            st.session_state.chapter_summary = summary

    st.session_state.chapter_text = text
    st.session_state.chapter_loaded = True
    st.session_state.using_demo = is_demo
    st.session_state.messages = []      # Fresh chat for new chapter
    st.session_state.covered_topics = []
    st.session_state.suggestions = DEMO_SUGGESTIONS if is_demo else []
    st.rerun()


# ═══════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ⚡ JEE Physics Tutor")
    st.markdown("*Powered by DeepSeek-R1 + Groq*")
    st.divider()

    # ── File Upload ───────────────────────────────────────────
    st.markdown("### 📁 Upload Your Material")
    st.caption("PDF · Image · Word Doc · Text")

    uploaded_file = st.file_uploader(
        label="Upload",
        type=["pdf", "jpg", "jpeg", "png", "webp", "docx", "txt"],
        label_visibility="collapsed"
    )

    if uploaded_file:
        if st.button("📖 Process File", use_container_width=True, type="primary"):
            with st.spinner(f"Reading {uploaded_file.name}..."):
                try:
                    text = universal_extract(uploaded_file)
                    process_document(text, is_demo=False)
                except Exception as e:
                    st.error(f"Error reading file: {str(e)}")

    st.divider()

    # ── Demo Mode ─────────────────────────────────────────────
    st.markdown("### 🚀 Try Demo")
    st.caption("Electrostatics chapter — pre-loaded")
    if st.button("Load Demo Chapter", use_container_width=True):
        process_document(DEMO_CHAPTER_TEXT, is_demo=True)

    st.divider()

    # ── Chapter Info (when loaded) ────────────────────────────
    if st.session_state.chapter_loaded:
        st.markdown("### 📊 Session Stats")
        st.metric("Questions Asked", len(st.session_state.covered_topics))
        st.metric(
            "Mode",
            "Demo" if st.session_state.using_demo else "Custom Chapter"
        )

        if st.session_state.chapter_summary:
            with st.expander("📋 Chapter Summary"):
                st.text(st.session_state.chapter_summary[:800] + "...")

        st.divider()
        if st.button("🔄 Reset Session", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


# ═══════════════════════════════════════════════════════════════
# MAIN AREA
# ═══════════════════════════════════════════════════════════════

# ── Landing Screen (no chapter loaded yet) ────────────────────
if not st.session_state.chapter_loaded:
    st.markdown("""
    <div style='text-align: center; padding: 60px 20px;'>
        <h1>⚡ JEE Physics Tutor</h1>
        <p style='font-size: 18px; color: #888;'>
            Upload your physics material and get step-by-step explanations,<br>
            JEE-pattern insights, and adaptive learning — better than ChatGPT.
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("📄 **Any Format**\nPDF, Image, Word, Text — all supported including scanned pages")
    with col2:
        st.info("🎯 **JEE-Specific**\nTuned for JEE Mains & Advanced patterns, formulas, and traps")
    with col3:
        st.info("🧠 **Step-by-Step**\nEvery answer follows a 5-step teaching framework")

    st.markdown("---")
    st.markdown("### 👈 Upload a file or load the demo from the sidebar to start")

# ── Chat Interface (chapter loaded) ──────────────────────────
else:
    # Header
    mode_tag = "📚 Demo: Electrostatics" if st.session_state.using_demo else "📄 Custom Chapter"
    st.markdown(f"### ⚡ JEE Physics Tutor  `{mode_tag}`")

    # ── Suggested Questions (Chips) ───────────────────────────
    # Show 3 clickable question chips at the top
    # Clicking a chip pre-fills the text input
    if st.session_state.suggestions:
        st.markdown("**💡 Suggested questions:**")
        cols = st.columns(3)
        for i, suggestion in enumerate(st.session_state.suggestions[:3]):
            with cols[i]:
                if st.button(
                    f"💬 {suggestion[:55]}{'...' if len(suggestion) > 55 else ''}",
                    key=f"chip_{i}",
                    use_container_width=True
                ):
                    st.session_state.user_input = suggestion

    st.divider()

    # ── Chat History ──────────────────────────────────────────
    # Display all previous messages
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                with st.chat_message("user", avatar="🧑‍🎓"):
                    st.markdown(msg["content"])
            else:
                with st.chat_message("assistant", avatar="⚡"):
                    st.markdown(msg["content"])

    # ── Chat Input ────────────────────────────────────────────
    # Check if a chip was clicked (pre-filled input)
    prefill = st.session_state.pop("user_input", "")

    user_question = st.chat_input(
        placeholder="Ask anything about the chapter... (or click a suggestion above)",
    )

    # Use chip input if available, otherwise use typed input
    question = prefill if prefill else user_question

    # ── Process Question ──────────────────────────────────────
    if question:
        # 1. Show user message immediately
        with chat_container:
            with st.chat_message("user", avatar="🧑‍🎓"):
                st.markdown(question)

        # 2. Add to history
        st.session_state.messages.append({"role": "user", "content": question})
        st.session_state.covered_topics.append(question)

        # 3. Get relevant context from knowledge base
        kb = st.session_state.knowledge_base
        rag_context = kb.hybrid_search(question, n=5)

        # 4. Generate tutor response
        with st.chat_message("assistant", avatar="⚡"):
            with st.spinner("Arjun is thinking..."):
                response = get_tutor_response(
                    question=question,
                    rag_context=rag_context,
                    chapter_summary=st.session_state.chapter_summary,
                    covered_topics=st.session_state.covered_topics,
                    chat_history=st.session_state.messages[:-1]  # exclude current
                )
            st.markdown(response)

        # 5. Add response to history
        st.session_state.messages.append({"role": "assistant", "content": response})

        # 6. Generate new suggested questions (async feel — happens after response)
        with st.spinner("Generating next questions..."):
            try:
                new_suggestions = generate_suggestions(
                    chapter_summary=st.session_state.chapter_summary,
                    covered_topics=st.session_state.covered_topics,
                    last_question=question,
                    groq_client=get_groq()
                )
                if new_suggestions:
                    st.session_state.suggestions = new_suggestions
            except Exception:
                pass  # Keep old suggestions if this fails

        # 7. Rerun to refresh the UI with new suggestions + message
        st.rerun()