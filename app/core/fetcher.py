from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, List, Optional
import requests
from requests.adapters import HTTPAdapter
import feedparser
from bs4 import BeautifulSoup
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.utils.logger import get_logger
from config import settings

log = get_logger(__name__)

_SESSION = requests.Session()
_SESSION.headers.update(
    {"User-Agent": "NewsBot/2.0 (https://github.com/your-org/newsbot)"}
)
_SESSION.mount("https://", HTTPAdapter(max_retries=2))
_SESSION.mount("http://", HTTPAdapter(max_retries=2))


@dataclass
class RawArticle:
    title: str
    url: str
    summary: str
    published: str
    source: str
    body: str = ""

    @property
    def best_content(self) -> str:
        return self.body if len(self.body) > 300 else f"{self.title}. {self.summary}"


@retry(
    retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
    stop=stop_after_attempt(settings.max_retries),
    wait=wait_exponential(multiplier=settings.retry_wait_seconds, min=1, max=8),
    reraise=False,
)
def _scrape_article(url: str) -> str:
    resp = _SESSION.get(url, timeout=settings.request_timeout)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    for tag in soup(
        [
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "figure",
            "form",
            "noscript",
            "iframe",
        ]
    ):
        tag.decompose()

    container = (
        soup.find("article")
        or soup.find("main")
        or soup.find(attrs={"role": "main"})
        or soup
    )
    paragraphs = container.find_all("p")
    text = " ".join(p.get_text(strip=True) for p in paragraphs)
    return re.sub(r"\s{2,}", " ", text).strip()[:8000]


def _safe_scrape(url: str) -> str:
    if not url:
        return ""
    try:
        return _scrape_article(url)
    except Exception as exc:
        log.warning("Scrape failed for {}: {}", url, exc)
        return ""


def _parse_feed(feed_name: str, rss_url: str) -> List[RawArticle]:
    try:
        feed = feedparser.parse(rss_url)
        if feed.bozo and feed.bozo_exception:
            log.warning(
                "Feed {} had parse warnings: {}", feed_name, feed.bozo_exception
            )
    except Exception as exc:
        log.error("Failed to parse feed {}: {}", feed_name, exc)
        return []

    articles: List[RawArticle] = []
    for entry in feed.entries[: settings.max_articles_per_feed]:
        title = re.sub(r"<[^>]+>", "", getattr(entry, "title", "")).strip()
        summary = re.sub(r"<[^>]+>", "", getattr(entry, "summary", "")).strip()
        link = getattr(entry, "link", "")
        published = getattr(
            entry, "published", datetime.now(tz=timezone.utc).isoformat()
        )

        articles.append(
            RawArticle(
                title=title[:250],
                url=link,
                summary=summary[:500],
                published=published,
                source=feed_name,
            )
        )
    return articles


def fetch_all_news(
    feed_names: Optional[List[str]] = None,
    progress_cb: Optional[Callable[[str], None]] = None,
) -> List[Document]:

    feeds_to_fetch = feed_names or list(settings.rss_feeds.keys())

    def log_progress(msg: str) -> None:
        log.info(msg)
        if progress_cb:
            progress_cb(msg)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_docs: List[Document] = []

    for feed_name in feeds_to_fetch:
        rss_url = settings.rss_feeds.get(feed_name)
        if not rss_url:
            log.warning("Unknown feed requested: {}", feed_name)
            continue

        log_progress(f"Fetching **{feed_name}**…")
        raw_articles = _parse_feed(feed_name, rss_url)

        if not raw_articles:
            log_progress(f"No articles from {feed_name}")
            continue

        feed_doc_count = 0
        for article in raw_articles:
            article.body = _safe_scrape(article.url)
            content = article.best_content
            if not content.strip():
                continue

            chunks = splitter.split_text(content)
            for idx, chunk in enumerate(chunks):
                if len(chunk.split()) < 15:
                    continue
                all_docs.append(
                    Document(
                        page_content=chunk,
                        metadata={
                            "title": article.title,
                            "source": article.source,
                            "url": article.url,
                            "published": article.published,
                            "chunk_index": idx,
                            "total_chunks": len(chunks),
                        },
                    )
                )
                feed_doc_count += 1

        log_progress(
            f"{feed_name} → {len(raw_articles)} articles, {feed_doc_count} chunks"
        )

    log.info("Total documents indexed: {}", len(all_docs))
    return all_docs
