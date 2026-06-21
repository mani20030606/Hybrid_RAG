import json
import os
import re
import time

import ollama

INPUT_FILE = "data/processed/chunks_with_entities.json"
OUTPUT_FILE = "data/processed/relationships.json"

QWEN_MODEL = "qwen2.5-coder:3b"

PROMPT_TEMPLATE = """
You are an expert knowledge graph extraction system.

Given:

1. A chunk of text
2. A list of entities already extracted from that chunk

Extract ONLY relationships that are explicitly supported by the text.

Return ONLY valid JSON.

Format:

{{
  "relationships": [
    {{
      "source": "",
      "relation": "",
      "target": ""
    }}
  ]
}}

Rules:

- Use UPPERCASE relation names

Examples:
CREATED
DEVELOPED
USES
IMPLEMENTS
SUPPORTS
IMPROVES
TRAINED_ON
PART_OF
COMPARES
INTRODUCED

- Only use entities from the provided entity list
- Do NOT invent entities
- Do NOT invent relationships
- Return an empty list if no relationship exists

Chunk:
{chunk_text}

Entities:
{entities}
"""


def call_qwen(prompt):
    response = ollama.chat(
        model=QWEN_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        options={
            "temperature": 0
        }
    )

    return response["message"]["content"]


def extract_json_object(text):
    text = text.strip()

    text = text.replace("```json", "")
    text = text.replace("```", "")
    text = text.strip()

    match = re.search(r"\{.*\}", text, re.DOTALL)

    if match:
        return match.group(0)

    return '{"relationships": []}'


def validate_relationships(relationships, entities):
    entity_names = {e["name"] for e in entities}

    valid = []
    seen = set()

    for rel in relationships:

        source = rel.get("source", "").strip()
        target = rel.get("target", "").strip()
        relation = rel.get("relation", "").strip().upper()

        if (
            source not in entity_names
            or target not in entity_names
            or source == target
            or not relation
        ):
            continue

        key = (
            source.lower(),
            relation,
            target.lower()
        )

        if key in seen:
            continue

        seen.add(key)

        valid.append(
            {
                "source": source,
                "relation": relation,
                "target": target,
            }
        )

    return valid


def load_existing_results():
    if not os.path.exists(OUTPUT_FILE):
        return []

    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_results(results):
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(
            results,
            f,
            indent=2,
            ensure_ascii=False,
        )


def extract_relationships(chunk_text, entities):

    entity_text = [
        f"{e['name']} ({e['type']})"
        for e in entities
    ]

    prompt = PROMPT_TEMPLATE.format(
        chunk_text=chunk_text[:2500],
        entities="\n".join(entity_text),
    )

    try:

        raw_text = call_qwen(prompt)

        data = json.loads(
            extract_json_object(raw_text)
        )

        relationships = data.get(
            "relationships",
            []
        )

        return validate_relationships(
            relationships,
            entities,
        )

    except Exception as e:

        print(f"Relationship extraction failed: {e}")

        return []


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    results = load_existing_results()

    completed = {
        item["chunk_id"]
        for item in results
    }

    print(f"Already processed: {len(completed)}")

    total = len(chunks)

    for idx, chunk in enumerate(chunks):

        chunk_id = chunk["chunk_id"]

        if chunk_id in completed:
            continue

        print(
            f"[{idx+1}/{total}] "
            f"{chunk_id}"
        )

        relationships = extract_relationships(
            chunk["text"],
            chunk["entities"]
        )

        results.append(
            {
                "chunk_id": chunk_id,
                "article_id": chunk["article_id"],
                "relationships": relationships,
            }
        )

        save_results(results)

        print(
            f"Relationships Found: "
            f"{len(relationships)}"
        )

        time.sleep(0.5)

    print("\n" + "=" * 50)
    print("Relationship extraction complete")
    print(f"Saved -> {OUTPUT_FILE}")
    print("=" * 50)


if __name__ == "__main__":
    main()