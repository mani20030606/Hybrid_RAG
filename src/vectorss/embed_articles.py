import json

with open("data/processed/articles_cleaned.json", "r", encoding="utf-8") as f:
    articles = json.load(f)

print("Total Articles:", len(articles))

for i, article in enumerate(articles[:39]):
    print("\n" + "="*50)
    print(article["title"])
    print(article["content"][:500])