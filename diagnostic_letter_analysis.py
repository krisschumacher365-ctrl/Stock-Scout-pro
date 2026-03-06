"""
Diagnostic Script: Analyze ALL scored stocks from the full scan
Check score distribution across all letters of the alphabet
"""
import json
import sys
from collections import defaultdict

print("=" * 80)
print("DIAGNOSTIC ANALYSIS: Full Scan Score Distribution")
print("=" * 80)
print()

# We need to look at the actual scoring process
# Let's run a mini-scan with debug info to see what's happening

import config
config.DEBUG_MODE = False
config.MIN_SCORE_FOR_REPORT = 0  # Show ALL stocks, regardless of score

from data_fetcher import DataFetcher
from scorer import StockScorer

df = DataFetcher()
scorer = StockScorer()

# Get all tickers
all_tickers = df.get_stock_universe()

print(f"Total tickers in universe: {len(all_tickers)}")
print()

# Sample tickers from each letter
letter_samples = defaultdict(list)
for ticker in all_tickers:
    first_letter = ticker[0]
    if len(letter_samples[first_letter]) < 5:  # 5 samples per letter
        letter_samples[first_letter].append(ticker)

print("Testing sample stocks from each letter (5 per letter):")
print()

letter_results = {}

for letter in sorted(letter_samples.keys()):
    tickers = letter_samples[letter]
    scores = []
    passed = 0
    failed = 0
    
    for ticker in tickers:
        try:
            data = df.fetch_stock_data(ticker)
            if data:
                score_data = scorer.calculate_score(data, {}, {}, {})
                if score_data['passed_filter']:
                    scores.append(score_data['total_score'])
                    passed += 1
                else:
                    failed += 1
            else:
                failed += 1
        except Exception as e:
            failed += 1
    
    avg_score = sum(scores) / len(scores) if scores else 0
    max_score = max(scores) if scores else 0
    
    letter_results[letter] = {
        'tested': len(tickers),
        'passed': passed,
        'failed': failed,
        'avg_score': avg_score,
        'max_score': max_score,
        'sample_tickers': tickers[:3]
    }
    
    status = "✅" if passed > 0 else "❌"
    print(f"{status} Letter '{letter}': {passed}/{len(tickers)} passed, "
          f"Avg Score: {avg_score:.1f}, Max: {max_score:.1f} "
          f"(Tested: {', '.join(tickers[:3])})")

print()
print("=" * 80)
print("SUMMARY BY LETTER")
print("=" * 80)

letters_with_passing = [l for l, r in letter_results.items() if r['passed'] > 0]
print(f"\nLetters with at least 1 passing stock: {len(letters_with_passing)}")
print(f"Letters: {', '.join(letters_with_passing)}")

print()
print("Top 10 letters by average score:")
sorted_letters = sorted(letter_results.items(), key=lambda x: x[1]['avg_score'], reverse=True)
for i, (letter, data) in enumerate(sorted_letters[:10], 1):
    print(f"  {i}. '{letter}': Avg {data['avg_score']:.1f}, Max {data['max_score']:.1f}, "
          f"{data['passed']}/{data['tested']} passed")

print()
print("=" * 80)
print("If only 'A' stocks are passing, this diagnostic will show it!")
print("=" * 80)
