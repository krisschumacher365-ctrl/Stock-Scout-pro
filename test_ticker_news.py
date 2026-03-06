# Test ticker-specific news fetching
import yfinance as yf
from datetime import datetime

# Test getting news for a specific ticker
ticker = "AAPL"
stock = yf.Ticker(ticker)

print(f"Fetching news for {ticker}...")
news = stock.news

print(f"\nFound {len(news) if news else 0} news items:")
if news:
    for i, item in enumerate(news[:5], 1):
        content = item.get('content', item)  # Handle nested structure
        title = content.get('title', 'No title')
        pub_date = content.get('pubDate', 'Unknown')
        summary = content.get('summary', '')[:100]
        provider = content.get('provider', {}).get('displayName', 'Unknown')
        
        print(f"\n{i}. {title}")
        print(f"   Date: {pub_date}")
        print(f"   Source: {provider}")
        if summary:
            print(f"   Summary: {summary}...")
