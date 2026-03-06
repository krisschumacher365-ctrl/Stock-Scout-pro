"""
Alpha Vantage API Integration
Free API for stock quotes, fundamentals, and technical indicators
Get free API key: https://www.alphavantage.co/support/#api-key
Free tier: 25 API calls per day, 500 calls per month
"""

import requests
import time
import os


class AlphaVantageAPI:
    """Alpha Vantage API client for stock data"""
    
    def __init__(self, api_key=None):
        """
        Initialize Alpha Vantage API client
        
        Args:
            api_key: Alpha Vantage API key (get free at alphavantage.co)
        """
        self.api_key = api_key or os.environ.get('ALPHA_VANTAGE_API_KEY')
        self.base_url = "https://www.alphavantage.co/query"
        
        if not self.api_key:
            print("⚠️  Alpha Vantage API key not set!")
            print("   Get your free key: https://www.alphavantage.co/support/#api-key")
            print("   Then set ALPHA_VANTAGE_API_KEY in config.py")
    
    def _make_request(self, params):
        """Make API request with error handling"""
        if not self.api_key:
            return None
        
        params['apikey'] = self.api_key
        
        try:
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Check for API error messages
            if 'Error Message' in data:
                print(f"    ⚠️  Alpha Vantage error: {data['Error Message']}")
                return None
            
            if 'Note' in data:
                # API call limit reached
                print(f"    ⚠️  Alpha Vantage rate limit: {data['Note']}")
                return None
            
            # Rate limiting - Alpha Vantage recommends max 5 calls/minute
            time.sleep(12)  # 12 seconds = 5 calls/minute max
            
            return data
            
        except Exception as e:
            print(f"    ⚠️  Alpha Vantage request failed: {e}")
            return None
    
    def get_quote(self, ticker):
        """
        Get real-time quote for a stock
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            dict with quote data or None
        """
        params = {
            'function': 'GLOBAL_QUOTE',
            'symbol': ticker
        }
        
        data = self._make_request(params)
        
        if not data or 'Global Quote' not in data:
            return None
        
        quote = data['Global Quote']
        
        if not quote:
            return None
        
        try:
            return {
                'symbol': quote.get('01. symbol'),
                'price': float(quote.get('05. price', 0)),
                'volume': int(quote.get('06. volume', 0)),
                'latest_trading_day': quote.get('07. latest trading day'),
                'previous_close': float(quote.get('08. previous close', 0)),
                'change': float(quote.get('09. change', 0)),
                'change_percent': quote.get('10. change percent', '0%'),
                'source': 'alpha_vantage'
            }
        except (ValueError, KeyError) as e:
            print(f"    ⚠️  Error parsing Alpha Vantage quote: {e}")
            return None
    
    def _safe_float(self, value, default=None):
        """Safely convert value to float, handling None, 'None', '-', and empty strings"""
        if not value or value in ['None', '-', '']:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default
    
    def _safe_int(self, value, default=None):
        """Safely convert value to int, handling None, 'None', '-', and empty strings"""
        if not value or value in ['None', '-', '']:
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default
    
    def get_company_overview(self, ticker):
        """
        Get company fundamentals and overview
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            dict with company data or None
        """
        params = {
            'function': 'OVERVIEW',
            'symbol': ticker
        }
        
        data = self._make_request(params)
        
        if not data or 'Symbol' not in data:
            return None
        
        try:
            return {
                'symbol': data.get('Symbol'),
                'name': data.get('Name'),
                'sector': data.get('Sector'),
                'industry': data.get('Industry'),
                'market_cap': self._safe_int(data.get('MarketCapitalization')),
                'pe_ratio': self._safe_float(data.get('PERatio')),
                'peg_ratio': self._safe_float(data.get('PEGRatio')),
                'price_to_book': self._safe_float(data.get('PriceToBookRatio')),
                'dividend_yield': self._safe_float(data.get('DividendYield')),
                'eps': self._safe_float(data.get('EPS')),
                'revenue_per_share': self._safe_float(data.get('RevenuePerShareTTM')),
                'profit_margin': self._safe_float(data.get('ProfitMargin')),
                'operating_margin': self._safe_float(data.get('OperatingMarginTTM')),
                'roe': self._safe_float(data.get('ReturnOnEquityTTM')),
                'roa': self._safe_float(data.get('ReturnOnAssetsTTM')),
                'revenue_growth': self._safe_float(data.get('QuarterlyRevenueGrowthYOY')),
                'earnings_growth': self._safe_float(data.get('QuarterlyEarningsGrowthYOY')),
                'debt_to_equity': self._safe_float(data.get('DebtToEquity')),
                'current_ratio': self._safe_float(data.get('CurrentRatio')),
                'beta': self._safe_float(data.get('Beta')),
                '52_week_high': self._safe_float(data.get('52WeekHigh')),
                '52_week_low': self._safe_float(data.get('52WeekLow')),
                'source': 'alpha_vantage'
            }
        except (ValueError, KeyError) as e:
            print(f"    ⚠️  Error parsing Alpha Vantage overview: {e}")
            return None
    
    def get_price(self, ticker):
        """
        Quick method to get just the current price
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            float price or None
        """
        quote = self.get_quote(ticker)
        return quote['price'] if quote else None
    
    def validate_ticker(self, ticker):
        """
        Check if a ticker is valid
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            bool - True if valid
        """
        quote = self.get_quote(ticker)
        return quote is not None


# Test function
if __name__ == "__main__":
    print("Alpha Vantage API Module")
    print("=" * 50)
    print()
    print("To use this module:")
    print("1. Get free API key: https://www.alphavantage.co/support/#api-key")
    print("2. Add to config.py: ALPHA_VANTAGE_API_KEY = 'your_key'")
    print("3. Enable: ENABLE_ALPHA_VANTAGE = True")
    print()
    print("Free tier: 25 API calls/day, 500 calls/month")
    print()
    
    # Test with API key if available
    import os
    if 'ALPHA_VANTAGE_API_KEY' in os.environ or os.path.exists('../config.py'):
        print("Testing Alpha Vantage API...")
        try:
            import sys
            sys.path.insert(0, '..')
            import config
            api_key = getattr(config, 'ALPHA_VANTAGE_API_KEY', None)
            
            if api_key:
                api = AlphaVantageAPI(api_key)
                
                # Test with Apple
                print("\nTesting AAPL quote:")
                quote = api.get_quote('AAPL')
                if quote:
                    print(f"  Price: ${quote['price']:.2f}")
                    print(f"  Volume: {quote['volume']:,}")
                    print(f"  Change: {quote['change_percent']}")
                
                print("\nTesting AAPL overview:")
                overview = api.get_company_overview('AAPL')
                if overview:
                    print(f"  Name: {overview['name']}")
                    print(f"  Sector: {overview['sector']}")
                    print(f"  P/E Ratio: {overview['pe_ratio']}")
                    print(f"  Profit Margin: {overview['profit_margin']:.2%}" if overview['profit_margin'] else "  Profit Margin: N/A")
            else:
                print("No API key found in config.py")
        except Exception as e:
            print(f"Test error: {e}")
    else:
        print("Set ALPHA_VANTAGE_API_KEY environment variable or add to config.py to test")
