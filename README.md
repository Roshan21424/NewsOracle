# NewsOracle 
> **Your AI-powered news analyst** — ask anything about today's news and get cited, sourced answers in real time.

NewsOracle is a Retrieval-Augmented Generation (RAG) application that automatically fetches news from 10+ RSS feeds, embeds them into a vector database, and lets you query them via a conversational chat interface — powered by your choice of **Ollama (local)**, **Groq (free cloud)**, or **OpenAI**.



## Overview

![Architecture Diagram](diagram.png)


## Features

- **Auto-fetches** 10 RSS feeds on startup (BBC, Reuters, TechCrunch, Al Jazeera, NASA, and more)
- **RAG pipeline** — chunks articles, embeds with `all-MiniLM-L6-v2`, retrieves top-K via ChromaDB
- **Streaming chat UI** built with Streamlit — answers stream token-by-token
- **Source citations** — every answer shows clickable source cards with article titles & URLs
- **Multi-backend LLM** — swap between Ollama, Groq, and OpenAI from the sidebar at runtime
- **Persistent vector store** — ChromaDB is persisted to disk; no re-fetch needed on restart
- **Docker Compose** — one command to run the full stack including Ollama
- **CI/CD** — GitHub Actions pipeline with lint, format, test, and Docker build checks

## Project Structure

```
newsbot/
│
├── main.py                    # streamlit entrypoint — app layout & chat loop
├── config.py                  # pydantic settings — all config & env vars
│
├── app/
│   ├── core/
│   │   ├── fetcher.py         # RSS parsing + article scraping + chunking
│   │   ├── rag.py             # LLM selection, prompt template, streaming
│   │   └── vectorstore.py     # ChromaDB build / load / retrieve helpers
│   │
│   └── ui/
│       ├── chat.py            # Chat history renderer + source card components
│       └── sidebar.py         # Sidebar — backend selector, feed picker, controls
│
├── tests/
│   ├── test_fetcher.py        # unit tests for fetcher & RawArticle
│   └── test_rap.py            # unit tests for RAG chain & vectorstore helpers
│
├── Dockerfile                 # Multi-stage build (builder + runtime)
├── docker-compose.yml         # full stack: newsbot + ollama services
├── requirements.txt           # production dependencies
├── requirements-dev.txt       # dev/test dependencies
├── Makefile                   # convenience commands
└── .github/workflows/ci.yml   # GitHub Actions CI pipeline
```

## Environment Variables

Copy `.env.example` to `.env` and fill in what you need. All variables are optional except API keys for cloud backends.

App Settings

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | App environment: `development`, `staging`, `production` |
| `LOG_LEVEL` | `INFO` | Logging level: `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `LOG_FILE` | `logs/newsbot.log` | Path to log file (rotates at 10 MB, kept 7 days) |

LLM Settings

| Variable | Default | Description |
|---|---|---|
| `LLM_BACKEND` | `ollama` | Active LLM backend: `ollama`, `groq`, or `openai` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL (use `http://ollama:11434` inside Docker) |
| `OLLAMA_DEFAULT_MODEL` | `llama3.2` | Default Ollama model name |
| `GROQ_API_KEY` | *(none)* | Required for Groq |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | Groq model name |
| `OPENAI_API_KEY` | *(none)* | Required for OpenAI |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name |

Embedding & Vector Store

| Variable | Default | Description |
|---|---|---|
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | HuggingFace sentence-transformer model |
| `EMBEDDING_DEVICE` | `cpu` | `cpu` or `cuda` for GPU acceleration |
| `CHROMA_PERSIST_DIR` | `./data/chroma` | Directory where ChromaDB is stored |
| `CHROMA_COLLECTION` | `newsbot_articles` | ChromaDB collection name |

Chunking & Retrieval

| Variable | Default | Description |
|---|---|---|
| `CHUNK_SIZE` | `2000` | Max characters per text chunk (1–8000) |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `TOP_K` | `5` | Number of chunks retrieved per query (1–20) |
| `MAX_ARTICLES_PER_FEED` | `10` | Articles per RSS feed (1–50) |

Network Settings

| Variable | Default | Description |
|---|---|---|
| `REQUEST_TIMEOUT` | `8` | HTTP timeout (seconds) |
| `MAX_RETRIES` | `3` | Retry attempts on failure |
| `RETRY_WAIT_SECONDS` | `1.0` | Wait time between retries |

## Switch Backend LLM
To switch backend LLM, edit environment variables

**Using Groq:**
```env
LLM_BACKEND=groq
GROQ_API_KEY=gsk_your_key_here
```

**Using OpenAI:**
```env
LLM_BACKEND=openai
OPENAI_API_KEY=sk-your_key_here
OPENAI_MODEL=gpt-4o-mini
```

**Using Ollama(local, fully offline and free):**
```env
LLM_BACKEND=ollama
OLLAMA_DEFAULT_MODEL=llama3.2
```


## Getting Started

### Option 1 — Docker Compose (recommended)

Spins up NewsOracle + Ollama with `llama3.2` pulled automatically.

```bash
git clone https://github.com/Roshan21424/newsoracle.git   # clone repo
cd newsbot                                                # go to app folder
cp .env.example .env                                      # create your .env (at minimum set LLM_BACKEND)
docker compose up -d                                      # start docker container
open http://localhost:8501                                # open app in browser
```

To run with Groq instead (no GPU needed, faster startup):

```bash
# edit .env and set LLM_BACKEND=groq and put api key in GROQ_API_KEY 

docker compose up newsbot-groq -d   # start docker container
open http://localhost:8502          # open app in browser
```

### Option 2 — Local Python

```bash
python -m venv .venv           # create a virtual environment
.venv\Scripts\activate         # activate virtual environment
make install                   # install dependencies
cp .env.example .env           # set up environment

# if using ollama
ollama pull llama3.2           # pulling the llama3.2
ollama serve                   # start ollama server

make run                       # run app
```


## Testing

```bash
make test          # run all tests
make test-cov      # run all test with coverage report (output: htmlcov/index.html)

```

Tests use `pytest` with `unittest.mock` — no real network calls, no LLM API calls. Key test coverage:

- `RawArticle.best_content` fallback logic
- `_safe_scrape` error handling
- `fetch_all_news` document creation, empty feeds, unknown feed names, progress callbacks
- `_format_docs` structure and multi-doc separators
- `stream_answer` empty-doc fallback and token streaming
- `vectorstore` helpers when store is not initialised


## Development Commands

```bash
make dev-install   # install all dependencies including dev tools
make lint          # run ruff linter for linting checks
make format        # auto-format with black + ruff --fix
make typecheck     # mypy type check on app/ and config.py for type checks
make test          # run test suite using pytest
make test-cov      # run tests, display coverage (including missing lines) and create HTML report
make clean         # remove __pycache__, .pytest_cache and coverage files
```



## Docker Details

The `Dockerfile` uses a **multi-stage build**:

| Stage | Base | Purpose |
|---|---|---|
| `builder` | `python:3.11-slim` | Installs all pip packages into `/install` prefix |
| `runtime` | `python:3.11-slim` | Copies only the installed packages — no build tools in final image |

The app runs as a **non-root user** (`newsbot`) for security. Health checks poll `/_stcore/health` every 30 seconds.

`docker-compose.yml` defines three services:

| Service | Port | Backend | Notes |
|---|---|---|---|
| `ollama` | 11434 | — | Pulls `llama3.2` automatically on first start |
| `newsbot` | 8501 | Ollama | Depends on `ollama` being healthy |
| `newsbot-groq` | 8502 | Groq | Standalone, no Ollama dependency |




## CI/CD — GitHub Actions

`.github/workflows/ci.yml` runs on every push to `main`/`develop` and on pull requests:

| Job | Steps |
|---|---|
| `test` (Python 3.11 & 3.12) | Checkout → Install deps → `ruff check` → `black --check` → `pytest --cov` → Upload to Codecov |
| `docker` | Checkout → `docker build --target runtime` |




## RSS News Feeds

| Feed | Category |
|---|---|
| BBC News | General world news |
| Reuters World | International news |
| Reuters Tech | Technology |
| Al Jazeera | International/Middle East |
| TechCrunch | Startup & tech |
| The Verge | Consumer technology |
| Hacker News | Tech community frontpage |
| Ars Technica | In-depth tech & science |
| NASA | Space & science |
| Science Daily | Research & discoveries |

You can add custom feeds by extending the `rss_feeds` dict in `config.py` or by overriding it via environment variable.

## Component Deep-Dive

### `config.py` — Settings & Validation

Built on **Pydantic Settings** (`pydantic-settings`). All env vars are parsed, type-coerced, and validated here. The `Settings` object is instantiated once as `settings` and imported throughout app.

Key validators:
- `chunk_overlap` must be strictly less than `chunk_size`
- `chunk_size` is bounded between 1 and 8000
- `top_k` is bounded between 1 and 20

### `app/core/fetcher.py` — News Fetching Pipeline

1. **`_parse_feed()`** — parses an RSS feed via `feedparser`, strips HTML tags from titles/summaries, and returns a list of `RawArticle` dataclasses.
2. **`_scrape_article()`** — uses `requests` + `BeautifulSoup` to scrape the full article body. removes nav/footer/script noise and extracts `<p>` tags. retried automatically on `Timeout` / `ConnectionError` via `tenacity`.
3. **`fetch_all_news()`** — orchestrates fetching across all selected feeds. For each article, chunks the content with `RecursiveCharacterTextSplitter` and returns a flat list of LangChain `Document` objects with metadata (`title`, `source`, `url`, `published`, `chunk_index`).

### `app/core/vectorstore.py` — ChromaDB Integration

| Function | Purpose |
|---|---|
| `build_vectorstore(docs)` | embeds all documents and writes a fresh ChromaDB collection to disk |
| `load_existing_vectorstore()` | loads persisted collection on startup and skips re-fetching if data exists |
| `retrieve(query, top_k)` | runs similarity search and returns the top-K `Document` chunks |
| `retrieve_with_scores(query, top_k)` | same as `retrieve` but includes cosine similarity scores |
| `collection_count()` | returns the number of chunks currently stored |
| `is_ready()` | returns `True` if the vectorstore is loaded and non-empty |

Embeddings use `HuggingFaceEmbeddings` with `all-MiniLM-L6-v2` (fast, ~80MB, runs on CPU). A module-level lock (`threading.Lock`) guards concurrent writes.

### `app/core/rag.py` — LLM & RAG Chain

- **`_build_llm()`** — factory that returns an `OllamaLLM`, `ChatGroq`, or `ChatOpenAI` instance based on the active backend. all cloud backends support streaming.
- **`stream_answer()`** — builds a LangChain chain: `_PROMPT | llm | StrOutputParser()` and calls `.stream()`, yielding string tokens. falls back with error messages on config or runtime errors.
- **`_format_docs()`** — formats retrieved chunks into context block with `[Source | Title | Date]` headers and fed into prompt.

The system prompt instructs model to cite sources by name, never fabricate facts, and synthesise across multiple sources when they agree.

### `app/ui/sidebar.py` — Sidebar Controls

Renders the sidebar and returns a `SidebarState` dataclass containing:
- Selected LLM backend & model (live-switchable without restart)
- Selected RSS feeds (applied on next Refresh)
- `refresh_clicked` / `clear_clicked` boolean flags

Automatically detects if Ollama is running and lists available local models. Shows connection status badges for all backends.

### `app/ui/chat.py` — Chat Renderer

- **`render_chat_history()`** — replays the full `st.session_state.messages` list with role avatars and source expanders.
- **`render_source_expander()`** — renders a collapsible panel showing styled source cards (blue left-border) with article title, feed name, publish date, and clickable URL.
- **`docs_to_sources()`** — deduplicates retrieved docs by URL and converts them to a plain dict list for session storage.



## Tech Stack

| Layer | Library |
|---|---|
| UI | Streamlit |
| LLM orchestration | LangChain |
| Local LLM | Ollama (`langchain-ollama`) |
| Cloud LLM | Groq (`langchain-groq`), OpenAI (`langchain-openai`) |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` (`langchain-huggingface`) |
| Vector store | ChromaDB (`chromadb`) |
| RSS parsing | `feedparser` |
| Web scraping | `requests` + `BeautifulSoup4` |
| Retry logic | `tenacity` |
| Config | `pydantic-settings` |
| Logging | `loguru` |
| Linting | `ruff` + `black` |
| Testing | `pytest` + `pytest-cov` + `pytest-mock` |
