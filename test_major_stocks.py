"""
Test scoring of specific non-A stocks to see why they're not in top 20
"""
from data_fetcher import DataFetcher
from scorer import StockScorer

df = DataFetcher()
scorer = StockScorer()

# Test well-known high-performing stocks that DON'T start with A
test_stocks = [
    'MSFT',  # Microsoft
    'NVDA',  # NVIDIA
    'GOOGL', # Google
    'TSLA',  # Tesla
    'META',  # Meta
    'NFLX',  # Netflix
    'BA',    # Boeing
    'BAC',   # Bank of America
    'DIS',   # Disney
    'JPM',   # JPMorgan
]

print("="*80)
print("TESTING NON-'A' STOCKS - Why aren't they in top 20?")
print("="*80)
print()

for ticker in test_stocks:
    try:
        print(f"Testing {ticker}...")
        data = df.fetch_stock_data(ticker)
        
        if data:
            result = scorer.score_stock(data)
            
            if result:
                passed = result.get('passed_filter', False)
                score = result.get('total_score', 0)
                
                if passed:
                    print(f"  ✅ {ticker}: PASSED - Score: {score:.2f}")
                else:
                    reasons = result.get('rejection_reasons', ['Unknown'])
                    print(f"  ❌ {ticker}: REJECTED - Reason: {reasons[0]}")
                    print(f"     Score: {score:.2f}")
            else:
                print(f"  ❌ {ticker}: No scoring result")
        else:
            print(f"  ❌ {ticker}: No data fetched")
            
    except Exception as e:
        print(f"  ❌ {ticker}: ERROR - {str(e)[:60]}")
    
    print()

print("="*80)
print("If these major stocks are REJECTED, that explains why only 'A' stocks")
print("appear in top 20 - the scoring filters might be too strict!")
print("="*80)
