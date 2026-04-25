from unittest.mock import MagicMock, patch
from langchain_core.documents import Document

from app.core import vectorstore as vs
from app.core.rag import _format_docs, stream_answer


def _make_doc(content: str, source: str = "Reuters", title: str = "Test") -> Document:
    return Document(
        page_content=content,
        metadata={
            "source": source,
            "title": title,
            "published": "2025-01-01T12:00",
            "url": "https://x.com",
        },
    )


class TestFormatDocs:
    def test_includes_source_name(self):
        doc = _make_doc("Article body text.", source="BBC News")
        result = _format_docs([doc])
        assert "BBC News" in result

    def test_includes_content(self):
        doc = _make_doc("Important news here.")
        result = _format_docs([doc])
        assert "Important news here." in result

    def test_multiple_docs_separated(self):
        docs = [_make_doc("First."), _make_doc("Second.")]
        result = _format_docs(docs)
        assert "---" in result


class TestStreamAnswer:
    def test_yields_fallback_on_empty_docs(self):
        tokens = list(stream_answer("Any query?", docs=[]))
        assert len(tokens) == 1
        assert "couldn't find" in tokens[0].lower()

    @patch("app.core.rag._build_llm")
    def test_streams_tokens_from_llm(self, mock_build_llm):
        mock_llm = MagicMock()
        mock_build_llm.return_value = mock_llm

        mock_chain = MagicMock()
        mock_chain.stream.return_value = iter(["Hello", " world"])

        with patch("app.core.rag._PROMPT") as mock_prompt:
            chained_once = MagicMock()
            chained_once.__or__ = MagicMock(return_value=mock_chain)
            mock_prompt.__or__ = MagicMock(return_value=chained_once)
            tokens = list(
                stream_answer(
                    "What's new in AI?", docs=[_make_doc("Some news content about AI.")]
                )
            )

        assert tokens == ["Hello", " world"]
        mock_chain.stream.assert_called_once()


class TestVectorstoreHelpers:
    def test_is_ready_false_initially(self):
        vs._vectorstore = None
        assert vs.is_ready() is False

    def test_retrieve_returns_empty_when_not_ready(self):
        vs._vectorstore = None
        result = vs.retrieve("test query")
        assert result == []

    def test_collection_count_zero_when_not_ready(self):
        vs._vectorstore = None
        assert vs.collection_count() == 0
