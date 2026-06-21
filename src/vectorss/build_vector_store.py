"""
build_vector_store.py
----------------------
Embeds chunks from data/processed/chunks.json (or chunks_with_entities.json)
into a persistent ChromaDB collection.

Run from project root:
    venv\\Scripts\\python.exe vectors\\build_vector_store.py
"""

import json
import os
import sys
import chromadb
from chromadb.utils import embedding_functions

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------
CHUNKS_FILE = "data/processed/chunks_with_entities.json"          # change to chunks_with_entities.json if you want entity metadata
CHROMA_PATH = "vectors/chroma_data"                  # persistent storage location
COLLECTION_NAME = "rag_intelligence"
EMBED_MODEL = "all-MiniLM-L6-v2"                     # 384-dim, fast, good default
BATCH_SIZE = 100


def load_chunks(path: str) -> list[dict]:
    if not os.path.exists(path):
        print(f"ERROR: {path} not found. Run this script from the project root.")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"Loaded {len(data)} chunks from {path}")
    return data


def build_metadata(chunk: dict) -> dict:
    """
    Chroma metadata values must be str, int, float, or bool (no None, no nested dicts/lists).
    We flatten and clean here.
    """
    meta = {
        "article_id": chunk.get("article_id", ""),
        "title": chunk.get("title", "")[:500],   # keep titles bounded
        "url": chunk.get("url", ""),
        "source": chunk.get("source", ""),
        "author": chunk.get("author", ""),
        "published_date": chunk.get("published_date", ""),
        "time_window": chunk.get("time_window", ""),
    }

    # If this is the entity-enriched file, flatten entity names into a comma-joined string
    # (Chroma metadata can't store lists, so this is the standard workaround)
    if "entities" in chunk and isinstance(chunk["entities"], list):
        entity_names = [e.get("name", e) if isinstance(e, dict) else str(e) for e in chunk["entities"]]
        meta["entities"] = ", ".join(entity_names)[:1000]

    return meta


def main():
    chunks = load_chunks(CHUNKS_FILE)

    print(f"Initializing persistent ChromaDB client at: {CHROMA_PATH}")
    client = chromadb.PersistentClient(path=CHROMA_PATH)

    print(f"Loading embedding model: {EMBED_MODEL} (first run will download it)")
    embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBED_MODEL)

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},
    )

    existing_count = collection.count()
    print(f"Collection '{COLLECTION_NAME}' currently has {existing_count} items.")

    ids, documents, metadatas = [], [], []

    for chunk in chunks:
        chunk_id = chunk.get("chunk_id")
        text = chunk.get("text", "").strip()

        if not chunk_id or not text:
            continue  # skip malformed entries

        ids.append(chunk_id)
        documents.append(text)
        metadatas.append(build_metadata(chunk))

    print(f"Prepared {len(ids)} valid chunks for embedding.")

    # Batch insert to avoid overloading memory / API limits
    total_added = 0
    for i in range(0, len(ids), BATCH_SIZE):
        batch_ids = ids[i:i + BATCH_SIZE]
        batch_docs = documents[i:i + BATCH_SIZE]
        batch_meta = metadatas[i:i + BATCH_SIZE]

        collection.upsert(
            ids=batch_ids,
            documents=batch_docs,
            metadatas=batch_meta,
        )
        total_added += len(batch_ids)
        print(f"  -> upserted batch {i // BATCH_SIZE + 1}: {total_added}/{len(ids)} chunks")

    print(f"\nDone. Collection '{COLLECTION_NAME}' now has {collection.count()} items.")

    # Quick sanity check query
    print("\n--- Sanity check query ---")
    test_query = "What is retrieval augmented generation?"
    results = collection.query(query_texts=[test_query], n_results=3)
    for idx, (doc, meta, dist) in enumerate(zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    )):
        print(f"\n[{idx+1}] distance={dist:.4f} | title={meta.get('title')}")
        print(f"    {doc[:150]}...")


if __name__ == "__main__":
    main()