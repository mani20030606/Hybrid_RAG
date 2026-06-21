import json
import re

REMOVE_PATTERNS = [
    "Navigation Menu",
    "Sign Up",
    "Log In",
    "Go to Reddit Home",
    "Open menu",
    "Promoted",
    "Sort by:",
    "Skip to content",
    "Footer",
    "Report issue for preceding element",
    "Report Issue",
    "Report GitHub Issue",
    "Submit without GitHub",
    "Submit in GitHub",
]

# Phrases that signal cookie/consent boilerplate - if a chunk contains
# 2+ of these, it's almost certainly boilerplate, not real content.
NOISE_MARKERS = [
    "cookie", "consent", "gdpr", "privacy policy", "we use cookies",
    "necessary cookies", "marketing cookies", "statistic cookies",
    "preference cookies", "storage duration", "http cookie",
    "local storage", "indexeddb", "this website uses",
]


def strip_arxiv_breadcrumb_trails(text):
    """
    ArXiv's HTML renderer repeats a '<Section Title> -> <Paper Title>")'
    breadcrumb after nearly every table-of-contents line and inline
    citation. Stripped via regex since the exact title varies per article.
    """
    return re.sub(r'[A-Za-z0-9,:\-\' ]{10,120}"\)', ' ', text)


def strip_references_section(text):
    """
    Academic papers ending with a '## References' heading get cut there -
    citation lists are noise for entity extraction.
    """
    match = re.search(r'#+\s*References\b', text)
    if match:
        return text[:match.start()]
    return text


def strip_footnote_citation_runs(text):
    """
    Handles flat numbered citation runs like '1 See [...]( 2 See [...](
    3 See [...](' that don't use a '## References' heading (common in
    law-firm/policy-tracker articles). If 5+ such markers appear, cut
    from the first one onward.
    """
    matches = list(re.finditer(r'\b\d{1,3}\s+See\s+\[', text))
    if len(matches) >= 5:
        return text[:matches[0].start()]
    return text


def strip_cookie_blocks(text):
    """
    Remove cookie-consent boilerplate. Handles both paragraph-separated
    cookie text AND continuous runs with no blank lines, via a fallback
    that finds the densest cluster of cookie-marker hits and cuts it.
    """
    chunks = re.split(r"\n{2,}|\* {3}", text)
    kept = []
    for chunk in chunks:
        lower = chunk.lower()
        noise_hits = sum(1 for marker in NOISE_MARKERS if marker in lower)
        if noise_hits >= 2:
            continue
        kept.append(chunk)
    text = "\n\n".join(kept)

    # Fallback: cookie text with no paragraph breaks to isolate it
    lower_full = text.lower()
    marker_positions = []
    for marker in NOISE_MARKERS:
        marker_positions.extend(
            m.start() for m in re.finditer(re.escape(marker), lower_full)
        )
    if len(marker_positions) >= 4:
        marker_positions.sort()
        start = marker_positions[0]
        end = marker_positions[-1] + 200
        text = text[:start] + text[min(end, len(text)):]
    return text


def find_real_content_start(text):
    """
    Cookie banners/nav menus almost always appear before the first
    real markdown heading. Cut everything before the second occurrence
    of a level-1 heading if it appears within the first 3000 chars.
    """
    headings = list(re.finditer(r"^#\s+.+$", text, re.MULTILINE))
    if len(headings) >= 2:
        for h in headings[1:]:
            if h.start() < 3000:
                return text[h.start():]
    return text


def remove_duplicate_paragraphs(text):
    """
    Generic fix for repeated bios/nav/footer blocks (e.g. a sprint-campaign
    author bio or partner contact block repeated 3-5 times on one page).
    Keeps only the FIRST occurrence of any paragraph-like chunk over 40
    chars; drops exact repeats. Catches repetition regardless of source.
    """
    chunks = re.split(r"\n{2,}", text)
    seen = set()
    kept = []
    for chunk in chunks:
        normalized = re.sub(r"\s+", " ", chunk).strip().lower()
        if len(normalized) > 40:
            if normalized in seen:
                continue
            seen.add(normalized)
        kept.append(chunk)
    return "\n\n".join(kept)


def strip_dangling_links(text):
    """
    Removes broken markdown link stubs like '[Text](' with no closing
    paren/URL - leftover from imperfect HTML-to-markdown conversion.
    Keeps the visible text, drops the dangling syntax.
    """
    text = re.sub(r'\[([^\]]{1,100})\]\(\s', r'\1 ', text)
    text = re.sub(r'\[([^\]]{1,100})\]\("', r'\1 ', text)
    return text


def clean_article_content(text):
    # Step 1: cut banner/nav clutter before real content starts
    text = find_real_content_start(text)

    # Step 2: remove repeated bio/nav/footer blocks anywhere in the doc
    text = remove_duplicate_paragraphs(text)

    # Step 3: remove cookie-consent text, including paragraph-less runs
    text = strip_cookie_blocks(text)

    # Step 4: cut academic references section if present (heading style)
    text = strip_references_section(text)

    # Step 5: cut flat numbered footnote runs (law-firm/policy style)
    text = strip_footnote_citation_runs(text)

    # Step 6: remove ArXiv breadcrumb/title-echo artifacts
    text = strip_arxiv_breadcrumb_trails(text)

    # Step 7: remove known noise phrases
    for pattern in REMOVE_PATTERNS:
        text = text.replace(pattern, "")

    # Step 8: remove URLs
    text = re.sub(r"http[s]?://\S+", "", text)

    # Step 9: remove markdown image syntax ![alt](url)
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)

    # Step 10: remove dangling/broken markdown links [text]( with no close
    text = strip_dangling_links(text)

    # Step 11: remove complete markdown links, keep visible text
    text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)

    # Step 12: remove table separator rows like |---|---|
    text = re.sub(r"\|[\s-]+\|", " ", text)

    # Step 13: remove stray pipe characters
    text = re.sub(r"\|+", " ", text)

    # Step 14: remove long dash separators
    text = re.sub(r"-{3,}", " ", text)

    # Step 15: collapse all whitespace
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r'contentReference\[:\d+\]','',text)
    text = re.sub(r"\s+", " ", text).strip()    
    # Remove PDF navigation breadcrumbs
    text = re.sub(r'"In .*?"', '', text)

    # Remove figure navigation artifacts
    text = re.sub(r'Figure\s+\d+\s+‣[^\n]*', '', text)
    return text


def clean_all():
    with open("data/raw/articles_raw.json", "r", encoding="utf-8") as f:
        articles = json.load(f)

    print(f"Loaded {len(articles)} articles")
    cleaned_articles = []

    for article in articles:
        original_len = len(article.get("content", ""))
        cleaned_text = clean_article_content(article.get("content", ""))
        cleaned_len = len(cleaned_text)

        cleaned_article = article.copy()
        cleaned_article["content"] = cleaned_text
        cleaned_articles.append(cleaned_article)

        reduction = 100 * (1 - cleaned_len / max(original_len, 1))
        print(f"  {article['id']}: {original_len} -> {cleaned_len} chars "
              f"({reduction:.0f}% removed)")

    with open("data/processed/articles_cleaned.json", "w", encoding="utf-8") as f:
        json.dump(cleaned_articles, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(cleaned_articles)} cleaned articles "
          f"-> data/processed/articles_cleaned.json")


if __name__ == "__main__":
    clean_all()