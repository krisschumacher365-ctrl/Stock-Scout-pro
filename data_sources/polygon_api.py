"""
Polygon.io API Integration
Professional-grade market data with generous free tier
FREE tier: Unlimited stocks, 5 API calls/minute
Sign up at: https://polygon.io/
"""

import requests
import time
from datetime import datetime, timedelta
import config


class PolygonAPI:
    """Fetches comprehensive stock data from Polygon.io"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or getattr(config, 'POLYGON_API_KEY', None)
        self.base_url = "https://api.polygon.io"
        self.rate_limit_delay = 12  # 5 calls/min = 12 seconds between calls
        self.last_call_time = 0
        
        if not self.api_key:
            print("Polygon.io API key not configured. Set POLYGON_API_KEY in config.py")
            print("  Sign up free at: https://polygon.io/")
            self.enabled = False
        else:
            self.enabled = True
            print("Polygon.io API initialized and ready!")
    
    def _rate_limit(self):
        """Enforce rate limiting (5 calls/min for free tier)"""
        if not self.enabled:
            return
        
        elapsed = time.time() - self.last_call_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_call_time = time.time()
    
    def get_ticker_details(self, ticker):
        """
        Get comprehensive ticker details
        Returns: dict with company info, market data, fundamentals
        """
        if not self.enabled:
            return None
        
        try:
            self._rate_limit()
            url = f"{self.base_url}/v3/reference/tickers/{ticker}"
            params = {'apiKey': self.api_key}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') != 'OK' or not data.get('results'):
                return None
            
            result = data['results']
            return {
                'ticker': result.get('ticker'),
                'name': result.get('name'),
                'market': result.get('market'),
                'locale': result.get('locale'),
                'primary_exchange': result.get('primary_exchange'),
                'type': result.get('type'),
                'active': result.get('active'),
                'currency_name': result.get('currency_name'),
                'cik': result.get('cik'),
                'composite_figi': result.get('composite_figi'),
                'share_class_figi': result.get('share_class_figi'),
                'market_cap': result.get('market_cap'),
                'phone_number': result.get('phone_number'),
                'address': result.get('address'),
                'description': result.get('description'),
                'sic_code': result.get('sic_code'),
                'sic_description': result.get('sic_description'),
                'ticker_root': result.get('ticker_root'),
                'homepage_url': result.get('homepage_url'),
                'total_employees': result.get('total_employees'),
                'list_date': result.get('list_date'),
                'branding': result.get('branding'),
                'share_class_shares_outstanding': result.get('share_class_shares_outstanding'),
                'weighted_shares_outstanding': result.get('weighted_shares_outstanding'),
                'round_lot': result.get('round_lot')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    Polygon ticker details error for {ticker}: {e}")
            return None
    
    def get_previous_close(self, ticker):
        """
        Get previous day's open, high, low, close, volume
        Returns: dict with OHLCV data
        """
        if not self.enabled:
            return None
        
        try:
            self._rate_limit()
            url = f"{self.base_url}/v2/aggs/ticker/{ticker}/prev"
            params = {'apiKey': self.api_key, 'adjusted': 'true'}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') != 'OK' or not data.get('results'):
                return None
            
            result = data['results'][0]
            return {
                'ticker': data.get('ticker'),
                'open': result.get('o'),
                'high': result.get('h'),
                'low': result.get('l'),
                'close': result.get('c'),
                'volume': result.get('v'),
                'vwap': result.get('vw'),
                'timestamp': result.get('t'),
                'transactions': result.get('n')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    Polygon previous close error for {ticker}: {e}")
            return None
    
    def get_aggregates(self, ticker, days=90):
        """
        Get historical aggregate bars (daily data)
        Returns: list of dict with OHLCV data
        """
        if not self.enabled:
            return None
        
        try:
            self._rate_limit()
            
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            url = f"{self.base_url}/v2/aggs/ticker/{ticker}/range/1/day/{start_date.strftime('%Y-%m-%d')}/{end_date.strftime('%Y-%m-%d')}"
            params = {'apiKey': self.api_key, 'adjusted': 'true', 'sort': 'asc', 'limit': 50000}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') != 'OK' or not data.get('results'):
                return None
            
            bars = []
            for bar in data['results']:
                bars.append({
                    'timestamp': bar.get('t'),
                    'open': bar.get('o'),
                    'high': bar.get('h'),
                    'low': bar.get('l'),
                    'close': bar.get('c'),
                    'volume': bar.get('v'),
                    'vwap': bar.get('vw'),
                    'transactions': bar.get('n')
                })
            
            return bars
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    Polygon aggregates error for {ticker}: {e}")
            return None
    
    def get_snapshot(self, ticker):
        """
        Get current snapshot (real-time quote + prev close + day stats)
        Returns: dict with comprehensive current data
        """
        if not self.enabled:
            return None
        
        try:
            self._rate_limit()
            url = f"{self.base_url}/v2/snapshot/locale/us/markets/stocks/tickers/{ticker}"
            params = {'apiKey': self.api_key}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') != 'OK' or not data.get('ticker'):
                return None
            
            ticker_data = data['ticker']
            day_data = ticker_data.get('day', {})
            prev_day_data = ticker_data.get('prevDay', {})
            min_data = ticker_data.get('min', {})
            
            return {
                'ticker': ticker_data.get('ticker'),
                'updated': ticker_data.get('updated'),
                'day': {
                    'open': day_data.get('o'),
                    'high': day_data.get('h'),
                    'low': day_data.get('l'),
                    'close': day_data.get('c'),
                    'volume': day_data.get('v'),
                    'vwap': day_data.get('vw')
                },
                'prev_day': {
                    'open': prev_day_data.get('o'),
                    'high': prev_day_data.get('h'),
                    'low': prev_day_data.get('l'),
                    'close': prev_day_data.get('c'),
                    'volume': prev_day_data.get('v'),
                    'vwap': prev_day_data.get('vw')
                },
                'last_quote': min_data,
                'todaysChange': ticker_data.get('todaysChange'),
                'todaysChangePerc': ticker_data.get('todaysChangePerc')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    Polygon snapshot error for {ticker}: {e}")
            return None
    
    def get_price(self, ticker):
        """
        Quick price fetch (uses snapshot)
        Returns: float price or None
        """
        snapshot = self.get_snapshot(ticker)
        if snapshot and snapshot.get('prev_day'):
            return snapshot['prev_day'].get('close')
        return None
    
    def get_stock_data(self, ticker):
        """
        Get comprehensive stock data combining multiple endpoints
        Returns: dict with all available data
        """
        if not self.enabled:
            return None
        
        try:
            # Get ticker details
            details = self.get_ticker_details(ticker)
            if not details:
                return None
            
            # Get snapshot for current/previous data
            snapshot = self.get_snapshot(ticker)
            
            # Get historical data (30 days)
            history = self.get_aggregates(ticker, days=30)
            
            # Combine all data
            stock_data = {
                'ticker': ticker,
                'name': details.get('name'),
                'market': details.get('market'),
                'exchange': details.get('primary_exchange'),
                'type': details.get('type'),
                'market_cap': details.get('market_cap'),
                'description': details.get('description'),
                'sector': details.get('sic_description'),
                'homepage': details.get('homepage_url'),
                'employees': details.get('total_employees'),
                'list_date': details.get('list_date')
            }
            
            if snapshot:
                stock_data['current_price'] = snapshot.get('day', {}).get('close')
                stock_data['prev_close'] = snapshot.get('prev_day', {}).get('close')
                stock_data['volume'] = snapshot.get('day', {}).get('volume')
                stock_data['change_percent'] = snapshot.get('todaysChangePerc')
            
            if history:
                stock_data['history'] = history
                stock_data['avg_volume'] = sum(bar['volume'] for bar in history) / len(history) if history else 0
            
            return stock_data
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    Polygon stock data error for {ticker}: {e}")
            return None


# Test function
if __name__ == "__main__":
    print("Testing Polygon.io API...")
    print()
    
    # Check if API key is configured
    if not hasattr(config, 'POLYGON_API_KEY') or not config.POLYGON_API_KEY:
        print("POLYGON_API_KEY not configured in config.py")
        print("To enable Polygon.io:")
        print("1. Sign up free at https://polygon.io/")
        print("2. Get your API key from the dashboard")
        print("3. Add to config.py: POLYGON_API_KEY = 'your_key_here'")
    else:
        api = PolygonAPI()
        
        # Test with AAPL
        print("Testing with AAPL...")
        details = api.get_ticker_details('AAPL')
        if details:
            print(f"Company: {details['name']}")
            print(f"Market Cap: ${details.get('market_cap', 0):,}")
        
        snapshot = api.get_snapshot('AAPL')
        if snapshot:
            prev_close = snapshot.get('prev_day', {}).get('close')
            print(f"Previous Close: ${prev_close}")
        
        print("\nPolygon.io API working!")
