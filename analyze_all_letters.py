"""
Comprehensive analysis of stock scores across all letters A-Z
Shows why "A" stocks dominate the top 20
"""

from data_fetcher import DataFetcher
from scorer import StockScorer
from collections import defaultdict
import statistics

df = DataFetcher()
scorer = StockScorer()

# Get all stocks
tickers = df.get_stock_universe()
print(f"Analyzing {len(tickers)} stocks...\n")

# Group by first letter
by_letter = defaultdict(list)
scores_by_letter = defaultdict(list)

print("Processing stocks...")
for i, ticker in enumerate(tickers):
    if (i + 1) % 100 == 0:
        print(f"  Progress: {i+1}/{len(tickers)}")
    
    letter = ticker[0]
    by_letter[letter].append(ticker)
    
    try:
        data = df.fetch_stock_data(ticker)
        if data:
            score = scorer.score_stock(data)
            if isinstance(score, (int, float)):
                scores_by_letter[letter].append({
                    'ticker': ticker,
                    'score': score,
                    'passed': score >= 40,
                    'name': data.get('name', '')
                })
    except:
        pass

print("\n" + "="*100)
print(f"{'Letter':<8} {'Total':<8} {'Tested':<8} {'Passed':<8} {'Pass%':<8} {'Avg Score':<12} {'Max Score':<12} {'Top Stock'}")
print("="*100)

for letter in sorted(by_letter.keys()):
    total = len(by_letter[letter])
    tested = len(scores_by_letter[letter])
    
    if tested > 0:
        passed = sum(1 for s in scores_by_letter[letter] if s['passed'])
        pass_pct = (passed / tested * 100) if tested > 0 else 0
        avg_score = statistics.mean(s['score'] for s in scores_by_letter[letter])
        max_score = max(s['score'] for s in scores_by_letter[letter])
        top_stock = max(scores_by_letter[letter], key=lambda x: x['score'])
        
        print(f"{letter:<8} {total:<8} {tested:<8} {passed:<8} {pass_pct:>6.1f}%  {avg_score:>10.1f}  {max_score:>10.1f}  {top_stock['ticker']} ({top_stock['score']:.1f})")
    else:
        print(f"{letter:<8} {total:<8} {tested:<8} {'0':<8} {'0.0%':>7}  {'N/A':>10}  {'N/A':>10}  N/A")

print("="*100)

# Summary
all_scores = [s for letter_scores in scores_by_letter.values() for s in letter_scores]
total_passed = sum(1 for s in all_scores if s['passed'])
total_tested = len(all_scores)

print(f"\n📊 SUMMARY:")
print(f"  Total stocks tested: {total_tested}")
print(f"  Total passed (≥40): {total_passed}")
print(f"  Pass rate: {total_passed/total_tested*100:.1f}%")
print(f"  Average score: {statistics.mean(s['score'] for s in all_scores):.1f}")

# Show top stocks from each letter
print(f"\n🏆 TOP STOCK FROM EACH LETTER (that qualified):")
print("="*100)
for letter in sorted(scores_by_letter.keys()):
    qualified = [s for s in scores_by_letter[letter] if s['passed']]
    if qualified:
        top = max(qualified, key=lambda x: x['score'])
        name = top['name'][:40] if top['name'] else 'Unknown'
        print(f"  {letter}: {top['ticker']:<8} {name:<42} Score: {top['score']:.2f}")
    else:
        print(f"  {letter}: No stocks qualified (all scored < 40)")

print("\n" + "="*100)
