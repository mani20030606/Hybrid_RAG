import json

INPUT_FILE = "data/processed/entities_cleaned.json"
OUTPUT_FILE = "data/processed/entities_normalized.json"


def normalize_entity_type(name, entity_type):
    """
    Rule-based semantic normalization.
    """

    name_lower = name.lower().strip()

    # ---------- MODELS ----------

    model_keywords = [
        "gpt",
        "llama",
        "gemini",
        "claude",
        "mistral",
        "qwen",
        "deepseek",
        "mixtral",
    ]

    if any(keyword in name_lower for keyword in model_keywords):
        return "Model"

    # ---------- FRAMEWORKS ----------

    framework_keywords = [
        "rag",
        "graphrag",
        "agentic rag",
        "light rag",
        "lightrag",
        "minirag",
        "videorag",
        "saferag",
        "trustrag",
    ]

    if any(keyword in name_lower for keyword in framework_keywords):
        return "Framework"

    # ---------- PRODUCTS ----------

    product_names = {
        "chatgpt",
        "vertex ai rag engine",
        "github copilot",
        "microsoft copilot",
    }

    if name_lower in product_names:
        return "Product"

    # ---------- DATABASES ----------

    database_keywords = [
        "neo4j",
        "chromadb",
        "pinecone",
        "weaviate",
        "milvus",
        "qdrant",
        "mongodb",
        "postgresql",
        "mysql",
    ]

    if any(keyword in name_lower for keyword in database_keywords):
        return "Database"

    # ---------- DATASETS ----------

    dataset_keywords = [
        "squad",
        "hotpotqa",
        "ms marco",
        "cnn/dailymail",
    ]

    if any(keyword in name_lower for keyword in dataset_keywords):
        return "Dataset"

    return entity_type


def normalize_entities():

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    changes = 0

    for chunk in chunks:

        for entity in chunk.get("entities", []):

            old_type = entity.get("type", "Concept")

            new_type = normalize_entity_type(
                entity["name"],
                old_type
            )

            if old_type != new_type:
                changes += 1

            entity["type"] = new_type

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            chunks,
            f,
            indent=2,
            ensure_ascii=False
        )

    print("=" * 50)
    print(f"Normalization complete")
    print(f"Type corrections: {changes}")
    print(f"Saved: {OUTPUT_FILE}")
    print("=" * 50)


if __name__ == "__main__":
    normalize_entities()