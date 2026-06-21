"""
SCRAPPYRAG - Web Ingestion Pipeline
Uses Tavily for search/discovery and Crawl4AI for content extraction.
Saves everything to data/raw/articles_raw.json
"""

import os
import json
import time
import re
from urllib.parse import urlparse
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
RAW_DATA_DIR = "data/raw"

SEARCH_QUERIES = [
    "RAG retrieval augmented generation systems 2025",
    "open source LLMs large language models community",
    "AI safety concerns artificial intelligence risks",
    "AI regulation policy government artificial intelligence",
    "vector databases semantic search production",
    "knowledge graphs AI applications",
    "RAG retrieval augmented generation site:reddit.com/r/MachineLearning/comments",
    "open source LLMs site:reddit.com/r/LocalLLaMA/comments",
    "AI safety risks discussion site:reddit.com/comments",
    "AI regulation policy opinion site:reddit.com/comments",
    "vector database semantic search site:reddit.com/comments",
    "knowledge graph AI site:reddit.com/comments",
]

TIME_WINDOWS = [
    {"name": "Q1_2025", "start": "2025-01-01", "end": "2025-03-31"},
    {"name": "Q2_Q3_2025", "start": "2025-04-01", "end": "2025-09-30"},
    {"name": "Q4_2025_Q1_2026", "start": "2025-10-01", "end": "2026-03-31"},
]


def extract_reddit_author(content, url):
    if "reddit.com" not in url:
        return None
    match = re.search(r"u/([A-Za-z0-9_-]{3,20})", content)
    if match:
        return f"u/{match.group(1)}"
    return None


def extract_author(content, url, title):
    reddit_author = extract_reddit_author(content, url)
    if reddit_author:
        return reddit_author

    byline_match = re.search(
        r"(?:By|Author:|Written by)\s+([A-Z][a-zA-Z\.]+(?:\s+[A-Z][a-zA-Z\.]+){0,3})",
        content[:1000]
    )
    if byline_match:
        return byline_match.group(1).strip()

    domain = urlparse(url).netloc.replace("www.", "")
    return domain


def search_tavily(client, query, start_date, end_date, max_results=5):
    try:
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_answer=False,
            include_raw_content=True,
        )
        results = []
        for r in response.get("results", []):
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("raw_content") or r.get("content", ""),
                "score": r.get("score", 0),
                "published_date": r.get("published_date", start_date),
            })
        return results
    except Exception as e:
        print(f"  Tavily error for '{query}': {e}")
        return []


def scrape_all():
    os.makedirs(RAW_DATA_DIR, exist_ok=True)
    client = TavilyClient(api_key=TAVILY_API_KEY)
    all_articles = []
    seen_urls = set()

    for window in TIME_WINDOWS:
        print(f"\nTime window: {window['name']} ({window['start']} to {window['end']})")
        for query in SEARCH_QUERIES:
            print(f"  Searching: {query}")
            results = search_tavily(
                client, query,
                window["start"], window["end"],
                max_results=5
            )
            for r in results:
                if r["url"] in seen_urls:
                    continue
                if "youtube.com" in r["url"] or "youtu.be" in r["url"]:
                    continue
                seen_urls.add(r["url"])

                is_reddit = "reddit.com" in r["url"]
                author = extract_author(r["content"], r["url"], r["title"])

                article = {
                    "id": f"art_{len(all_articles)+1}",
                    "title": r["title"],
                    "url": r["url"],
                    "content": r["content"],
                    "author": author,
                    "is_reddit": is_reddit,
                    "published_date": r["published_date"],
                    "time_window": window["name"],
                    "query_topic": query,
                    "score": r["score"],
                    "comments": [],
                    "source": "reddit" if is_reddit else "web",
                }
                all_articles.append(article)
                print(f"    Saved: [{article['source']}] {r['title'][:50]} | author: {author}")

            time.sleep(1)

    out_path = os.path.join(RAW_DATA_DIR, "articles_raw.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_articles, f, indent=2, ensure_ascii=False)

    print(f"\nDone. {len(all_articles)} articles saved to {out_path}")
    reddit_count = sum(1 for a in all_articles if a["is_reddit"])
    print(f"Reddit articles: {reddit_count} | Web articles: {len(all_articles) - reddit_count}")


if __name__ == "__main__":
    scrape_all()