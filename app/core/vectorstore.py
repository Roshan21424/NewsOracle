from __future__ import annotations
import threading
from pathlib import Path
from typing import List, Optional, Tuple

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from app.utils.logger import get_logger
from config import settings

log = get_logger(__name__)

_lock = threading.Lock()
_embeddings: Optional[HuggingFaceEmbeddings] = None
_vectorstore: Optional[Chroma] = None


def _get_embeddings() -> HuggingFaceEmbeddings:
    global _embeddings
    if _embeddings is None:
        log.info("Loading embedding model: {}", settings.embedding_model)
        _embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": settings.embedding_device},
            encode_kwargs={"normalize_embeddings": True},
        )
        log.info("Embedding model loaded ✓")
    return _embeddings


def build_vectorstore(docs: List[Document]) -> None:

    global _vectorstore

    persist_path = Path(settings.chroma_persist_dir)
    persist_path.mkdir(parents=True, exist_ok=True)

    log.info(
        "Building vector store: {} docs → {}",
        len(docs),
        persist_path,
    )

    with _lock:
        if _vectorstore is not None:
            try:
                _vectorstore.delete_collection()
                log.debug("Previous collection dropped")
            except Exception as exc:
                log.warning("Could not drop old collection: {}", exc)
            _vectorstore = None

        _vectorstore = Chroma.from_documents(
            documents=docs,
            embedding=_get_embeddings(),
            persist_directory=str(persist_path),
            collection_name=settings.chroma_collection,
        )

    log.info("Vector store built and persisted ✓  ({} chunks)", len(docs))


def load_existing_vectorstore() -> bool:

    global _vectorstore
    persist_path = Path(settings.chroma_persist_dir)
    if not persist_path.exists():
        log.info("No persisted vector store found at {}", persist_path)
        return False

    try:
        with _lock:
            _vectorstore = Chroma(
                persist_directory=str(persist_path),
                embedding_function=_get_embeddings(),
                collection_name=settings.chroma_collection,
            )
            count = _vectorstore._collection.count()
            if count == 0:
                log.info("Persisted collection is empty — will refetch news")
                _vectorstore = None
                return False
            log.info("Loaded existing vector store with {} chunks ✓", count)
            return True
    except Exception as exc:
        log.warning("Failed to load persisted vector store: {}", exc)
        _vectorstore = None
        return False


def is_ready() -> bool:
    return _vectorstore is not None


def retrieve(
    query: str,
    top_k: int = settings.top_k,
) -> List[Document]:
    if not _vectorstore:
        log.warning("retrieve() called but vector store is not ready")
        return []
    results = _vectorstore.similarity_search(query, k=top_k)
    log.debug("Query '{}' → {} results", query[:60], len(results))
    return results


def retrieve_with_scores(
    query: str,
    top_k: int = settings.top_k,
) -> List[Tuple[Document, float]]:
    if not _vectorstore:
        return []
    return _vectorstore.similarity_search_with_score(query, k=top_k)


def collection_count() -> int:
    if not _vectorstore:
        return 0
    try:
        return _vectorstore._collection.count()
    except Exception:
        return 0
