"""Direct LUNR analysis using yfinance"""
import yfinance as yf
from scorer import StockScorer
import json
from datetime import datetime, timedelta

ticker = 'LUNR'
print(f"\nFetching {ticker} data directly from Yahoo Finance...")

# Get stock object
stock = yf.Ticker(ticker)

# Get info
info = stock.info
print(f"✓ Got basic info for {info.get('longName', ticker)}")

# Get historical data for technical analysis
end_date = datetime.now()
start_date = end_date - timedelta(days=365)
hist = stock.history(start=start_date, end=end_date)

if hist.empty:
    print("ERROR: No historical data available")
    exit(1)

print(f"✓ Got {len(hist)} days of price history")

# Build stock data dict
data = {
    'ticker': ticker,
    'name': info.get('longName', info.get('shortName', ticker)),
    'current_price': info.get('currentPrice', hist['Close'].iloc[-1]),
    'market_cap': info.get('marketCap', 0),
    'sector': info.get('sector', 'Technology'),
    'industry': info.get('industry', 'Aerospace & Defense'),
    
    # Price history (key must be 'history' for technical analyzer)
    'history': hist,
    'price_history': hist,
    'high_52w': info.get('fiftyTwoWeekHigh', hist['High'].max()),
    'low_52w': info.get('fiftyTwoWeekLow', hist['Low'].min()),
    
    # Volume
    'avg_volume': info.get('averageVolume', hist['Volume'].mean()),
    'volume': info.get('volume', hist['Volume'].iloc[-1]),
    
    # Fundamentals
    'pe_ratio': info.get('trailingPE'),
    'forward_pe': info.get('forwardPE'),
    'price_to_book': info.get('priceToBook'),
    'debt_to_equity': info.get('debtToEquity'),
    'roe': info.get('returnOnEquity'),
    'profit_margin': info.get('profitMargins'),
    'revenue_growth': info.get('revenueGrowth'),
    'current_ratio': info.get('currentRatio'),
    'quick_ratio': info.get('quickRatio'),
    'book_value': info.get('bookValue'),
    
    # Additional metrics
    'beta': info.get('beta'),
    'trailing_eps': info.get('trailingEps'),
    'forward_eps': info.get('forwardEps'),
    'shares_outstanding': info.get('sharesOutstanding'),
    'float_shares': info.get('floatShares'),
    'short_ratio': info.get('shortRatio'),
    'short_percent': info.get('shortPercentOfFloat'),
    
    # Company info
    'website': info.get('website'),
    'description': info.get('longBusinessSummary', ''),
    'employees': info.get('fullTimeEmployees'),
    'country': info.get('country'),
    'exchange': info.get('exchange'),
}

print(f"\nPrice: ${data['current_price']:.2f}")
print(f"Market Cap: ${data['market_cap']:,.0f}")
print(f"Sector: {data['sector']}")
print(f"Industry: {data['industry']}")

# Score the stock
print(f"\nScoring {ticker}...")
scorer = StockScorer()
result = scorer.score_stock(data)

if not result or not result.get('passed_filter'):
    print(f"\n⚠ {ticker} did not pass filters")
    if result and 'rejection_reasons' in result:
        print("Rejection reasons:")
        for reason in result['rejection_reasons']:
            print(f"  - {reason}")
    exit(0)

# Print full analysis
print("\n" + "="*80)
print(f"{ticker} - FULL ANALYSIS")
print("="*80)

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
print(f"Insider Activity: {result.get('insider_activity_score', 0):.1f}/100")
print(f"Short Interest: {result.get('short_interest_score', 0):.1f}/100")

print(f"\n--- FUNDAMENTALS ---")
print(f"P/E Ratio: {data.get('pe_ratio', 'N/A')}")
print(f"Forward P/E: {data.get('forward_pe', 'N/A')}")
print(f"Price-to-Book: {data.get('price_to_book', 'N/A')}")
print(f"Debt-to-Equity: {data.get('debt_to_equity', 'N/A')}")
print(f"ROE: {data.get('roe', 'N/A')}")
print(f"Profit Margin: {data.get('profit_margin', 'N/A')}")
print(f"Revenue Growth: {data.get('revenue_growth', 'N/A')}")
print(f"Beta: {data.get('beta', 'N/A')}")

print(f"\n--- TECHNICAL INDICATORS ---")
if 'signals' in result:
    signals = result['signals']
    if isinstance(signals, dict):
        print(f"RSI: {signals.get('rsi', 'N/A')}")
        print(f"Volume Ratio: {signals.get('volume_ratio', 'N/A')}")
        print(f"1W Change: {signals.get('price_change_1w', 'N/A')}%")
        print(f"1M Change: {signals.get('price_change_1m', 'N/A')}%")
        print(f"Above 20-day MA: {signals.get('above_ma_20', 'N/A')}")
        print(f"Above 50-day MA: {signals.get('above_ma_50', 'N/A')}")
        print(f"Above 200-day MA: {signals.get('above_ma_200', 'N/A')}")
    elif isinstance(signals, list) and len(signals) > 0:
        for signal in signals:
            print(f"  • {signal}")

print(f"\n--- TOP REASONS ---")
if 'reasons' in result and result['reasons']:
    for i, reason in enumerate(result['reasons'][:5], 1):
        print(f"{i}. {reason}")
else:
    print("No significant reasons identified")

print(f"\n--- WARNINGS ---")
if 'warnings' in result and result['warnings']:
    for i, warning in enumerate(result['warnings'], 1):
        print(f"{i}. ⚠ {warning}")
else:
    print("✓ No warnings")

# Save complete analysis to JSON
output = {
    'ticker': ticker,
    'analysis_date': datetime.now().isoformat(),
    'stock_data': {k: str(v) if not isinstance(v, (int, float, str, bool, type(None))) else v 
                   for k, v in data.items() if k != 'price_history'},
    'analysis': {k: str(v) if not isinstance(v, (int, float, str, bool, type(None), list, dict)) else v 
                 for k, v in result.items() if k != 'signals'},
    'technical_signals': result.get('signals', {})
}

with open('lunr_analysis.json', 'w') as f:
    json.dump(output, f, indent=2, default=str)

print(f"\n✓ Complete analysis saved to lunr_analysis.json")
print(f"\nReady to generate HTML report...")
