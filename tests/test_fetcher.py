from unittest.mock import patch
from langchain_core.documents import Document
from app.core.fetcher import RawArticle, _safe_scrape, fetch_all_news


class TestRawArticle:
    def test_best_content_uses_body_when_long(self):
        article = RawArticle(
            title="AI Breakthrough",
            url="https://example.com/ai",
            summary="Short summary.",
            published="2025-01-01",
            source="TechCrunch",
            body="x " * 200,
        )
        assert article.best_content == article.body

    def test_best_content_falls_back_to_title_summary(self):
        article = RawArticle(
            title="AI Breakthrough",
            url="https://example.com/ai",
            summary="Short summary.",
            published="2025-01-01",
            source="TechCrunch",
            body="tiny",
        )
        assert "AI Breakthrough" in article.best_content
        assert "Short summary." in article.best_content


class TestSafeScrape:
    def test_returns_empty_string_on_empty_url(self):
        assert _safe_scrape("") == ""

    @patch("app.core.fetcher._scrape_article", side_effect=Exception("network error"))
    def test_returns_empty_string_on_exception(self, mock_scrape):
        result = _safe_scrape("https://example.com")
        assert result == ""


class TestFetchAllNews:
    @patch("app.core.fetcher._parse_feed")
    @patch("app.core.fetcher._safe_scrape", return_value="")
    def test_returns_documents(self, mock_scrape, mock_parse):
        mock_parse.return_value = [
            RawArticle(
                title="Test Article",
                url="https://example.com/test",
                summary="A " * 100,
                published="2025-01-01",
                source="Test Feed",
            )
        ]
        docs = fetch_all_news(feed_names=["BBC News"])
        assert len(docs) >= 1
        assert isinstance(docs[0], Document)
        assert docs[0].metadata["source"] == "Test Feed"

    @patch("app.core.fetcher._parse_feed", return_value=[])
    def test_returns_empty_list_when_no_articles(self, mock_parse):
        docs = fetch_all_news(feed_names=["BBC News"])
        assert docs == []

    def test_skips_unknown_feed_names(self):
        docs = fetch_all_news(feed_names=["__nonexistent_feed__"])
        assert docs == []

    @patch("app.core.fetcher._parse_feed")
    @patch("app.core.fetcher._safe_scrape", return_value="")
    def test_progress_callback_is_called(self, mock_scrape, mock_parse):
        mock_parse.return_value = []
        calls: list[str] = []
        fetch_all_news(feed_names=["BBC News"], progress_cb=calls.append)
        assert any("BBC News" in c for c in calls)
