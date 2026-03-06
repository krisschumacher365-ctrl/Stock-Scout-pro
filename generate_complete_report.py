"""
Generate report from ALL cached stocks - showing true diversity
"""
import os
import json
from scorer import StockScorer
from reporter import Reporter
import config
from collections import defaultdict

print("="*80)
print("GENERATING COMPLETE REPORT FROM CACHE")
print("="*80)
print()

scorer = StockScorer()
reporter = Reporter()

# Load all cached stocks
cache_dir = 'cache'
cached_files = [f for f in os.listdir(cache_dir) if f.endswith('.json')]

print(f"Loading {len(cached_files)} cached stocks...")

all_scored = []
errors = 0

for i, filename in enumerate(cached_files):
    if (i + 1) % 200 == 0:
        print(f"  Progress: {i+1}/{len(cached_files)} - Scored: {len(all_scored)}")
    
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
                stock_data['passed_filter'] = True
                all_scored.append(stock_data)
    except Exception as e:
        errors += 1

print(f"\n✓ Scoring complete!")
print(f"  Total cached: {len(cached_files)}")
print(f"  Qualified (≥{config.MIN_SCORE_FOR_REPORT}): {len(all_scored)}")
print(f"  Rejected: {len(cached_files) - len(all_scored)}")
print(f"  Errors: {errors}")

# Rank ALL stocks (with the fix - no limit!)
ranked_stocks = scorer.rank_stocks(all_scored)

print(f"\n✓ Ranked {len(ranked_stocks)} qualified stocks")

# Analyze letter distribution
letter_counts = defaultdict(int)
for stock in ranked_stocks:
    letter_counts[stock['ticker'][0]] += 1

print(f"\n📊 LETTER DISTRIBUTION (ALL {len(ranked_stocks)} qualified stocks):")
for letter in sorted(letter_counts.keys()):
    count = letter_counts[letter]
    pct = count / len(ranked_stocks) * 100
    bar = '█' * int(pct / 2)
    print(f"  {letter}: {count:4d} stocks ({pct:5.1f}%) {bar}")

# Generate report
scan_stats = {
    'total_scanned': len(cached_files),
    'passed_filters': len(ranked_stocks),
    'failed_filters': len(cached_files) - len(ranked_stocks),
    'errors': errors,
    'scan_time': 'From cache (with bug fix)'
}

print(f"\n📄 Generating reports with ALL {len(ranked_stocks)} qualified stocks...")
reports = reporter.generate_reports(ranked_stocks, scan_stats)

print(f"\n✓ Reports generated:")
for report in reports:
    print(f"  {report}")

# Show top 20
print(f"\n🏆 TOP 20 STOCKS (from ALL qualified stocks):")
print(f"{'#':<4} {'Ticker':<10} {'Score':<8} {'Price':<10} {'Name':<50}")
print("-" * 90)
for i, stock in enumerate(ranked_stocks[:20], 1):
    name = stock.get('name', 'Unknown')[:48]
    price = stock.get('current_price', 0)
    print(f"{i:<4} {stock['ticker']:<10} {stock['total_score']:<8.2f} ${price:<9.2f} {name}")

print("\n" + "=" * 80)
print("✓ Complete report generated with ALL qualified stocks!")
print(f"✓ Now showing {len(ranked_stocks)} stocks with diverse letters A-Z")
print("=" * 80)
