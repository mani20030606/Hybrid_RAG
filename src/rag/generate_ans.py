import os
import sys

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# -------------------------------------
# Make imports work
# -------------------------------------

sys.path.append(
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            ".."
        )
    )
)

from retrieval.retriever import hybrid_retrieve
from live_search.web_search import web_search

# -------------------------------------
# Gemini Client
# -------------------------------------

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel(
    "gemini-2.5-flash"
)

# -------------------------------------
# Answer Generator
# -------------------------------------

def generate_answer(question):

    # -----------------------------
    # Hybrid Retrieval
    # -----------------------------

    retrieval_results = hybrid_retrieve(
        question
    )

    graph_context_list = retrieval_results.get(
        "graph_context",
        []
    )

    vector_context_list = retrieval_results.get(
        "vector_context",
        []
    )

    graph_context = "\n".join(
        graph_context_list
    )

    vector_context = "\n\n".join(
        vector_context_list
    )

    # -----------------------------
    # Knowledge Gap Detection
    # -----------------------------

    use_live_search = (
        len(graph_context_list) < 3
        or
        len(vector_context_list) < 3
    )

    # Force web search for trend/news queries

    trend_keywords = [
        "latest",
        "recent",
        "today",
        "2025",
        "2026",
        "trend",
        "trends",
        "evolution",
        "evolve",
        "changed",
        "change",
        "changing",
        "emerging",
        "new",
        "q1",
        "q2",
        "q3",
        "q4",
        "months",
        "weeks",
        "community",
        "communities",
        "sentiment",
        "influential",
        "regulation"
    ]

    if any(
        keyword in question.lower()
        for keyword in trend_keywords
    ):
        use_live_search = True

    web_context = ""

    # -----------------------------
    # Live Search Fallback
    # -----------------------------

    if use_live_search:

        try:

            search_results = web_search(
                question
            )

            web_context = "\n\n".join(
                [
                    result.get(
                        "body",
                        ""
                    )
                    for result in search_results
                ]
            )

        except Exception as e:

            web_context = (
                f"Live search failed: {str(e)}"
            )

    # -----------------------------
    # Prompt
    # -----------------------------

    prompt = f"""You are an AI Intelligence Analyst. Write a professional research briefing answering the user's question.

- Synthesize all information into one coherent answer; remove duplicates.
- Lead with the most important findings.
- Cover trends/changes: what changed, why it matters, supporting evidence.
- Cover people/orgs: identify key actors and roles.
- If information conflicts, present the differing viewpoints.
- Write as direct, standalone analysis — never reference how the information was gathered, where it came from, or any underlying systems/tools/data structures.
- No meta-commentary (e.g. "based on the data," "the context shows"). State findings as fact.

Question:
{question}

Knowledge Graph Data:
{graph_context}

Vector Database Data:
{vector_context}

Live Web Data:
{web_context}

Research Brief:
"""

    # -----------------------------
    # LLM Call
    # -----------------------------

    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=0.2
        )
    )

    answer = response.text

    # -----------------------------
    # Return
    # -----------------------------

    return {
        "answer": answer,
        "sources": retrieval_results.get(
            "sources",
            []
        )
    }

# -------------------------------------
# Test
# -------------------------------------

if __name__ == "__main__":

    question = "How has RAG evolved since 2025 Q3?"

    result = generate_answer(
        question
    )

    print("\n")
    print("=" * 60)
    print("FINAL ANSWER")
    print("=" * 60)
    print("\n")

    print(
        result["answer"]
    )

    print("\n")