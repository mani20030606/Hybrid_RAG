import json

CHUNKS_FILE = "data/processed/chunks.json"
ENTITIES_FILE = "data/processed/entities_normalized.json"

OUTPUT_FILE = "data/processed/chunks_with_entities.json"


def main():

    with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    with open(ENTITIES_FILE, "r", encoding="utf-8") as f:
        entities = json.load(f)

    chunk_lookup = {
        c["chunk_id"]: c
        for c in chunks
    }

    merged = []

    matched = 0

    for item in entities:

        chunk_id = item["chunk_id"]

        if chunk_id not in chunk_lookup:
            continue

        chunk = chunk_lookup[chunk_id]

        merged.append(
            {
                "chunk_id": chunk_id,
                "article_id": item["article_id"],
                "title": chunk.get("title", ""),
                "text": chunk.get("text", ""),
                "entities": item.get("entities", [])
            }
        )

        matched += 1

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            merged,
            f,
            indent=2,
            ensure_ascii=False
        )

    print(f"Merged chunks: {matched}")
    print(f"Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()