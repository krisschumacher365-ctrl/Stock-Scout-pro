"""
Score all cached stocks and generate comprehensive report
Uses MIN_SCORE_FOR_REPORT = 25 (as configured)
"""

import os
import json
import time
from scorer import StockScorer
from reporter import Reporter
import config

print("📊 Scoring cached stocks and generating report...")
print(f"Min score threshold: {config.MIN_SCORE_FOR_REPORT}")
print()

scorer = StockScorer()
reporter = Reporter()

# Load all cached stocks
cache_dir = 'cache'
cached_files = [f for f in os.listdir(cache_dir) if f.endswith('.json')]

print(f"Found {len(cached_files)} cached stocks")
print("Scoring stocks...")

scored_stocks = []
errors = 0

for i, filename in enumerate(cached_files):
    if (i + 1) % 100 == 0:
        print(f"  Progress: {i+1}/{len(cached_files)} - Qualified: {len(scored_stocks)}")
    
    try:
        filepath = os.path.join(cache_dir, filename)
        with open(filepath, 'r') as f:
            stock_data = json.load(f)
        
        if stock_data and isinstance(stock_data, dict):
            score = scorer.score_stock(stock_data)
            
            if score >= config.MIN_SCORE_FOR_REPORT:
                stock_data['total_score'] = score
                stock_data['fundamental_score'] = scorer.last_scores.get('fundamental', 0)
                stock_data['technical_score'] = scorer.last_scores.get('technical', 0)
                stock_data['volume_score'] = scorer.last_scores.get('volume', 0)
                stock_data['momentum_score'] = scorer.last_scores.get('momentum', 0)
                scored_stocks.append(stock_data)
    except Exception as e:
        errors += 1

print(f"\n✓ Scoring complete!")
print(f"  Total cached: {len(cached_files)}")
print(f"  Qualified (≥{config.MIN_SCORE_FOR_REPORT}): {len(scored_stocks)}")
print(f"  Failed: {len(cached_files) - len(scored_stocks)}")
print(f"  Errors: {errors}")

# Rank stocks
top_stocks = scorer.rank_stocks(scored_stocks)

# Generate report
scan_stats = {
    'total_scanned': len(cached_files),
    'passed_filters': len(scored_stocks),
    'failed_filters': len(cached_files) - len(scored_stocks),
    'errors': errors,
    'scan_time': 'From cache'
}

print(f"\n📄 Generating reports...")
reports = reporter.generate_reports(top_stocks, scan_stats)

print(f"\n✓ Reports generated:")
for report in reports:
    print(f"  {report}")

# Show letter distribution
from collections import defaultdict
letter_counts = defaultdict(int)
for stock in top_stocks[:100]:  # Top 100
    letter_counts[stock['ticker'][0]] += 1

print(f"\n📊 LETTER DISTRIBUTION (Top 100 stocks):")
for letter in sorted(letter_counts.keys()):
    print(f"  {letter}: {letter_counts[letter]} stocks")

# Show top 20
print(f"\n🏆 TOP 20 STOCKS (Score ≥ {config.MIN_SCORE_FOR_REPORT}):")
print(f"{'Rank':<6} {'Ticker':<10} {'Score':<8} {'Price':<10} {'Name':<50}")
print("-" * 100)
for i, stock in enumerate(top_stocks[:20], 1):
    name = stock.get('name', 'Unknown')[:48]
    price = stock.get('current_price', 0)
    print(f"{i:<6} {stock['ticker']:<10} {stock['total_score']:<8.2f} ${price:<9.2f} {name}")

print("\n" + "=" * 100)
print("✓ Analysis complete!")
