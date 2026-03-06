"""Quick test of AI Analyst"""
from ai_analyst import AIAnalyst

analyst = AIAnalyst()

# Load some stocks
stocks = analyst.load_cached_stocks(20)
print(f"Loaded {len(stocks)} stocks\n")

# Show first 5
for s in stocks[:5]:
    if s:
        print(f"{s['ticker']}: ${s.get('price',0):.2f}, {s.get('sector','N/A')}, RevG: {(s.get('revenue_growth') or 0)*100:.0f}%")

print("\n" + "="*60)
print("Testing local analysis...")
print("="*60)

# Test a query
result = analyst.query_ai("Find high growth tech stocks")
print(result)
