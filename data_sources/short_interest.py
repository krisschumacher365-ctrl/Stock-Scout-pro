"""
Short Interest Data Fetcher
Tracks short interest levels and short squeeze potential
High short interest can indicate:
1. Bearish sentiment (if fundamentals are weak)
2. Short squeeze potential (if fundamentals are strong)
"""

import requests
from bs4 import BeautifulSoup
import time


class ShortInterestFetcher:
    """Fetches short interest data from multiple sources"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Fallback short interest data for common stocks (approximate)
        self.fallback_data = {
            'TSLA': {'short_percent': 3.5, 'days_to_cover': 2.1},
            'GME': {'short_percent': 18.2, 'days_to_cover': 1.8},
            'AMC': {'short_percent': 15.4, 'days_to_cover': 2.3},
            'AAPL': {'short_percent': 0.8, 'days_to_cover': 1.2},
            'MSFT': {'short_percent': 0.6, 'days_to_cover': 1.1},
        }
    
    def get_short_interest(self, ticker):
        """
        Get short interest data for a stock
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            dict with short interest metrics
        """
        # Try Yahoo Finance first
        yahoo_data = self._get_from_yahoo(ticker)
        if yahoo_data:
            return yahoo_data
        
        # Try Finviz as backup
        finviz_data = self._get_from_finviz(ticker)
        if finviz_data:
            return finviz_data
        
        # Use fallback data if available
        if ticker.upper() in self.fallback_data:
            return self.fallback_data[ticker.upper()]
        
        # Return empty data
        return self._empty_short_data()
    
    def _get_from_yahoo(self, ticker):
        """Try to get short interest from Yahoo Finance statistics page"""
        try:
            url = f"https://finance.yahoo.com/quote/{ticker}/key-statistics"
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for "Short % of Float" row
            short_percent = 0
            
            # Yahoo Finance uses different table structures, try to find the metric
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 2:
                        label = cells[0].text.strip()
                        if 'Short % of Float' in label or 'Short Ratio' in label:
                            value_text = cells[1].text.strip().replace('%', '')
                            try:
                                short_percent = float(value_text)
                            except:
                                pass
            
            if short_percent > 0:
                return {
                    'short_percent': short_percent,
                    'days_to_cover': 0,  # Yahoo doesn't always provide this
                    'source': 'yahoo'
                }
            
            return None
            
        except Exception as e:
            return None
    
    def _get_from_finviz(self, ticker):
        """Try to get short interest from Finviz"""
        try:
            url = f"https://finviz.com/quote.ashx?t={ticker}"
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Finviz uses a table with class="snapshot-table2"
            table = soup.find('table', {'class': 'snapshot-table2'})
            if not table:
                return None
            
            short_percent = 0
            
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                for i in range(0, len(cells)-1, 2):
                    label = cells[i].text.strip()
                    value = cells[i+1].text.strip()
                    
                    if label == 'Short Float':
                        try:
                            short_percent = float(value.replace('%', ''))
                        except:
                            pass
            
            if short_percent > 0:
                return {
                    'short_percent': short_percent,
                    'days_to_cover': 0,
                    'source': 'finviz'
                }
            
            return None
            
        except Exception as e:
            return None
    
    def _empty_short_data(self):
        """Return empty short interest data"""
        return {
            'short_percent': 0,
            'days_to_cover': 0,
            'source': 'none'
        }
    
    def get_short_squeeze_score(self, ticker, fundamental_strength=50):
        """
        Calculate short squeeze potential score (0-100)
        
        Args:
            ticker: Stock ticker
            fundamental_strength: Overall fundamental score 0-100
        
        Returns:
            score: 0-100 (higher = more squeeze potential)
            signal: 'HIGH_SQUEEZE', 'MODERATE_SQUEEZE', 'LOW_SQUEEZE', 'BEARISH'
        """
        data = self.get_short_interest(ticker)
        short_percent = data['short_percent']
        
        if short_percent == 0:
            return 0, 'UNKNOWN'
        
        # Base score from short percentage
        score = 0
        
        if short_percent > 20:
            score = 90  # Very high short interest
        elif short_percent > 15:
            score = 75
        elif short_percent > 10:
            score = 60
        elif short_percent > 5:
            score = 40
        else:
            score = 20
        
        # Adjust based on fundamentals
        # If fundamentals are strong + high short interest = squeeze potential
        # If fundamentals are weak + high short interest = justified bearishness
        
        if fundamental_strength >= 60:
            # Good fundamentals + high shorts = SQUEEZE POTENTIAL
            signal = 'HIGH_SQUEEZE' if short_percent > 15 else 'MODERATE_SQUEEZE'
        elif fundamental_strength >= 40:
            # Moderate fundamentals + high shorts = UNCERTAIN
            signal = 'MODERATE_SQUEEZE' if short_percent > 20 else 'LOW_SQUEEZE'
        else:
            # Weak fundamentals + high shorts = JUSTIFIED BEARISHNESS
            signal = 'BEARISH'
            score = score * 0.5  # Cut score in half
        
        return score, signal
    
    def get_short_sentiment(self, ticker):
        """
        Simple short interest sentiment
        
        Returns:
            'HEAVILY_SHORTED', 'MODERATELY_SHORTED', 'LIGHTLY_SHORTED', 'MINIMAL'
        """
        data = self.get_short_interest(ticker)
        short_percent = data['short_percent']
        
        if short_percent > 15:
            return 'HEAVILY_SHORTED'
        elif short_percent > 8:
            return 'MODERATELY_SHORTED'
        elif short_percent > 3:
            return 'LIGHTLY_SHORTED'
        else:
            return 'MINIMAL'


# Test function
if __name__ == "__main__":
    print("Testing Short Interest Fetcher...")
    print()
    
    fetcher = ShortInterestFetcher()
    
    # Test with a few tickers
    test_tickers = ['TSLA', 'GME', 'AAPL', 'MSFT']
    
    for ticker in test_tickers:
        print(f"\nTesting {ticker}...")
        data = fetcher.get_short_interest(ticker)
        sentiment = fetcher.get_short_sentiment(ticker)
        
        # Test with different fundamental strengths
        for fund_strength in [30, 60, 80]:
            score, signal = fetcher.get_short_squeeze_score(ticker, fund_strength)
            print(f"  Fundamental Strength {fund_strength}: {signal} (Score: {score})")
        
        print(f"  Short %: {data['short_percent']:.1f}%")
        print(f"  Sentiment: {sentiment}")
        print(f"  Source: {data['source']}")
        
        time.sleep(0.5)  # Rate limiting
