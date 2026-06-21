import json
import os

from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")

driver = GraphDatabase.driver(
    URI,
    auth=(USER, PASSWORD)
)

INPUT_FILE = "data/processed/entities_normalized.json"


def create_article_entity_graph(tx, chunk):

    article_id = chunk["article_id"]

    article_title = chunk.get("article_title", "")

    article_url = chunk.get("article_url", "")

    published_date = chunk.get("published_date", "")

    tx.run(
        """
        MERGE (a:Article {id:$article_id})
        SET a.title = $article_title,
            a.url = $article_url,
            a.published_date = $published_date
        """,
        article_id=article_id,
        article_title=article_title,
        article_url=article_url,
        published_date=published_date
    )

    for entity in chunk.get("entities", []):

        entity_name = entity["name"]

        entity_type = entity.get("type", "Concept")

        entity_description = entity.get(
            "description",
            ""
        )

        tx.run(
            """
            MERGE (e:Entity {name:$entity_name})

            SET e.type = $entity_type,
                e.description = $entity_description

            WITH e

            MATCH (a:Article {id:$article_id})

            MERGE (a)-[:MENTIONS]->(e)
            """,
            entity_name=entity_name,
            entity_type=entity_type,
            entity_description=entity_description,
            article_id=article_id
        )


def main():

    with open(
        INPUT_FILE,
        "r",
        encoding="utf-8"
    ) as f:

        data = json.load(f)

    with driver.session(database="neo4j") as session:

        for chunk in data:

            session.execute_write(
                create_article_entity_graph,
                chunk
            )

    print("Graph loaded successfully")

    driver.close()


if __name__ == "__main__":
    main()