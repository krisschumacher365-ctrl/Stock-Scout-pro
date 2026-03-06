"""Test the optimized scanner speed"""
import time
from scout_simple import StockScout, InsiderTrading, ShortInterest, FinvizData, NewsSentiment, MLScorer

print("Testing optimized scanner speed...")

# Create minimal scanner instance
class FakeStatus:
    def config(self, **kwargs):
        pass

s = StockScout.__new__(StockScout)
s.insider = InsiderTrading()
s.short = ShortInterest()
s.finviz = FinvizData()
s.news_sentiment = NewsSentiment()
s.ml_scorer = MLScorer()
s._dead_tickers = set()
s.status = FakeStatus()

# Test multiple stocks
test_tickers = ['AAPL', 'MSFT', 'NVDA', 'TSLA', 'GOOGL', 'META', 'AMD', 'SOFI']

for ticker in test_tickers:
    start = time.time()
    result = s.analyze_stock(ticker)
    elapsed = time.time() - start

    if result:
        ml = result.get('ml_score', 50)
        reasons = len(result.get('ml_reasons', []))
        warnings = len(result.get('ml_warnings', []))
        print(f"{'✅' if ml > 50 else '⚠️'} {ticker:6} | ML: {ml:5.1f} | Reasons: {reasons} | Warnings: {warnings} | Signals: {len(result['signals'])}")
    else:
        print(f"❌ {ticker:6} | FAILED")
