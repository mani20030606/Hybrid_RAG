# ScrappyRAG — Hybrid GraphRAG System

A framework-free **Retrieval-Augmented Generation (RAG)** system that combines **Knowledge Graphs (Neo4j)** and **Vector Search (ChromaDB)** to deliver context-rich, multi-source answers. Built entirely from scratch in Python — no LangChain, no LlamaIndex — to demonstrate complete control over retrieval logic, graph traversal, and context fusion.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Why No Framework?](#why-no-framework)
- [Tech Stack](#tech-stack)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
- [Usage](#usage)
- [Tech Stack Keywords](#tech-stack-keywords)
- [License](#license)

---

## Overview

This project implements a **Hybrid GraphRAG pipeline** — it ingests raw web articles and documents, builds both a **knowledge graph** and a **vector index** from them, and answers user queries by fusing context retrieved from both sources. A lightweight live web search step adds fresh, real-time information when local knowledge falls short.

Core capabilities:
- Entity & relationship extraction to build a structured knowledge graph
- Semantic embedding & vector search for unstructured similarity retrieval
- Hybrid retrieval that merges graph traversal results with vector search results
- LLM-powered answer generation grounded in fused context
- A Streamlit chat interface for interaction and retrieval visualization

---

## Architecture

```
                              ┌─────────────────────┐
                              │   Web Articles /     │
                              │   Raw Data Sources   │
                              └──────────┬───────────┘
                                         │
                                         ▼
                              ┌─────────────────────┐
                              │    Data Cleaning      │
                              └──────────┬───────────┘
                                         │
                                         ▼
                              ┌─────────────────────┐
                              │    Text Chunking      │
                              └──────────┬───────────┘
                                         │
                    ┌────────────────────┴────────────────────┐
                    │                                         │
                    ▼                                         ▼
        ┌─────────────────────┐                   ┌─────────────────────┐
        │ Entity Extraction    │                   │ Embedding Creation   │
        │ (Ollama Qwen 2.5 3B  │                   │ (all-MiniLM-L6-v2)   │
        │  — local)             │                   └──────────┬───────────┘
        └──────────┬───────────┘                               │
                    │                                         ▼
                    ▼                               ┌─────────────────────┐
        ┌─────────────────────┐                   │  ChromaDB Vector    │
        │   Deduplication       │                   │      Store           │
        └──────────┬───────────┘                   └──────────┬───────────┘
                    │                                         │
                    ▼                                         │
        ┌─────────────────────┐                               │
        │  Relationship         │                               │
        │  Extraction            │                               │
        └──────────┬───────────┘                               │
                    │                                         │
                    ▼                                         │
        ┌─────────────────────┐                               │
        │  Neo4j Knowledge      │                               │
        │      Graph             │                               │
        └──────────┬───────────┘                               │
                    │                                         │
                    └────────────────────┬────────────────────┘
                                         ▼
                              ┌─────────────────────┐
                              │  Hybrid Retrieval      │
                              │  (Graph + Vector)      │
                              └──────────┬───────────┘
                                         ▼
                              ┌─────────────────────┐
                              │   Context Fusion       │
                              │ (+ live web search      │
                              │   via Tavily/DDG)        │
                              └──────────┬───────────┘
                                         ▼
                              ┌─────────────────────┐
                              │  Answer Generation     │
                              │  (Groq + Gemini)        │
                              └──────────┬───────────┘
                                         ▼
                              ┌─────────────────────┐
                              │    Final Answer         │
                              │  (Streamlit Interface)  │
                              └─────────────────────┘
```

---

## Why No Framework?

This project was **intentionally built without high-level orchestration frameworks** like LangChain or LlamaIndex. The entire pipeline — chunking, extraction, graph construction, retrieval, and fusion — is implemented manually in Python.

**Custom pipeline flow:**

```
User Query → Hybrid Retriever → Neo4j Graph Search → ChromaDB Vector Search
→ Live Web Search → Context Fusion → LLM Answer Generation → Streamlit Interface
```

**Why this approach:**
- Full control over retrieval logic and ranking
- Custom graph traversal strategies tailored to the data
- Flexible, transparent context fusion (not hidden behind abstractions)
- Deeper, demonstrable understanding of GraphRAG internals
- No dependency on framework release cycles or breaking changes
- Showcases end-to-end AI systems engineering rather than library usage

---

## Tech Stack

### Language
- **Python 3.x**

### Large Language Models (LLMs)

| Model | Role | Notes |
|---|---|---|
| **Ollama – Qwen 2.5 3B** | Entity Extraction | Runs locally, no API cost |
| **Groq** | Answer Generation | Used post-retrieval for fast, cost-efficient generation |
| **Google Gemini** | Answer Generation | Used post-retrieval alongside Groq for final responses |

> Relationship extraction and knowledge graph construction are handled by the **Neo4j** layer as part of graph building, rather than by a separate LLM call.

### Embedding Model
- **all-MiniLM-L6-v2** (via Sentence Transformers, loaded from [Hugging Face](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2))
- Purpose: converts text chunks into vector embeddings for semantic similarity search

### Vector Database
- **ChromaDB** — stores embeddings and performs vector similarity search to retrieve semantically relevant chunks
- Persisted locally at `vectors/chroma_data/`

### Graph Database
- **Neo4j** — stores entities and relationships, builds the knowledge graph, and handles graph traversal for contextual retrieval
- Query language: **Cypher**

### Web Services & Live Retrieval
- **Tavily API** — real-time web search and fallback retrieval when local knowledge is insufficient
- **DuckDuckGo** — used as a supplementary source for extra live data after the hybrid retrieval step
- **BeautifulSoup**, **Requests**, **PDFPlumber**, **PyPDF2** — content extraction, parsing, and cleaning for web pages and PDFs feeding into the pipeline

### Retrieval Architecture
- **Vector Retrieval:** semantic search, embedding search, similarity search
- **Graph Retrieval:** Neo4j traversal, Cypher queries, knowledge graph search
- **Hybrid Retrieval:** graph search + vector search → context fusion → retrieval ranking

### Frontend
- **Streamlit** — chat interface, retrieval visualization, user interaction layer

### Environment & Configuration
- Python virtual environment (`venv`)
- `dotenv` (`.env`) for configuration and API keys

### Development Tools
- Visual Studio Code
- Git / GitHub
- Docker (Neo4j containerization)

### AI Concepts Implemented
Retrieval-Augmented Generation (RAG), GraphRAG, Hybrid Retrieval, Knowledge Graphs, Semantic Search, Embeddings, LLM Orchestration, Context Fusion, Entity Linking, Relationship Extraction.

---

## How It Works

1. **Ingestion** — Web articles and documents are scraped/parsed, cleaned, and split into chunks.
2. **Dual Processing** — Each chunk is processed in parallel:
   - Entities are extracted locally via **Ollama Qwen 2.5 3B**, deduplicated, and relationships are derived and loaded into **Neo4j** as a knowledge graph.
   - Chunks are embedded using **all-MiniLM-L6-v2** and stored in **ChromaDB**.
3. **Query Time** — A user query triggers **Hybrid Retrieval**: Neo4j is traversed for graph-based context while ChromaDB is searched for semantically similar chunks.
4. **Context Fusion** — Retrieved graph and vector context is merged and ranked. A live web search (Tavily, with DuckDuckGo as a minor supplementary source) tops up the context with fresh information if needed.
5. **Answer Generation** — The fused context is passed to **Groq** and **Gemini** to generate the final, grounded answer.
6. **Presentation** — The answer and retrieval trace are displayed in the **Streamlit** chat interface.

---

## Project Structure

```
SCRAPPYRAG/
│
├── data/                              # Raw and processed source documents
│
├── src/
│   │
│   ├── graph/                        # Knowledge graph construction
│   │   ├── build_graph.py
│   │   ├── extract_relationships.py
│   │   ├── merge_chunks_entities.py
│   │   ├── normalize.py
│   │   ├── relationships.py
│   │   └── schema.py
│   │
│   ├── ingestion/                    # Scraping, cleaning, chunking, entity extraction
│   │   ├── scraper.py
│   │   ├── clean_articles.py
│   │   ├── chunk_articles.py
│   │   ├── extract_entities.py       # Ollama Qwen 2.5 3B
│   │   └── clean_entities.py
│   │
│   ├── live_search/                  # Live web search fallback
│   │   └── web_search.py             # Tavily + DuckDuckGo
│   │
│   ├── rag/                          # Answer generation
│   │   └── generate_ans.py           # Groq + Gemini
│   │
│   ├── retrieval/                    # Hybrid retrieval logic
│   │   └── retriever.py
│   │
│   ├── ui/                           # Streamlit interface
│   │   └── app.py
│   │
│   └── vectorss/                     # Embeddings & vector store
│       ├── embed_articles.py         # all-MiniLM-L6-v2
│       └── build_vector_store.py     # ChromaDB
│
├── tests/
│   ├── groq_test.py
│   ├── test_gemini.py
│   └── test_qwen.py
│
├── vectors/
│   └── chroma_data/                  # Persisted ChromaDB store
│       └── chroma.sqlite3
│
├── venv/
├── .env
├── .gitignore
└── requirements.txt
```

---

## Setup & Installation

### Prerequisites
- Python 3.x
- [Docker](https://www.docker.com/) (used to run Neo4j)
- [Ollama](https://ollama.com/) installed locally with the `qwen2.5:3b` model pulled
- API keys for **Gemini**, **Groq**, and **Tavily**

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/SCRAPPYRAG.git
cd SCRAPPYRAG
```

### 2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

### 3. Pull the local Ollama model
```bash
ollama pull qwen2.5:3b
```

### 4. Configure environment variables
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key

NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_neo4j_password

OLLAMA_BASE_URL=http://localhost:11434
```

### 6. Start Neo4j with Docker
```bash
docker run -d \
  --name neo4j-graphrag \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your_neo4j_password \
  neo4j:latest
```
Once running, the Neo4j browser is available at `http://localhost:7474`, and the Bolt connection at `bolt://localhost:7687` matches the `.env` values above.

---

## Usage

### Run the ingestion & graph/vector build pipeline
Run these in order to take raw articles through to a queryable graph + vector store. (Adjust order if your scripts call each other internally.)

```bash
# 1. Scrape & clean source articles
python src/ingestion/scraper.py
python src/ingestion/clean_articles.py
python src/ingestion/chunk_articles.py

# 2. Entity extraction & cleanup (Ollama Qwen 2.5 3B)
python src/ingestion/extract_entities.py
python src/ingestion/clean_entities.py

# 3. Build the knowledge graph (Neo4j)
python src/graph/build_graph.py

# 4. Generate embeddings & build the vector store (ChromaDB)
python src/vectorss/embed_articles.py
python src/vectorss/build_vector_store.py
```

### Launch the chat interface
```bash
streamlit run src/ui/app.py
```

Then open the local URL Streamlit provides and start querying. The interface shows the generated answer along with the retrieval trace (graph hits + vector hits).

### Run API_KEY tests
```bash
pytest tests/
```

---

## Tech Stack Keywords

`Python` `GraphRAG` `Neo4j` `ChromaDB` `Gemini API` `Groq API` `Ollama` `Qwen 2.5` `all-MiniLM-L6-v2` `Sentence Transformers` `Tavily` `DuckDuckGo` `Streamlit` `Knowledge Graphs` `Vector Search` `Hybrid Retrieval` `Cypher` `BeautifulSoup` `PDFPlumber` `PyPDF2` `Semantic Search` `Entity Extraction` `Relationship Extraction` `Git` `GitHub` `dotenv`

---

## License

This project is licensed under the [MIT License](LICENSE) — update if a different license applies.