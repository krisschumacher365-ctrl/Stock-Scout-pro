"""Test scoring of specific B-Z stocks to understand the pattern"""

from data_fetcher import DataFetcher
from scorer import StockScorer
import json

# Test well-known stocks from different letters
test_stocks = [
    # B stocks
    'BA', 'BABA', 'BAC', 'BBY', 'BKNG',
    # M stocks
    'MSFT', 'META', 'MCD', 'MMM',
    # G stocks
    'GOOGL', 'GE', 'GM', 'GOOG',
    # T stocks
    'TSLA', 'T', 'TGT', 'TMO',
    # N stocks  
    'NVDA', 'NFLX', 'NKE', 'NOW',
]

df = DataFetcher()
scorer = StockScorer()

print("Testing well-known stocks from letters B-Z:\n")
print(f"{'Ticker':<8} {'Name':<40} {'Score':<8} {'Pass?'}")
print("=" * 85)

results_by_letter = {}

for ticker in test_stocks:
    letter = ticker[0]
    if letter not in results_by_letter:
        results_by_letter[letter] = []
    
    try:
        data = df.fetch_stock_data(ticker)
        if data:
            score = scorer.score_stock(data)
            passed = score >= 40
            name = data.get('name', 'Unknown')[:38]
            
            results_by_letter[letter].append({
                'ticker': ticker,
                'score': score,
                'passed': passed
            })
            
            pass_emoji = '✓' if passed else '✗'
            print(f"{ticker:<8} {name:<40} {score:<8.2f} {pass_emoji}")
        else:
            print(f"{ticker:<8} {'No data available':<40} {'N/A':<8} ✗")
    except Exception as e:
        print(f"{ticker:<8} {'Error: ' + str(e)[:30]:<40} {'N/A':<8} ✗")

print("\n" + "=" * 85)
print("\nSummary by Letter:")
for letter in sorted(results_by_letter.keys()):
    stocks = results_by_letter[letter]
    passed = sum(1 for s in stocks if s['passed'])
    total = len(stocks)
    avg_score = sum(s['score'] for s in stocks) / total
    print(f"  {letter}: {passed}/{total} passed (avg score: {avg_score:.1f})")
