import ollama

prompt = """
You are an entity extraction system.

Return ONLY valid JSON.

Schema:

{
  "entities": [
    {
      "name": "entity name",
      "type": "Person|Organization|Technology|Framework|Concept|Product"
    }
  ]
}

Text:
GraphRAG uses Neo4j and vector retrieval.

Output:
"""

response = ollama.chat(
    model="qwen2.5-coder:3b",
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)

print(response["message"]["content"])