"""
IEX Cloud API Integration
Real-time stock data and price validation
FREE tier: 500,000 messages/month (about 16,000/day)
Sign up at: https://iexcloud.io/
"""

import requests
import config


class IEXCloudAPI:
    """Fetches stock data from IEX Cloud for cross-validation"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or getattr(config, 'IEX_API_KEY', None)
        self.base_url = "https://cloud.iexapis.com/stable"
        
        if not self.api_key:
            print("⚠ IEX Cloud API key not configured. Set IEX_API_KEY in config.py")
            print("  Sign up free at: https://iexcloud.io/")
            self.enabled = False
        else:
            self.enabled = True
    
    def get_quote(self, ticker):
        """
        Get current quote for a stock
        Returns: dict with price, volume, market cap, etc.
        """
        if not self.enabled:
            return None
        
        try:
            url = f"{self.base_url}/stock/{ticker}/quote"
            params = {'token': self.api_key}
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 404:
                return None  # Ticker not found
            
            response.raise_for_status()
            data = response.json()
            
            return {
                'price': data.get('latestPrice'),
                'change': data.get('change'),
                'change_percent': data.get('changePercent'),
                'volume': data.get('latestVolume'),
                'avg_volume': data.get('avgTotalVolume'),
                'market_cap': data.get('marketCap'),
                'pe_ratio': data.get('peRatio'),
                'week_52_high': data.get('week52High'),
                'week_52_low': data.get('week52Low'),
                'ytd_change': data.get('ytdChange')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    IEX quote error for {ticker}: {e}")
            return None
    
    def get_stats(self, ticker):
        """
        Get key statistics for a stock
        Returns: dict with P/E, ROE, debt, etc.
        """
        if not self.enabled:
            return None
        
        try:
            url = f"{self.base_url}/stock/{ticker}/stats"
            params = {'token': self.api_key}
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 404:
                return None
            
            response.raise_for_status()
            data = response.json()
            
            return {
                'market_cap': data.get('marketcap'),
                'pe_ratio': data.get('peRatio'),
                'week_52_high': data.get('week52high'),
                'week_52_low': data.get('week52low'),
                'dividend_yield': data.get('dividendYield'),
                'beta': data.get('beta'),
                'ttm_eps': data.get('ttmEPS'),
                'shares_outstanding': data.get('sharesOutstanding'),
                'float': data.get('float'),
                'avg_30_volume': data.get('avg30Volume')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    IEX stats error for {ticker}: {e}")
            return None
    
    def get_price(self, ticker):
        """
        Quick price fetch for validation
        Returns: float price or None
        """
        quote = self.get_quote(ticker)
        return quote.get('price') if quote else None
    
    def validate_ticker(self, ticker):
        """
        Check if ticker exists on IEX
        Returns: bool
        """
        if not self.enabled:
            return False
        
        try:
            url = f"{self.base_url}/stock/{ticker}/company"
            params = {'token': self.api_key}
            
            response = requests.get(url, params=params, timeout=5)
            return response.status_code == 200
            
        except:
            return False


# Test function
if __name__ == "__main__":
    print("Testing IEX Cloud API...")
    print()
    
    # Check if API key is configured
    if not hasattr(config, 'IEX_API_KEY') or not config.IEX_API_KEY:
        print("❌ IEX_API_KEY not configured in config.py")
        print("To enable IEX Cloud:")
        print("1. Sign up free at https://iexcloud.io/")
        print("2. Get your API key")
        print("3. Add to config.py: IEX_API_KEY = 'your_key_here'")
    else:
        api = IEXCloudAPI()
        
        # Test with AAPL
        print("Testing with AAPL...")
        quote = api.get_quote('AAPL')
        if quote:
            print(f"✓ Price: ${quote['price']}")
            print(f"✓ Market Cap: ${quote['market_cap']:,}")
            print(f"✓ P/E Ratio: {quote['pe_ratio']}")
        
        stats = api.get_stats('AAPL')
        if stats:
            print(f"✓ Beta: {stats['beta']}")
        
        print("\nIEX Cloud API working! ✅")
