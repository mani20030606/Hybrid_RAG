import json
import os
import re
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()

# =====================================================================
# CONFIG
# =====================================================================

INPUT_FILE = "data/processed/chunks_with_entities.json"
OUTPUT_FILE = "data/processed/relationships.json"
STATE_FILE = "data/processed/extraction_state.json"

# Active fallback chain. Add "gemini" back at the front of this list
# if you want to retry it (e.g. after a daily quota reset).
PROVIDER_ORDER = ["groq", "qwen"]

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen2.5-coder:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")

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

* Use UPPERCASE relation names

* Examples:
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

* Only use entities from the provided entity list

* Do NOT invent entities

* Do NOT invent relationships

* Return an empty list if no relationship exists

Chunk:
{chunk_text}

Entities:
{entities}
"""

# =====================================================================
# PROVIDER CLIENTS (lazily initialized so a missing key/package for an
# unused provider doesn't crash the whole script)
# =====================================================================

_gemini_model = None
_groq_client = None


def _get_gemini_model():
    global _gemini_model
    if _gemini_model is None:
        import google.generativeai as genai

        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not set in .env")
        genai.configure(api_key=api_key)
        _gemini_model = genai.GenerativeModel("gemini-2.5-flash")
    return _gemini_model


def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        from groq import Groq

        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY not set in .env")
        _groq_client = Groq(api_key=api_key)
    return _groq_client


def call_gemini(prompt):
    response = _get_gemini_model().generate_content(prompt)
    return response.text


def call_groq(prompt):
    client = _get_groq_client()
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    return response.choices[0].message.content


def call_qwen(prompt):
    payload = {
        "model": QWEN_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0},
    }
    resp = requests.post(OLLAMA_URL, json=payload, timeout=180)
    resp.raise_for_status()
    return resp.json().get("response", "")


PROVIDER_CALLS = {
    "gemini": call_gemini,
    "groq": call_groq,
    "qwen": call_qwen,
}

# =====================================================================
# RATE-LIMIT DETECTION
# =====================================================================


def is_rate_limit_error(exc):
    """
    True only for usage-limit / quota / 429-style errors.
    Anything else (bad JSON, network hiccup, etc.) is a normal failure
    and does NOT advance to the next provider.
    """
    status_code = getattr(exc, "status_code", None)
    if status_code == 429:
        return True

    response = getattr(exc, "response", None)
    if response is not None and getattr(response, "status_code", None) == 429:
        return True

    msg = str(exc).lower()
    keywords = [
        "429",
        "rate limit",
        "rate_limit",
        "ratelimit",
        "quota",
        "resource_exhausted",
        "resource has been exhausted",
        "too many requests",
    ]
    return any(k in msg for k in keywords)


# =====================================================================
# STATE (which providers are exhausted) - persisted so a restart
# resumes with the right provider instead of retrying a dead one
# =====================================================================


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"exhausted": []}


def save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def available_providers(state):
    exhausted = set(state.get("exhausted", []))
    return [p for p in PROVIDER_ORDER if p not in exhausted]


# =====================================================================
# RESULTS I/O (resume support)
# =====================================================================


def load_existing():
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
        json.dump(results, f, indent=2, ensure_ascii=False)


# =====================================================================
# VALIDATION
# =====================================================================


def validate_relationships(relationships, entities):
    entity_names = {e["name"] for e in entities}

    valid = []
    seen = set()

    for rel in relationships:
        source = rel.get("source", "").strip()
        target = rel.get("target", "").strip()
        relation = rel.get("relation", "").strip()

        if not (
            source in entity_names
            and target in entity_names
            and source != target
            and relation
        ):
            continue

        relation = relation.upper()
        key = (source.lower(), relation, target.lower())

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


# =====================================================================
# EXTRACTION
# =====================================================================


def extract_json_object(text):
    text = text.strip()
    text = text.replace("```json", "")
    text = text.replace("```", "")
    text = text.strip()

    # Models occasionally add a sentence before/after the JSON
    # ("Sure! Here's the relationships:\n{...}\nLet me know if..."),
    # which breaks a plain json.loads(). Grab the outermost {...}
    # block instead of assuming the response is pure JSON.
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)

    return text


def extract_relationships(chunk_text, entities, state):
    """
    Returns (relationships, state).
    relationships is None only when every provider is exhausted.
    """
    entity_text = [f"{e['name']} ({e['type']})" for e in entities]

    prompt = PROMPT_TEMPLATE.format(
        chunk_text=chunk_text[:5000],
        entities="\n".join(entity_text),
    )

    while True:
        providers = available_providers(state)
        if not providers:
            return None, state

        provider = providers[0]
        call_fn = PROVIDER_CALLS[provider]

        try:
            raw_text = call_fn(prompt)
            data = json.loads(extract_json_object(raw_text))
            rels = data.get("relationships", [])
            return validate_relationships(rels, entities), state

        except Exception as e:
            if is_rate_limit_error(e):
                print(f"  [!] {provider} hit its usage limit -> switching provider")
                state["exhausted"].append(provider)
                save_state(state)
                continue  # retry the SAME chunk with the next provider
            else:
                print(f"  [x] {provider} failed (non-limit error): {e}")
                return [], state  # skip this chunk's relationships, move on


# =====================================================================
# MAIN
# =====================================================================


def main():
    if "--reset-state" in sys.argv:
        if os.path.exists(STATE_FILE):
            os.remove(STATE_FILE)
        print("Provider state reset. Will retry from the top of PROVIDER_ORDER.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    results = load_existing()
    completed = {item["chunk_id"] for item in results}
    state = load_state()

    total = len(chunks)
    stopped_early = False

    for idx, chunk in enumerate(chunks):
        chunk_id = chunk["chunk_id"]

        if chunk_id in completed:
            continue

        providers = available_providers(state)
        if not providers:
            print("All providers in PROVIDER_ORDER have hit their limits.")
            print(f"Progress saved at chunk {idx + 1}/{total}. Run again later to resume.")
            stopped_early = True
            break

        print(f"[{idx + 1}/{total}] {chunk_id} (using {providers[0]})")

        relationships, state = extract_relationships(
            chunk["text"], chunk["entities"], state
        )

        if relationships is None:
            print("All providers became exhausted while processing this chunk.")
            print(f"Progress saved at chunk {idx + 1}/{total}. Run again later to resume.")
            stopped_early = True
            break

        results.append(
            {
                "chunk_id": chunk_id,
                "article_id": chunk["article_id"],
                "relationships": relationships,
            }
        )

        save_results(results)
        time.sleep(1)

    if not stopped_early:
        print()
        print("=" * 50)
        print("Relationship extraction complete")
        print(f"Saved -> {OUTPUT_FILE}")
        print("=" * 50)


if __name__ == "__main__":
    main()