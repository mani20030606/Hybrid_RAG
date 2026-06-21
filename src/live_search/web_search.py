from duckduckgo_search import DDGS

def web_search(query, max_results=5):

    with DDGS() as ddgs:
        results = list(
            ddgs.text(
                query,
                max_results=max_results
            )
        )

    return results