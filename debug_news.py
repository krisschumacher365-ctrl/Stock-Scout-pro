# Debug news fetching - what headlines are we actually getting?
from news_scorer import MacroNewsScorer

scorer = MacroNewsScorer()

print("Fetching raw headlines from sources...")
headlines = scorer.fetch_market_news()

print(f"\nReceived {len(headlines)} headlines:")
print("=" * 80)
for i, item in enumerate(headlines, 1):
    print(f"{i}. [{item['source']}] {item['headline']}")
    
    # Test categorization
    matches = scorer.categorize_headline(item['headline'])
    if matches:
        print(f"   → Categories: {[m['category'] for m in matches]}")
    print()
