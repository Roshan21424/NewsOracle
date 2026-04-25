from __future__ import annotations
from datetime import datetime
import streamlit as st
from app.core.fetcher import fetch_all_news
from app.core.rag import stream_answer
from app.core.vectorstore import (
    build_vectorstore,
    collection_count,
    is_ready,
    load_existing_vectorstore,
    retrieve,
)
from app.ui.chat import (
    docs_to_sources,
    inject_css,
    render_chat_history,
    render_source_expander,
)
from app.ui.sidebar import render_sidebar
from app.utils.logger import get_logger

log = get_logger(__name__)

st.set_page_config(
    page_title="NewsOracle · Your AI News Analyst",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()

_DEFAULTS: dict = {
    "messages": [],
    "news_loaded": False,
    "last_fetch": None,
    "chunk_count": 0,
}
for _k, _v in _DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

sidebar = render_sidebar()

if sidebar.clear_clicked:
    st.session_state.messages = []
    st.rerun()

if sidebar.refresh_clicked:
    st.session_state.news_loaded = False

if not st.session_state.news_loaded:
    if load_existing_vectorstore():
        st.session_state.news_loaded = True
        st.session_state.chunk_count = collection_count()
        st.session_state.last_fetch = datetime.now()
        st.toast(f"Loaded {st.session_state.chunk_count:,} cached chunks from disk")
    else:
        placeholder = st.empty()
        with placeholder.status("Fetching latest news…", expanded=True) as status:

            def _progress(msg: str) -> None:
                status.write(msg)

            docs = fetch_all_news(
                feed_names=sidebar.selected_feeds,
                progress_cb=_progress,
            )

            if docs:
                status.write(f"Building vector index from **{len(docs):,}** chunks…")
                build_vectorstore(docs)
                st.session_state.news_loaded = True
                st.session_state.last_fetch = datetime.now()
                st.session_state.chunk_count = len(docs)
                status.update(
                    label=f"Ready — {len(docs):,} chunks indexed from {len(sidebar.selected_feeds)} feeds",
                    state="complete",
                    expanded=False,
                )
                log.info("News loaded: {} chunks", len(docs))
            else:
                status.update(
                    label="No articles fetched — check your internet connection.",
                    state="error",
                )

st.header("Ask anything about today's news")
st.caption(
    "News is auto-fetched on startup. "
    "Use **Refresh** in the sidebar for the latest articles."
)

render_chat_history()

if user_query := st.chat_input(
    "E.g. What's happening in AI?  /  Latest economy news?  /  Any space discoveries?"
):
    if not is_ready():
        st.warning("Still loading news — please wait a moment.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base…"):
            docs = retrieve(user_query)

        if not docs:
            answer = (
                "I couldn't find relevant articles for that query.\n"
                "Try clicking **Refresh** in the sidebar to pull fresher news."
            )
            st.markdown(answer)
            st.session_state.messages.append(
                {"role": "assistant", "content": answer, "sources": []}
            )
        else:
            st.caption(f"Retrieved {len(docs)} chunk(s) — generating answer…")
            try:
                full_answer: str = st.write_stream(
                    stream_answer(
                        query=user_query,
                        docs=docs,
                        model=sidebar.selected_model,
                        backend_override=sidebar.selected_backend,
                    )
                )
            except Exception as exc:
                log.exception("Error during answer generation")
                full_answer = (
                    f"**Error:** {exc}  \n\n"
                    "Make sure your LLM backend is running. "
                    "Check the sidebar for connection status."
                )
                st.markdown(full_answer)

            sources = docs_to_sources(docs)
            render_source_expander(sources)

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": full_answer,
                    "sources": sources,
                }
            )
