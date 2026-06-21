"""
SCRAPPYRAG - Entity Cleaning
Reads data/processed/entities.json, fixes junk/malformed entities and
normalizes entity names so near-duplicates merge into one graph node
instead of three. Run this AFTER extract_entities.py, BEFORE build_graph.py.
"""

import json
import re

IN_PATH = "data/processed/entities.json"
OUT_PATH = "data/processed/entities_cleaned.json"

ALLOWED_TYPES = {
    "Person",
    "Organization",
    "Technology",
    "Concept",
    "Product",
    "Framework",
    "Model",
    "Dataset",
    "Database",
    "ResearchPaper",
    "Regulation",
    "Law",
    "Country",
    "City",
    "Region",
    "Event",
    "Course",
    "Skill",
    "Website",
    "Group"
}
# Common type mistakes Gemini makes - map them to the allowed set
TYPE_FIXES = {
    "company": "Organization",
    "org": "Organization",
    "startup": "Organization",

    "tool": "Technology",

    "framework": "Framework",
    "library": "Framework",

    "model": "Model",
    "ai model": "Model",
    "llm": "Model",

    "dataset": "Dataset",

    "database": "Database",

    "paper": "ResearchPaper",
    "research paper": "ResearchPaper",

    "rule": "Regulation",
    "policy": "Regulation",

    "idea": "Concept",
    "topic": "Concept",
}

# Generic junk words that occasionally slip through as "entities"
JUNK_NAMES = {
    "the company",
    "this",
    "it",
    "read more",
    "click here",
    "n/a",
    "none",
    "unknown",
    "the article",
    "the model",
    "the system",
}
ALIASES = {
    "ai": "Artificial Intelligence",
    "a.i": "Artificial Intelligence",
    "artificialintelligence": "Artificial Intelligence",

    "ml": "Machine Learning",

    "llm": "Large Language Models",

    "rag": "Retrieval Augmented Generation",

    "kg": "Knowledge Graph",

    "gpt4": "GPT-4",
    "gpt 4": "GPT-4",
    "gpt-4": "GPT-4",

    "llama3": "Llama 3",
    "llama-3": "Llama 3",

    "openaiinc": "OpenAI",
    "openaillc": "OpenAI",
    "openai": "OpenAI",
}


def normalize_name_for_matching(name):
    """
    Produces a comparison key so 'LLaMA 3', 'Llama-3', and 'Llama3' are
    recognized as the same entity, even though the displayed name keeps
    its original casing/spacing. This key is NOT what gets stored - it's
    only used to detect and merge variants.
    """
    key = name.lower().strip()
    key = re.sub(r'[\s\-_.]+', '', key)   # drop spaces, hyphens, dots
    return key


def clean_entity(entity):
    """Returns a cleaned entity dict, or None if it's junk and should be dropped."""
    name = entity.get("name", "").strip()
    match_key = normalize_name_for_matching(name)

    if match_key in ALIASES:
        name = ALIASES[match_key]
    etype = entity.get("type", "").strip()
    desc = entity.get("description", "").strip()

    # Drop empty or too-short names
    if not name or len(name) < 2:
        return None

    # Drop known junk
    if name.lower() in JUNK_NAMES:
        return None

    # Drop names that are just punctuation/numbers with no letters
    if not re.search(r'[A-Za-z]', name):
        return None

    # Fix type to match allowed set
    if etype not in ALLOWED_TYPES:
        fixed = TYPE_FIXES.get(etype.lower())
        etype = fixed if fixed else "Concept"  # safe fallback

    # Truncate runaway descriptions (sign of a parsing glitch)
    if len(desc) > 300:
        desc = desc[:300].rsplit(" ", 1)[0] + "..."

    return {
        "name": name,
        "type": etype,
        "description": desc,
        "_match_key": normalize_name_for_matching(name),
    }


def build_canonical_name_map(all_entities):
    """
    For every group of entities that normalize to the same match key,
    pick ONE canonical display name (the most common variant, or the
    first one seen) so every article uses identical text for that
    entity - which is what makes Neo4j's MERGE actually deduplicate them.
    """
    groups = {}
    for e in all_entities:
        groups.setdefault(e["_match_key"], []).append(e["name"])

    canonical = {}
    for key, names in groups.items():
        # pick the most frequent spelling; ties broken by first occurrence
        counts = {}
        for n in names:
            counts[n] = counts.get(n, 0) + 1
        best = max(counts.items(), key=lambda kv: (kv[1], -names.index(kv[0])))[0]
        canonical[key] = best

    return canonical


def clean_all():
    with open(IN_PATH, "r", encoding="utf-8") as f:
        articles = json.load(f)

    # Pass 1: clean each entity, collect ALL of them (across articles) to
    # figure out canonical names for variants
    all_clean_entities = []
    for article in articles:
        cleaned = []
        for e in article.get("entities", []):
            c = clean_entity(e)
            if c:
                cleaned.append(c)
        article["_entities_clean"] = cleaned
        all_clean_entities.extend(cleaned)

    canonical_map = build_canonical_name_map(all_clean_entities)

    # Pass 2: rewrite each article's entities using canonical names, and
    # fix the relationships array to use the same canonical names so
    # source/target match the renamed entity nodes
    total_before = 0
    total_after = 0
    renamed_count = 0

    for article in articles:
        cleaned = article.pop("_entities_clean")
        total_before += len(article.get("entities", []))

        final_entities = []
        seen_names = set()
        rename_lookup = {}  # original name -> canonical name, for this article

        for e in cleaned:
            canonical_name = canonical_map[e["_match_key"]]
            if canonical_name != e["name"]:
                renamed_count += 1
            rename_lookup[e["name"]] = canonical_name
            del e["_match_key"]
            e["name"] = canonical_name

            if canonical_name not in seen_names:
                seen_names.add(canonical_name)
                final_entities.append(e)

        article["entities"] = final_entities
        total_after += len(final_entities)

        # fix relationships to use canonical names too
        fixed_rels = []
        for rel in article.get("relationships", []):
            src = rel.get("source", "").strip()
            tgt = rel.get("target", "").strip()
            rel["source"] = rename_lookup.get(src, src)
            rel["target"] = rename_lookup.get(tgt, tgt)
            # drop self-referencing or empty relationships
            if rel["source"] and rel["target"] and rel["source"] != rel["target"]:
                fixed_rels.append(rel)
        article["relationships"] = fixed_rels

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)

    print(f"Entities before cleaning: {total_before}")
    print(f"Entities after cleaning:  {total_after}")
    print(f"Names normalized to a canonical variant: {renamed_count}")
    print(f"Saved -> {OUT_PATH}")


if __name__ == "__main__":
    clean_all()
