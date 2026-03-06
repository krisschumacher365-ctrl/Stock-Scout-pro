"""
Generate report from cached stock data
Useful when scan completes but reports aren't generated due to interrupts
"""

import json
import glob
import os
from scorer import StockScorer
from reporter import Reporter
import config

print("Loading cached stock data...")

# Load all cached stocks
cached_files = glob.glob('cache/*.json')
print(f"Found {len(cached_files)} cached stocks")

scorer = StockScorer()
scored_stocks = []

for i, cache_file in enumerate(cached_files):
    if (i + 1) % 500 == 0:
        print(f"  Progress: {i+1}/{len(cached_files)}")
    
    try:
        with open(cache_file, 'r') as f:
            stock_data = json.load(f)
            
        # Score the stock
        score = scorer.score_stock(stock_data)
        
        # Apply filter
        if score >= config.MIN_SCORE_FOR_REPORT:
            scored_stocks.append({
                'ticker': stock_data['ticker'],
                'name': stock_data['name'],
                'data': stock_data,
                'total_score': score,
                'passed_filter': True
            })
    except Exception as e:
        pass

print(f"\nScoring complete!")
print(f"  Total stocks: {len(cached_files)}")
print(f"  Qualified stocks (≥{config.MIN_SCORE_FOR_REPORT}): {len(scored_stocks)}")

# Rank stocks
top_stocks = scorer.rank_stocks(scored_stocks)

# Generate scan stats
scan_stats = {
    'total_scanned': len(cached_files),
    'passed_filters': len(scored_stocks),
    'failed_filters': len(cached_files) - len(scored_stocks),
    'errors': 0,
    'scan_time': 'From cache'
}

# Generate reports
reporter = Reporter()
reports = reporter.generate_reports(top_stocks, scan_stats)

print(f"\n✓ Reports generated successfully!")
for report in reports:
    print(f"  {report}")

# Show letter distribution
print(f"\n📊 LETTER DISTRIBUTION (Top {min(50, len(top_stocks))} qualified stocks):")
from collections import Counter
letters = Counter([stock['ticker'][0] for stock in top_stocks[:50]])
for letter in sorted(letters.keys()):
    print(f"  {letter}: {letters[letter]} stocks")

# Show top 20
print(f"\n🏆 TOP 20 STOCKS (MIN_SCORE = {config.MIN_SCORE_FOR_REPORT}):")
print(f"{'Rank':<6} {'Ticker':<10} {'Score':<8} {'Name':<50}")
print("="*90)
for i, stock in enumerate(top_stocks[:20], 1):
    name = stock['name'][:48] if len(stock['name']) > 48 else stock['name']
    print(f"{i:<6} {stock['ticker']:<10} {stock['total_score']:<8.2f} {name}")
