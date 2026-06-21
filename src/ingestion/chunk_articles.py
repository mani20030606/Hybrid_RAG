import json
import os

INPUT_FILE = "data/processed/articles_cleaned.json"
OUTPUT_FILE = "data/processed/chunks.json"

CHUNK_SIZE = 500
OVERLAP = 100


def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=OVERLAP):
    words = text.split()

    chunks = []

    start = 0

    while start < len(words):
        end = start + chunk_size

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def create_chunks():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        articles = json.load(f)

    all_chunks = []

    for article in articles:

        article_id = article.get("id")
        title = article.get("title", "")
        content = article.get("content", "")

        chunks = chunk_text(content)

        for idx, chunk in enumerate(chunks):

            chunk_obj = {
                "chunk_id": f"{article_id}_chunk_{idx+1}",
                "article_id": article_id,
                "title": title,
                "text": chunk,

                # metadata
                "url": article.get("url"),
                "source": article.get("source"),
                "author": article.get("author"),
                "published_date": article.get("published_date"),
                "time_window": article.get("time_window"),
            }

            all_chunks.append(chunk_obj)

    os.makedirs("data/processed", exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, indent=2, ensure_ascii=False)

    print(f"Created {len(all_chunks)} chunks")
    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    create_chunks()