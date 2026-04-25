from __future__ import annotations
from typing import Generator, List, Optional
from langchain_core.documents import Document
from langchain_core.language_models import BaseLLM, BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import SecretStr

from app.utils.logger import get_logger
from config import LLMBackend, settings

log = get_logger(__name__)

_PROMPT = PromptTemplate.from_template(
    """You are NewsOracle — a sharp, accurate news analyst assistant.

Answer the user's question using ONLY the news articles provided below.
Rules:
- Be concise but thorough (3-5 sentences minimum).
- Cite the source by name (e.g. "According to Reuters…").
- If the context lacks enough information, say so — never fabricate facts.
- If multiple sources agree, synthesise them into one coherent answer.

=== NEWS CONTEXT ===
{context}
=== END CONTEXT ===

Question: {question}

Answer:"""
)


def _build_llm(
    model: Optional[str] = None,
    backend_override: Optional[LLMBackend] = None,
) -> BaseLLM | BaseChatModel:

    backend = backend_override or settings.llm_backend

    if backend == LLMBackend.OLLAMA:
        from langchain_ollama import OllamaLLM

        chosen_model = model or settings.ollama_default_model
        log.info("Using Ollama model: {}", chosen_model)
        return OllamaLLM(
            model=chosen_model,
            base_url=settings.ollama_base_url,
        )

    if backend == LLMBackend.GROQ:
        from langchain_groq import ChatGroq

        if not settings.groq_api_key:
            raise EnvironmentError(
                "GROQ_API_KEY is not set. "
                "Get a free key at https://console.groq.com/keys"
            )
        chosen_model = model or settings.groq_model
        log.info("Using Groq model: {}", chosen_model)
        return ChatGroq(
            model=chosen_model,
            api_key=SecretStr(settings.groq_api_key),
            streaming=True,
        )

    if backend == LLMBackend.OPENAI:
        from langchain_openai import ChatOpenAI

        if not settings.openai_api_key:
            raise EnvironmentError("OPENAI_API_KEY is not set.")
        chosen_model = model or settings.openai_model
        log.info("Using OpenAI model: {}", chosen_model)
        return ChatOpenAI(
            model=chosen_model,
            api_key=SecretStr(settings.openai_api_key),
            streaming=True,
        )

    raise ValueError(f"Unsupported LLM backend: {backend}")


def _format_docs(docs: List[Document]) -> str:
    blocks: List[str] = []
    for doc in docs:
        src = doc.metadata.get("source", "Unknown")
        title = doc.metadata.get("title", "Untitled")
        pub = (doc.metadata.get("published") or "")[:16]
        header = f"[{src} | {title} | {pub}]"
        blocks.append(f"{header}\n{doc.page_content}")
    return "\n\n---\n\n".join(blocks)


def ollama_is_running() -> bool:
    import requests

    try:
        requests.get(f"{settings.ollama_base_url}/api/tags", timeout=3)
        return True
    except Exception:
        return False


def get_available_ollama_models() -> List[str]:
    import requests

    try:
        resp = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=5)
        if resp.status_code == 200:
            return [m["name"] for m in resp.json().get("models", [])]
    except Exception:
        pass
    return []


def stream_answer(
    query: str,
    docs: List[Document],
    model: Optional[str] = None,
    backend_override: Optional[LLMBackend] = None,
) -> Generator[str, None, None]:

    if not docs:
        yield "I couldn't find relevant articles for that query."
        return

    try:

        llm = _build_llm(model=model, backend_override=backend_override)
        chain = _PROMPT | llm | StrOutputParser()
        log.info(
            "Streaming answer | backend={} model={} query='{}'",
            (backend_override or settings.llm_backend).value,
            model or "default",
            query[:80],
        )
        yield from chain.stream(
            {
                "context": _format_docs(docs),
                "question": query,
            }
        )
    except EnvironmentError as exc:
        log.error("LLM configuration error: {}", exc)
        yield f"**Configuration error:** {exc}"
    except Exception as exc:
        log.exception("Unexpected error during stream_answer")
        yield f"**Error:** {exc}"
