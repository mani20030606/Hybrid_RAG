import os
import chromadb

from neo4j import GraphDatabase
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

load_dotenv()

# =====================================
# NEO4J
# =====================================

URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")

driver = GraphDatabase.driver(
    URI,
    auth=(USER, PASSWORD)
)

# =====================================
# CHROMADB
# =====================================

EMBED_MODEL = "all-MiniLM-L6-v2"

embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name=EMBED_MODEL
)

chroma_client = chromadb.PersistentClient(
    path="vectors/chroma_data"
)

collection = chroma_client.get_collection(
    name="rag_intelligence",
    embedding_function=embed_fn
)

# =====================================
# GRAPH RETRIEVAL
# =====================================

def retrieve_from_graph(entity_name):

    query = """
    MATCH (e:Entity {name:$entity})
    OPTIONAL MATCH (e)-[r]-(neighbor)

    RETURN e.name AS entity,
           type(r) AS relationship,
           neighbor.name AS neighbor

    LIMIT 20
    """

    with driver.session(database="neo4j") as session:

        result = session.run(
            query,
            entity=entity_name
        )

        return result.data()

# =====================================
# VECTOR RETRIEVAL
# =====================================

def retrieve_from_chroma(query_text):

    results = collection.query(
        query_texts=[query_text],
        n_results=10
    )

    return results

# =====================================
# HYBRID RETRIEVAL
# =====================================

def hybrid_retrieve(query):

    graph_results = retrieve_from_graph(
        "GraphRAG"
    )

    graph_context = []

    for row in graph_results:

        relationship = row.get("relationship")
        neighbor = row.get("neighbor")

        if relationship and neighbor:

            graph_context.append(
                f"GraphRAG {relationship} {neighbor}"
            )

    chroma_results = retrieve_from_chroma(
        query
    )

    vector_context = []
    source_titles = []

    documents = chroma_results["documents"][0]
    metadatas = chroma_results["metadatas"][0]

    for doc, meta in zip(documents, metadatas):

        vector_context.append(doc)

        source_titles.append(
            meta.get("title", "Unknown Source")
        )

    return {
        "graph_context": graph_context,
        "vector_context": vector_context,
        "sources": source_titles
    }

# =====================================
# TEST
# =====================================

if __name__ == "__main__":

    query = "What is GraphRAG?"

    results = hybrid_retrieve(query)

    print("\n" + "=" * 60)
    print("GRAPH CONTEXT")
    print("=" * 60)

    for item in results["graph_context"]:
        print(item)

    print("\n" + "=" * 60)
    print("VECTOR CONTEXT")
    print("=" * 60)

    for i, doc in enumerate(
        results["vector_context"],
        start=1
    ):

        print(f"\nChunk {i}")

        print(doc[:300])

        print("-" * 60)

    print("\n" + "=" * 60)
    print("SOURCES")
    print("=" * 60)

    for i, source in enumerate(
        results["sources"],
        start=1
    ):
        print(f"{i}. {source}")

    driver.close()