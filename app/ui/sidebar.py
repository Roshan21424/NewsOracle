from __future__ import annotations

from dataclasses import dataclass
from typing import List

import streamlit as st

from app.core.rag import get_available_ollama_models, ollama_is_running
from config import LLMBackend, settings


@dataclass
class SidebarState:
    selected_model: str
    selected_backend: LLMBackend
    selected_feeds: List[str]
    refresh_clicked: bool
    clear_clicked: bool


def render_sidebar() -> SidebarState:
    with st.sidebar:
        st.title("NewsOracle")
        st.caption(f"`{settings.app_env.value}` · " f"LangChain · Chroma")
        st.divider()

        st.subheader("LLM Backend")

        backend_options = [b.value for b in LLMBackend]
        current_backend_value = settings.llm_backend.value

        selected_backend_str: str = st.selectbox(
            "Backend",
            options=backend_options,
            index=backend_options.index(current_backend_value),
            help="Switch LLM provider without restarting the app",
        )
        selected_backend = LLMBackend(selected_backend_str)

        selected_model = settings.ollama_default_model

        if selected_backend == LLMBackend.OLLAMA:
            if ollama_is_running():
                models = get_available_ollama_models()
                if models:
                    selected_model = st.selectbox(
                        "Model",
                        models,
                        index=(
                            models.index(settings.ollama_default_model)
                            if settings.ollama_default_model in models
                            else 0
                        ),
                    )
                    st.success(f"Ollama online · {len(models)} model(s)")
                else:
                    st.warning(
                        "Ollama running but no models found.\n\n"
                        "Run: `ollama pull llama3.2`"
                    )
            else:
                st.error("Ollama offline.\n\nRun: `ollama serve`")

        elif selected_backend == LLMBackend.GROQ:
            selected_model = settings.groq_model
            if settings.groq_api_key:
                st.success(f"Groq · `{settings.groq_model}`")
            else:
                st.error("`GROQ_API_KEY` not set.\n\nAdd it to `.env`")

        elif selected_backend == LLMBackend.OPENAI:
            selected_model = settings.openai_model
            if settings.openai_api_key:
                st.success(f"OpenAI · `{settings.openai_model}`")
            else:
                st.error("`OPENAI_API_KEY` not set.")

        st.divider()

        st.subheader("News Sources")
        selected_feeds: List[str] = st.multiselect(
            "Active feeds",
            options=list(settings.rss_feeds.keys()),
            default=list(settings.rss_feeds.keys()),
            help="Changes take effect on next Refresh",
        )

        if st.session_state.get("last_fetch"):
            st.caption(
                f"Last fetched: {st.session_state.last_fetch.strftime('%H:%M:%S')}  \n"
                f"Chunks indexed: **{st.session_state.get('chunk_count', 0):,}**"
            )

        st.divider()

        col1, col2 = st.columns(2)
        with col1:
            refresh = st.button(
                "Refresh",
                use_container_width=True,
                help="Re-fetch all selected news feeds",
            )
        with col2:
            clear = st.button(
                "Clear Chat",
                use_container_width=True,
                help="Wipe conversation history",
            )

        with st.expander("How it works"):
            st.markdown("""
1. **Fetch** — RSS feeds are scraped on startup
2. **Embed** — Articles are chunked & stored in ChromaDB
3. **Retrieve** — Your query finds the top-K matching chunks
4. **Generate** — LLM synthesises an answer from those chunks
5. **Cite** — Sources are shown below each answer
                """)

    return SidebarState(
        selected_model=selected_model,
        selected_backend=selected_backend,
        selected_feeds=selected_feeds or list(settings.rss_feeds.keys()),
        refresh_clicked=refresh,
        clear_clicked=clear,
    )
