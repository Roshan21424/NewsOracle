from __future__ import annotations
from typing import Dict, List

import streamlit as st
from langchain_core.documents import Document

CHAT_CSS = """
<style>
/* Source citation card */
.src-card {
    border-left: 3px solid #3b82f6;
    padding: 6px 14px;
    margin: 4px 0;
    background: rgba(59, 130, 246, 0.06);
    border-radius: 0 8px 8px 0;
    font-size: 0.83rem;
    line-height: 1.6;
}
.src-card a {
    color: #3b82f6;
    text-decoration: none;
    word-break: break-all;
}
.src-card a:hover { text-decoration: underline; }
.src-card .meta  { color: #6b7280; font-size: 0.78rem; }

/* Confidence badge */
.conf-badge {
    display: inline-block;
    padding: 1px 8px;
    border-radius: 9999px;
    font-size: 0.72rem;
    font-weight: 600;
    margin-left: 6px;
}
.conf-high   { background: #d1fae5; color: #065f46; }
.conf-medium { background: #fef3c7; color: #92400e; }
.conf-low    { background: #fee2e2; color: #991b1b; }
</style>
"""


def inject_css() -> None:
    st.markdown(CHAT_CSS, unsafe_allow_html=True)


def _source_card_html(source: Dict) -> str:
    pub = (source.get("published") or "")[:16]
    url = source.get("url", "#")
    title = source.get("title", "Unknown Article")
    src = source.get("source", "")
    return (
        f'<div class="src-card">'
        f"<strong>{title}</strong><br>"
        f'<span class="meta">{src}'
        f'{(" · " + pub) if pub else ""}</span><br>'
        f'<a href="{url}" target="_blank" rel="noopener">{url}</a>'
        f"</div>"
    )


def render_source_expander(sources: List[Dict]) -> None:
    if not sources:
        return
    with st.expander(f"📎 {len(sources)} source(s) used", expanded=False):
        for s in sources:
            st.markdown(_source_card_html(s), unsafe_allow_html=True)


def docs_to_sources(docs: List[Document]) -> List[Dict]:
    seen: set[str] = set()
    sources: List[Dict] = []
    for doc in docs:
        url = doc.metadata.get("url", "")
        if url and url not in seen:
            seen.add(url)
            sources.append(
                {
                    "title": doc.metadata.get("title", "Unknown"),
                    "source": doc.metadata.get("source", ""),
                    "url": url,
                    "published": doc.metadata.get("published", ""),
                }
            )
    return sources


def render_chat_history() -> None:
    for msg in st.session_state.get("messages", []):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                render_source_expander(msg["sources"])
