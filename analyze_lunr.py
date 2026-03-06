"""Quick analysis script for LUNR ticker"""
from scorer import StockScorer
from data_fetcher import DataFetcher
import json

ticker = 'LUNR'
print(f"Analyzing {ticker}...")

# Fetch data
fetcher = DataFetcher()
data = fetcher.fetch_stock_data(ticker)

if not data:
    print(f"ERROR: Could not fetch data for {ticker}")
    exit(1)

# Score the stock
scorer = StockScorer()
result = scorer.score_stock(data)

if not result:
    print(f"ERROR: Could not score {ticker}")
    exit(1)

# Print results
print("\n" + "="*80)
print(f"{ticker} - {data.get('name', 'N/A')}")
print("="*80)
print(f"\nPrice: ${data.get('current_price', 0):.2f}")
print(f"Market Cap: ${data.get('market_cap', 0):,.0f}")
print(f"Sector: {data.get('sector', 'N/A')}")
print(f"Industry: {data.get('industry', 'N/A')}")

print(f"\n--- OVERALL SCORE ---")
print(f"Total Score: {result.get('total_score', 0):.2f}/100")
print(f"Rating: {result.get('rating', 'N/A')}")
print(f"Predicted Return: {result.get('potential_return', 'N/A')}")
print(f"Confidence: {result.get('confidence', 'N/A')}")
print(f"Timeframe: {result.get('timeframe', 'N/A')}")

print(f"\n--- COMPONENT SCORES ---")
print(f"Fundamental Score: {result.get('fundamental_score', 0):.1f}/100")
print(f"Technical Score: {result.get('technical_score', 0):.1f}/100")
print(f"Momentum Score: {result.get('momentum_score', 0):.1f}/100")
print(f"Volume Score: {result.get('volume_score', 0):.1f}/100")
print(f"Data Confidence: {result.get('data_confidence_score', 0):.1f}/100")

print(f"\n--- FUNDAMENTALS ---")
print(f"P/E Ratio: {data.get('pe_ratio', 'N/A')}")
print(f"Price-to-Book: {data.get('price_to_book', 'N/A')}")
print(f"Debt-to-Equity: {data.get('debt_to_equity', 'N/A')}")
print(f"ROE: {data.get('roe', 'N/A')}")
print(f"Profit Margin: {data.get('profit_margin', 'N/A')}")
print(f"Revenue Growth: {data.get('revenue_growth', 'N/A')}")

print(f"\n--- TECHNICAL INDICATORS ---")
if 'signals' in result:
    signals = result['signals']
    print(f"RSI: {signals.get('rsi', 'N/A')}")
    print(f"Volume Ratio: {signals.get('volume_ratio', 'N/A')}")
    print(f"1W Change: {signals.get('price_change_1w', 'N/A')}")
    print(f"1M Change: {signals.get('price_change_1m', 'N/A')}")

print(f"\n--- TOP REASONS ---")
if 'reasons' in result:
    for i, reason in enumerate(result['reasons'][:5], 1):
        print(f"{i}. {reason}")

print(f"\n--- WARNINGS ---")
if 'warnings' in result and result['warnings']:
    for i, warning in enumerate(result['warnings'], 1):
        print(f"{i}. {warning}")
else:
    print("No warnings")

# Save to JSON for HTML generation
output = {
    'ticker': ticker,
    'data': data,
    'analysis': result
}

with open('lunr_analysis.json', 'w') as f:
    json.dump(output, f, indent=2, default=str)

print(f"\n✓ Analysis saved to lunr_analysis.json")
