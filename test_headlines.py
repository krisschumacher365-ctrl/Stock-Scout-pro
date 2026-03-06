"""Debug headline categorization"""
from news_scorer import MacroNewsScorer, NEWS_CATEGORIES

scorer = MacroNewsScorer()

# Fetch headlines
headlines = scorer.fetch_market_news()
print("=== HEADLINES FETCHED ===")
for i, h in enumerate(headlines[:10]):
    print(f"{i+1}. {h['headline'][:80]}...")

print()
print("=== SAMPLE KEYWORDS ===")
for cat, config in list(NEWS_CATEGORIES.items())[:5]:
    print(f"{cat}: {config['keywords'][:3]}")

print()
print("=== TESTING CATEGORIZATION ===")
for h in headlines[:5]:
    matches = scorer.categorize_headline(h['headline'])
    print(f"Headline: {h['headline'][:60]}...")
    if matches:
        for m in matches:
            print(f"  -> {m['category']} ({m['expected_impact']})")
    else:
        print("  -> NO MATCH")
        
# Test specific keyword
print()
print("=== MANUAL TEST ===")
test = "Nvidia stock rises as AI boom continues"
matches = scorer.categorize_headline(test)
print(f"'{test}' -> {matches}")
