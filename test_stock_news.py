# Test stock-specific news capture
from news_scorer import MacroNewsScorer
import sqlite3

scorer = MacroNewsScorer()

# Test capturing news for a few stocks
test_tickers = ['AAPL', 'NVDA', 'TSLA']

print("Testing stock news capture...")
print("=" * 60)

for ticker in test_tickers:
    print(f"\n📰 {ticker}:")
    result = scorer.capture_stock_news(ticker, current_price=100.0)  # Dummy price
    print(f"   News found: {result['news_count']}")
    print(f"   New captured: {result['new_captured']}")
    print(f"   Sentiment: {result['sentiment']} (pos:{result['positive']}, neg:{result['negative']})")
    
    if result['headlines']:
        print(f"   Headlines:")
        for h in result['headlines'][:3]:
            print(f"     [{h['sentiment']}] {h['headline'][:60]}...")

# Check database
conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()
c.execute('SELECT ticker, COUNT(*) as cnt FROM stock_news_events GROUP BY ticker')
print("\n\n📊 Database summary:")
for row in c.fetchall():
    print(f"   {row[0]}: {row[1]} news items")

# Test news score
print("\n\n🎯 News Scores:")
for ticker in test_tickers:
    score_result = scorer.get_stock_news_score(ticker)
    print(f"\n{ticker}:")
    print(f"   Score: {score_result['score']}/100")
    print(f"   Sentiment: {score_result['recent_sentiment']}")
    print(f"   News count: {score_result['news_count']}")
    for detail in score_result['details']:
        print(f"   {detail}")

conn.close()
