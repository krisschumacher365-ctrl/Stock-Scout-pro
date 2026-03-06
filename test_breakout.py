"""Quick test of breakout hunter"""
from breakout_hunter import BreakoutHunter

hunter = BreakoutHunter()

# Test discovery first
print("="*60)
print("DISCOVERING SMALL-CAP STOCKS")
print("="*60)

stocks = hunter.discover_small_caps(max_price=15, max_market_cap=1e9)
print(f"\nFound {len(stocks)} small-cap stocks")
print("\nFirst 15:")
for s in stocks[:15]:
    ticker = s['ticker']
    price = s.get('price', 'N/A')
    mcap = s.get('market_cap', 0)
    if mcap:
        mcap_str = f"${mcap/1e6:.0f}M"
    else:
        mcap_str = "N/A"
    print(f"  {ticker}: ${price} | MCap: {mcap_str}")

print("\n" + "="*60)
print("TESTING SINGLE STOCK ANALYSIS")
print("="*60)

# Test single stock analysis
result = hunter.full_analysis('SOFI')

print(f"\nTicker: SOFI")
print(f"Breakout Score: {result.get('breakout',{}).get('breakout_score',0)}")
print(f"Risk Score: {result.get('risk',{}).get('risk_score',0)}")
print(f"Risk Level: {result.get('risk',{}).get('risk_level','N/A')}")
print(f"Recommendation: {result.get('recommendation','N/A')}")

print("\nSignals:")
for sig in result.get('breakout',{}).get('signals',[]):
    print(f"  + {sig}")

print("\nRisk Factors:")
for rf in result.get('risk',{}).get('risk_factors',[]):
    print(f"  - {rf}")

print("\nNews Sentiment:", result.get('news',{}).get('sentiment',{}).get('label','N/A'))
