"""
Insider Trading Data Fetcher
Tracks insider buying/selling activity from SEC Form 4 filings
Uses OpenInsider.com for free data
Bullish signal: Recent insider buying
Bearish signal: Heavy insider selling
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta


class InsiderTradingFetcher:
    """Fetches insider trading data from OpenInsider"""
    
    def __init__(self):
        self.base_url = "http://openinsider.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_recent_insider_activity(self, ticker, days=30):
        """
        Get insider trading activity for a stock
        
        Args:
            ticker: Stock ticker symbol
            days: Look back period (default 30 days)
        
        Returns:
            dict with insider activity summary
        """
        try:
            # OpenInsider ticker page
            url = f"{self.base_url}/screener?s={ticker}&o=&pl=&ph=&ll=&lh=&fd={days}&fdr=&td=0&tdr=&fdlyl=&fdlyh=&daysago=&xp=1&vl=&vh=&ocl=&och=&sic1=-1&sicl=100&sich=9999&grp=0&nfl=&nfh=&nil=&nih=&nol=&noh=&v2l=&v2h=&oc2l=&oc2h=&sortcol=0&cnt=100&page=1"
            
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find the transactions table
            table = soup.find('table', {'class': 'tinytable'})
            
            if not table:
                return self._empty_insider_data()
            
            # Parse transactions
            buys = 0
            sells = 0
            buy_value = 0
            sell_value = 0
            
            rows = table.find_all('tr')[1:]  # Skip header
            
            for row in rows:
                cols = row.find_all('td')
                if len(cols) < 8:
                    continue
                
                # Column 5 is usually transaction type (P=Purchase, S=Sale)
                trans_type = cols[4].text.strip()
                
                # Column 8 is usually value
                try:
                    value_text = cols[7].text.strip().replace('$', '').replace(',', '')
                    value = float(value_text) if value_text else 0
                except:
                    value = 0
                
                if trans_type == 'P':  # Purchase
                    buys += 1
                    buy_value += value
                elif trans_type == 'S':  # Sale
                    sells += 1
                    sell_value += value
            
            # Calculate net activity
            net_transactions = buys - sells
            net_value = buy_value - sell_value
            
            return {
                'buys': buys,
                'sells': sells,
                'buy_value': buy_value,
                'sell_value': sell_value,
                'net_transactions': net_transactions,
                'net_value': net_value,
                'has_activity': (buys + sells) > 0
            }
            
        except Exception as e:
            # Return empty data if fetch fails
            return self._empty_insider_data()
    
    def _empty_insider_data(self):
        """Return empty insider data structure"""
        return {
            'buys': 0,
            'sells': 0,
            'buy_value': 0,
            'sell_value': 0,
            'net_transactions': 0,
            'net_value': 0,
            'has_activity': False
        }
    
    def get_insider_score(self, ticker, days=30):
        """
        Calculate insider activity score (0-100)
        
        Returns:
            score: 0-100 (50 = neutral, >50 = bullish, <50 = bearish)
            signal: 'BULLISH', 'BEARISH', or 'NEUTRAL'
        """
        activity = self.get_recent_insider_activity(ticker, days)
        
        if not activity['has_activity']:
            return 50, 'NEUTRAL'  # No insider activity
        
        buys = activity['buys']
        sells = activity['sells']
        net_value = activity['net_value']
        
        # Base score starts at 50 (neutral)
        score = 50
        
        # Add points for buying
        if buys > 0:
            score += min(buys * 10, 30)  # Up to +30 for multiple buys
        
        # Add points for buy value
        if net_value > 0:
            if net_value > 1000000:  # >$1M net buying
                score += 20
            elif net_value > 100000:  # >$100k net buying
                score += 10
        
        # Subtract points for selling
        if sells > 0:
            score -= min(sells * 8, 25)  # Up to -25 for multiple sells
        
        # Subtract points for sell value
        if net_value < 0:
            if net_value < -1000000:  # >$1M net selling
                score -= 20
            elif net_value < -100000:  # >$100k net selling
                score -= 10
        
        # Clamp score to 0-100
        score = max(0, min(100, score))
        
        # Determine signal
        if score >= 65:
            signal = 'BULLISH'
        elif score <= 35:
            signal = 'BEARISH'
        else:
            signal = 'NEUTRAL'
        
        return score, signal


# Test function
if __name__ == "__main__":
    print("Testing Insider Trading Fetcher...")
    print()
    
    fetcher = InsiderTradingFetcher()
    
    # Test with a few tickers
    test_tickers = ['AAPL', 'TSLA', 'MSFT']
    
    for ticker in test_tickers:
        print(f"\nTesting {ticker}...")
        activity = fetcher.get_recent_insider_activity(ticker, days=30)
        score, signal = fetcher.get_insider_score(ticker, days=30)
        
        print(f"  Buys: {activity['buys']}")
        print(f"  Sells: {activity['sells']}")
        print(f"  Net Value: ${activity['net_value']:,.0f}")
        print(f"  Score: {score}/100")
        print(f"  Signal: {signal}")
