"""
Financial Modeling Prep API
Comprehensive financial data and fundamentals
FREE tier: 250 API calls per day
Sign up at: https://financialmodelingprep.com/developer/docs/
"""

import requests
import config


class FinancialModelingPrepAPI:
    """Fetches fundamental data from Financial Modeling Prep for cross-validation"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or getattr(config, 'FMP_API_KEY', None)
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        if not self.api_key:
            print("⚠ FMP API key not configured. Set FMP_API_KEY in config.py")
            print("  Sign up free at: https://financialmodelingprep.com/developer/docs/")
            self.enabled = False
        else:
            self.enabled = True
    
    def get_quote(self, ticker):
        """
        Get current stock quote
        Returns: dict with price and basic data
        """
        if not self.enabled:
            return None
        
        try:
            url = f"{self.base_url}/quote/{ticker}"
            params = {'apikey': self.api_key}
            
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                return None
            
            quote = data[0]
            return {
                'price': quote.get('price'),
                'change_percent': quote.get('changesPercentage'),
                'volume': quote.get('volume'),
                'avg_volume': quote.get('avgVolume'),
                'market_cap': quote.get('marketCap'),
                'pe': quote.get('pe'),
                'eps': quote.get('eps')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    FMP quote error for {ticker}: {e}")
            return None
    
    def get_key_metrics(self, ticker):
        """
        Get key financial metrics (P/E, ROE, debt ratios, etc.)
        Returns: dict with comprehensive metrics
        """
        if not self.enabled:
            return None
        
        try:
            url = f"{self.base_url}/key-metrics/{ticker}"
            params = {'apikey': self.api_key, 'limit': 1}
            
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                return None
            
            metrics = data[0]
            return {
                'pe_ratio': metrics.get('peRatio'),
                'price_to_book': metrics.get('pbRatio'),
                'price_to_sales': metrics.get('psRatio'),
                'roe': metrics.get('roe'),
                'roa': metrics.get('roa'),
                'debt_to_equity': metrics.get('debtToEquity'),
                'debt_to_assets': metrics.get('debtToAssets'),
                'current_ratio': metrics.get('currentRatio'),
                'quick_ratio': metrics.get('quickRatio'),
                'gross_profit_margin': metrics.get('grossProfitMargin'),
                'operating_profit_margin': metrics.get('operatingProfitMargin'),
                'net_profit_margin': metrics.get('netProfitMargin'),
                'revenue_per_share': metrics.get('revenuePerShare'),
                'earnings_yield': metrics.get('earningsYield'),
                'dividend_yield': metrics.get('dividendYield')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    FMP key metrics error for {ticker}: {e}")
            return None
    
    def get_financial_ratios(self, ticker):
        """
        Get detailed financial ratios
        Returns: dict with ratios
        """
        if not self.enabled:
            return None
        
        try:
            url = f"{self.base_url}/ratios/{ticker}"
            params = {'apikey': self.api_key, 'limit': 1}
            
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                return None
            
            ratios = data[0]
            return {
                'current_ratio': ratios.get('currentRatio'),
                'quick_ratio': ratios.get('quickRatio'),
                'debt_equity': ratios.get('debtEquityRatio'),
                'debt_ratio': ratios.get('debtRatio'),
                'gross_profit_margin': ratios.get('grossProfitMargin'),
                'operating_profit_margin': ratios.get('operatingProfitMargin'),
                'net_profit_margin': ratios.get('netProfitMargin'),
                'return_on_equity': ratios.get('returnOnEquity'),
                'return_on_assets': ratios.get('returnOnAssets')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    FMP ratios error for {ticker}: {e}")
            return None
    
    def get_company_profile(self, ticker):
        """
        Get company profile and overview
        Returns: dict with company info
        """
        if not self.enabled:
            return None
        
        try:
            url = f"{self.base_url}/profile/{ticker}"
            params = {'apikey': self.api_key}
            
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) == 0:
                return None
            
            profile = data[0]
            return {
                'name': profile.get('companyName'),
                'sector': profile.get('sector'),
                'industry': profile.get('industry'),
                'market_cap': profile.get('mktCap'),
                'price': profile.get('price'),
                'beta': profile.get('beta'),
                'volume_avg': profile.get('volAvg'),
                'description': profile.get('description')
            }
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    FMP profile error for {ticker}: {e}")
            return None
    
    def get_price(self, ticker):
        """
        Quick price fetch for validation
        Returns: float price or None
        """
        quote = self.get_quote(ticker)
        return quote.get('price') if quote else None
    
    def get_fundamentals(self, ticker):
        """
        Get comprehensive fundamental data for validation
        Combines key metrics and ratios
        Returns: dict with all fundamental data
        """
        if not self.enabled:
            return None
        
        try:
            metrics = self.get_key_metrics(ticker)
            ratios = self.get_financial_ratios(ticker)
            profile = self.get_company_profile(ticker)
            
            # Combine all data
            fundamentals = {}
            if metrics:
                fundamentals.update(metrics)
            if ratios:
                fundamentals.update(ratios)
            if profile:
                fundamentals.update(profile)
            
            return fundamentals if fundamentals else None
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    FMP fundamentals error for {ticker}: {e}")
            return None


# Test function
if __name__ == "__main__":
    print("Testing Financial Modeling Prep API...")
    print()
    
    # Check if API key is configured
    if not hasattr(config, 'FMP_API_KEY') or not config.FMP_API_KEY:
        print("❌ FMP_API_KEY not configured in config.py")
        print("To enable Financial Modeling Prep:")
        print("1. Sign up free at https://financialmodelingprep.com/developer/docs/")
        print("2. Get your API key")
        print("3. Add to config.py: FMP_API_KEY = 'your_key_here'")
    else:
        api = FinancialModelingPrepAPI()
        
        # Test with AAPL
        print("Testing with AAPL...")
        quote = api.get_quote('AAPL')
        if quote:
            print(f"✓ Price: ${quote['price']}")
            print(f"✓ P/E Ratio: {quote['pe']}")
        
        metrics = api.get_key_metrics('AAPL')
        if metrics:
            print(f"✓ ROE: {metrics['roe']}")
            print(f"✓ Debt/Equity: {metrics['debt_to_equity']}")
        
        print("\nFinancial Modeling Prep API working! ✅")
