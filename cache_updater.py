"""
Quick Cache Updater
Refreshes cached stock data without full batch scan
Much faster - only updates what you need
"""

import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import yfinance as yf

import config


class CacheUpdater:
    """Quickly update cached stock data"""
    
    def __init__(self):
        self.cache_dir = Path("cache")
        self.cache_dir.mkdir(exist_ok=True)
    
    def get_cached_tickers(self):
        """Get list of all tickers in cache"""
        cache_files = list(self.cache_dir.glob("*.json"))
        return [f.stem for f in cache_files]
    
    def get_stale_tickers(self, max_age_hours=24):
        """Get tickers with data older than max_age_hours"""
        stale = []
        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    fetch_time = data.get('fetch_time', '')
                    if fetch_time:
                        # Parse the timestamp
                        dt = datetime.fromisoformat(fetch_time)
                        if dt < cutoff:
                            stale.append(cache_file.stem)
                    else:
                        stale.append(cache_file.stem)
            except:
                stale.append(cache_file.stem)
        
        return stale
    
    def update_single_stock(self, ticker):
        """Update a single stock's cached data"""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Get price history
            end_date = datetime.now()
            start_date = end_date - timedelta(days=180)
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                return None
            
            # Build data structure matching existing cache format
            data = {
                'ticker': ticker,
                'name': info.get('longName', ticker),
                'exchange': info.get('exchange', 'Unknown'),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'current_price': info.get('currentPrice', hist['Close'].iloc[-1] if not hist.empty else None),
                'previous_close': info.get('previousClose'),
                'market_cap': info.get('marketCap'),
                'volume': info.get('volume'),
                'avg_volume': info.get('averageVolume'),
                'pe_ratio': info.get('trailingPE'),
                'forward_pe': info.get('forwardPE'),
                'peg_ratio': info.get('pegRatio'),
                'price_to_book': info.get('priceToBook'),
                'debt_to_equity': info.get('debtToEquity'),
                'current_ratio': info.get('currentRatio'),
                'roe': info.get('returnOnEquity'),
                'profit_margin': info.get('profitMargins'),
                'revenue_growth': info.get('revenueGrowth'),
                'earnings_growth': info.get('earningsGrowth'),
                'dividend_yield': info.get('dividendYield', 0),
                'fifty_two_week_high': info.get('fiftyTwoWeekHigh'),
                'fifty_two_week_low': info.get('fiftyTwoWeekLow'),
                'history': {str(k): v for k, v in hist.to_dict('index').items()},
                'data_sources': ['yahoo'],
                'fetch_time': datetime.now().isoformat(),
                'confidence': {
                    'overall_confidence': 60,
                    'grade': 'C',
                    'is_reliable': True
                },
                'insider_activity': {'score': 50, 'signal': 'NEUTRAL'},
                'short_interest': {'short_percent': 0, 'squeeze_score': 0, 'squeeze_signal': 'UNKNOWN'}
            }
            
            # Save to cache
            cache_file = self.cache_dir / f"{ticker}.json"
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            return data
            
        except Exception as e:
            print(f"  ✗ {ticker}: {e}")
            return None
    
    def update_stocks(self, tickers, max_workers=5, delay=0.2):
        """
        Update multiple stocks in parallel
        
        Args:
            tickers: List of ticker symbols
            max_workers: Number of parallel fetches
            delay: Delay between requests to avoid rate limiting
        """
        print(f"\n{'='*60}")
        print(f"  UPDATING {len(tickers)} STOCKS")
        print(f"{'='*60}\n")
        
        updated = 0
        failed = 0
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {}
            for ticker in tickers:
                time.sleep(delay)  # Rate limiting
                future = executor.submit(self.update_single_stock, ticker)
                futures[future] = ticker
            
            for future in as_completed(futures):
                ticker = futures[future]
                try:
                    result = future.result()
                    if result:
                        updated += 1
                        print(f"  ✓ {ticker}: ${result.get('current_price', 0):.2f}")
                    else:
                        failed += 1
                except Exception as e:
                    failed += 1
                    print(f"  ✗ {ticker}: {e}")
        
        print(f"\n{'='*60}")
        print(f"  COMPLETE: {updated} updated, {failed} failed")
        print(f"{'='*60}\n")
        
        return updated, failed
    
    def update_stale(self, max_age_hours=24, limit=None):
        """Update all stocks with stale data"""
        stale = self.get_stale_tickers(max_age_hours)
        
        if limit:
            stale = stale[:limit]
        
        print(f"Found {len(stale)} stocks older than {max_age_hours} hours")
        
        if stale:
            return self.update_stocks(stale)
        return 0, 0
    
    def update_all(self, limit=None):
        """Update all cached stocks"""
        tickers = self.get_cached_tickers()
        
        if limit:
            tickers = tickers[:limit]
        
        return self.update_stocks(tickers)
    
    def update_watchlist(self, tickers):
        """Update a specific watchlist of stocks"""
        return self.update_stocks(tickers)
    
    def quick_update(self, count=50):
        """
        Quick update of top stocks
        Updates the most commonly analyzed stocks
        """
        # Priority stocks to always update
        priority = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD',
            'JPM', 'V', 'JNJ', 'WMT', 'PG', 'MA', 'UNH', 'HD',
            'NFLX', 'CRM', 'ADBE', 'PYPL', 'SQ', 'COIN', 'PLTR',
            'BAC', 'GS', 'MS', 'PFE', 'ABBV', 'XOM', 'CVX',
            'KO', 'PEP', 'NKE', 'MCD', 'SBUX',
            'SOFI', 'HOOD', 'AFRM', 'PATH', 'DKNG', 'RBLX'
        ]
        
        # Get cached tickers and find overlap
        cached = set(self.get_cached_tickers())
        to_update = [t for t in priority if t in cached]
        
        # Fill remaining slots with other cached stocks
        remaining = count - len(to_update)
        if remaining > 0:
            other = [t for t in cached if t not in priority]
            to_update.extend(other[:remaining])
        
        return self.update_stocks(to_update[:count])


def main():
    """Interactive cache updater"""
    print("\n" + "="*60)
    print(" " * 15 + "CACHE UPDATER")
    print("="*60)
    
    updater = CacheUpdater()
    
    cached_count = len(updater.get_cached_tickers())
    stale_count = len(updater.get_stale_tickers(24))
    
    print(f"\n  Cached stocks: {cached_count}")
    print(f"  Stale (>24h):  {stale_count}")
    
    print("\n  OPTIONS:")
    print("  1. Quick update (50 priority stocks)")
    print("  2. Update stale stocks")
    print("  3. Update all cached stocks")
    print("  4. Update specific ticker(s)")
    print("  5. Exit")
    
    while True:
        try:
            choice = input("\n  Choose (1-5): ").strip()
            
            if choice == '1':
                updater.quick_update(50)
            elif choice == '2':
                updater.update_stale(24)
            elif choice == '3':
                confirm = input(f"  Update all {cached_count} stocks? (y/n): ")
                if confirm.lower() == 'y':
                    updater.update_all()
            elif choice == '4':
                tickers = input("  Enter tickers (comma-separated): ").upper().strip()
                ticker_list = [t.strip() for t in tickers.split(',')]
                updater.update_stocks(ticker_list)
            elif choice == '5':
                break
            else:
                print("  Invalid choice")
                
        except KeyboardInterrupt:
            break
    
    print("\n  Goodbye!")


if __name__ == "__main__":
    main()
