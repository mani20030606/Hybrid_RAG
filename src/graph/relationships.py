import json
import os

from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")

RELATIONSHIPS_FILE = "data/processed/relationships.json"

driver = GraphDatabase.driver(
    URI,
    auth=(USER, PASSWORD)
)


def create_relationship(tx, source, relation, target):

    # Neo4j relationship names must be valid identifiers
    relation = (
        relation.upper()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("/", "_")
    )

    query = f"""
    MATCH (s:Entity {{name:$source}})
    MATCH (t:Entity {{name:$target}})
    MERGE (s)-[r:{relation}]->(t)
    """

    tx.run(
        query,
        source=source,
        target=target
    )


def main():

    with open(
        RELATIONSHIPS_FILE,
        "r",
        encoding="utf-8"
    ) as f:
        data = json.load(f)

    loaded = 0
    skipped = 0

    with driver.session(database="neo4j") as session:

        for chunk in data:

            for rel in chunk.get("relationships", []):

                source = rel.get("source", "").strip()
                relation = rel.get("relation", "").strip()
                target = rel.get("target", "").strip()

                if not source or not relation or not target:
                    skipped += 1
                    continue

                try:
                    session.execute_write(
                        create_relationship,
                        source,
                        relation,
                        target
                    )
                    loaded += 1

                except Exception as e:
                    print(
                        f"Failed: {source} - {relation} -> {target}"
                    )
                    print(e)
                    skipped += 1

    driver.close()

    print("\n========================")
    print(f"Relationships Loaded : {loaded}")
    print(f"Relationships Skipped: {skipped}")
    print("========================")


if __name__ == "__main__":
    main()