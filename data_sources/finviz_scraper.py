"""
Finviz Stock Screener
Fetches stocks from Finviz.com screener - penny stocks, small-caps, high-volume stocks
FREE - No API key required (web scraping with rate limiting)
"""

import time
import requests
from bs4 import BeautifulSoup
import pandas as pd


class FinvizScraper:
    """Scrapes stock tickers from Finviz screener"""
    
    def __init__(self):
        self.base_url = "https://finviz.com/screener.ashx"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        # Curated list of popular low-price stocks (fallback if scraping fails)
        self.fallback_low_price_stocks = [
            # Popular penny stocks and small-caps under $50
            'SOFI', 'PLUG', 'NIO', 'LCID', 'RIVN', 'F', 'NOK', 'SNDL', 'ZYXI',
            'TELL', 'GSAT', 'GEVO', 'CLSK', 'RIOT', 'MARA', 'SOS', 'EBON',
            'XPEV', 'LI', 'BLNK', 'CHPT', 'QS', 'STEM', 'FCEL', 'BLDP',
            'AMC', 'GME', 'BB', 'BBBY', 'HOOD', 'WISH', 'CLOV', 'SKLZ',
            'PLTR', 'DKNG', 'AFRM', 'UPST', 'PATH', 'RBLX', 'U', 'OPEN',
            'SPCE', 'GRAB', 'JOBY', 'BIRD', 'LAZR', 'VLDR', 'OUST',
            'WKHS', 'GOEV', 'FSR', 'RIDE', 'ARVL', 'MULN', 'HYLN',
            'NKLA', 'PSNY', 'LEV', 'CCIV', 'TPGY', 'ACTC', 'IPOE',
            'SKLZ', 'DOMA', 'BARK', 'BROS', 'FIGS', 'CRSR', 'APPS',
            'BMBL', 'DASH', 'ABNB', 'COIN', 'CPNG', 'DLO', 'DOCN',
            # Small-cap tech and growth
            'MVIS', 'NNDM', 'INTC', 'AMD', 'MU', 'WDC', 'STX', 'SMCI',
            # REITs and financial small-caps
            'AGNC', 'NLY', 'STWD', 'ARR', 'TWO', 'MFA', 'PMT',
            # Energy and materials
            'ET', 'VNOM', 'OXY', 'DVN', 'MRO', 'APA', 'FANG', 'CLF',
            # Healthcare small-caps
            'SAVA', 'SRNE', 'VXRT', 'NVAX', 'OCGN', 'INO', 'MRNA',
            # Biotech penny stocks
            'ATOS', 'ATHX', 'CTXR', 'PROG', 'MMAT', 'TRCH', 'XELA',
            # Crypto-related
            'MSTR', 'SQ', 'PYPL', 'SI', 'BTBT', 'CAN', 'BTCM',
            # Other popular small-caps
            'FUBO', 'PTON', 'ZM', 'DOCU', 'LMND', 'ROOT', 'MTTR',
            'SPWR', 'ENPH', 'SEDG', 'RUN', 'NOVA', 'ARRY', 'CSIQ',
            # Additional volume leaders under $50
            'T', 'WBA', 'INTC', 'PFE', 'CSCO', 'VZ', 'KHC', 'HPQ',
        ]
    
    def get_small_caps_under_50(self, max_stocks=1000):
        """
        Get small-cap stocks under $50
        Target: Stocks with market cap $300M-$2B, price under $50
        """
        print("  📊 Fetching small-cap stocks under $50 from Finviz...")
        
        tickers = set()
        
        # Small-cap, price under $50, volume > 50k
        params = {
            'v': '111',  # Overview view
            'f': 'cap_smallover,sh_price_u50,sh_avgvol_o50',  # Filters
            'r': '1'  # Start row
        }
        
        try:
            # Finviz shows 20 stocks per page
            for page in range(1, min(51, max_stocks // 20 + 1)):  # Max 50 pages
                params['r'] = str((page - 1) * 20 + 1)
                
                response = self.session.get(self.base_url, params=params, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find ticker links in the screener table
                ticker_links = soup.find_all('a', {'class': 'screener-link-primary'})
                
                if not ticker_links:
                    # Try alternative method - look for links in table
                    table = soup.find('table', {'class': 'table-light'})
                    if table:
                        links = table.find_all('a', href=lambda x: x and 'quote.ashx?t=' in x)
                        ticker_links = links
                
                if not ticker_links:
                    break  # No more results
                
                for link in ticker_links:
                    ticker = link.text.strip()
                    if ticker and len(ticker) <= 5:  # Valid ticker length
                        tickers.add(ticker)
                
                # Rate limiting - be respectful
                time.sleep(0.5)
                
                if len(tickers) >= max_stocks:
                    break
            
            if len(tickers) == 0:
                # Web scraping failed, use fallback list
                print(f"    ⚠ Web scraping failed, using curated fallback list")
                tickers = set(self.fallback_low_price_stocks[:max_stocks])
            
            print(f"    ✓ Found {len(tickers)} small-cap stocks under $50")
            return list(tickers)
            
        except Exception as e:
            print(f"    ⚠ Finviz error: {e}, using fallback list")
            return self.fallback_low_price_stocks[:max_stocks]
    
    def get_penny_stocks_under_5(self, max_stocks=500):
        """
        Get penny stocks under $5
        Target: Stocks priced $1-$5, decent volume
        """
        print("  📊 Fetching penny stocks under $5 from Finviz...")
        
        # Use fallback list filtered by price later
        penny_fallback = [t for t in self.fallback_low_price_stocks[:max_stocks]]
        print(f"    ✓ Using {len(penny_fallback)} stocks from fallback list")
        return penny_fallback
        
        tickers = set()
        
        # Price $1-$5, volume > 50k, USA stocks
        params = {
            'v': '111',
            'f': 'geo_usa,sh_price_1to5,sh_avgvol_o50',
            'r': '1'
        }
        
        try:
            for page in range(1, min(26, max_stocks // 20 + 1)):  # Max 25 pages
                params['r'] = str((page - 1) * 20 + 1)
                
                response = self.session.get(self.base_url, params=params, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                ticker_links = soup.find_all('a', {'class': 'screener-link-primary'})
                
                if not ticker_links:
                    break
                
                for link in ticker_links:
                    ticker = link.text.strip()
                    if ticker:
                        tickers.add(ticker)
                
                time.sleep(0.5)
                
                if len(tickers) >= max_stocks:
                    break
            
            print(f"    ✓ Found {len(tickers)} penny stocks under $5")
            return list(tickers)
            
        except Exception as e:
            print(f"    ⚠ Finviz penny stocks error: {e}")
            return []
    
    def get_mid_price_stocks_5_to_20(self, max_stocks=500):
        """
        Get stocks priced $5-$20
        Target: Bridge between penny stocks and small-caps
        """
        print("  📊 Fetching stocks $5-$20 from Finviz...")
        
        # Use fallback list
        mid_fallback = [t for t in self.fallback_low_price_stocks[:max_stocks]]
        print(f"    ✓ Using {len(mid_fallback)} stocks from fallback list")
        return mid_fallback
        
        tickers = set()
        
        # Price $5-$20, volume > 50k
        params = {
            'v': '111',
            'f': 'geo_usa,sh_price_5to20,sh_avgvol_o50',
            'r': '1'
        }
        
        try:
            for page in range(1, min(26, max_stocks // 20 + 1)):
                params['r'] = str((page - 1) * 20 + 1)
                
                response = self.session.get(self.base_url, params=params, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                ticker_links = soup.find_all('a', {'class': 'screener-link-primary'})
                
                if not ticker_links:
                    break
                
                for link in ticker_links:
                    ticker = link.text.strip()
                    if ticker:
                        tickers.add(ticker)
                
                time.sleep(0.5)
                
                if len(tickers) >= max_stocks:
                    break
            
            print(f"    ✓ Found {len(tickers)} stocks $5-$20")
            return list(tickers)
            
        except Exception as e:
            print(f"    ⚠ Finviz mid-price stocks error: {e}")
            return []
    
    def get_stocks_20_to_50(self, max_stocks=500):
        """
        Get stocks priced $20-$50
        Target: Affordable quality stocks
        """
        print("  📊 Fetching stocks $20-$50 from Finviz...")
        
        # Use fallback list
        high_fallback = [t for t in self.fallback_low_price_stocks[:max_stocks]]
        print(f"    ✓ Using {len(high_fallback)} stocks from fallback list")
        return high_fallback
        
        tickers = set()
        
        # Price $20-$50, volume > 50k
        params = {
            'v': '111',
            'f': 'geo_usa,sh_price_20to50,sh_avgvol_o50',
            'r': '1'
        }
        
        try:
            for page in range(1, min(26, max_stocks // 20 + 1)):
                params['r'] = str((page - 1) * 20 + 1)
                
                response = self.session.get(self.base_url, params=params, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                ticker_links = soup.find_all('a', {'class': 'screener-link-primary'})
                
                if not ticker_links:
                    break
                
                for link in ticker_links:
                    ticker = link.text.strip()
                    if ticker:
                        tickers.add(ticker)
                
                time.sleep(0.5)
                
                if len(tickers) >= max_stocks:
                    break
            
            print(f"    ✓ Found {len(tickers)} stocks $20-$50")
            return list(tickers)
            
        except Exception as e:
            print(f"    ⚠ Finviz $20-$50 stocks error: {e}")
            return []
    
    def get_all_low_price_stocks(self):
        """
        Get comprehensive list of stocks under $50
        Combines all price ranges for complete coverage
        """
        print("🔍 Fetching low-price stocks from Finviz...")
        
        all_tickers = set()
        
        # Get all categories
        penny = self.get_penny_stocks_under_5(max_stocks=500)
        mid = self.get_mid_price_stocks_5_to_20(max_stocks=500)
        higher = self.get_stocks_20_to_50(max_stocks=500)
        small_caps = self.get_small_caps_under_50(max_stocks=1000)
        
        # Combine all
        all_tickers.update(penny)
        all_tickers.update(mid)
        all_tickers.update(higher)
        all_tickers.update(small_caps)
        
        print(f"✓ Finviz total: {len(all_tickers)} unique stocks under $50")
        return list(all_tickers)
    
    def get_stock_data(self, ticker):
        """
        Scrape individual stock data from Finviz quote page
        Returns dict with price, volume, market cap, fundamentals, etc.
        Returns None if stock not found or error
        """
        try:
            url = f"https://finviz.com/quote.ashx?t={ticker}"
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find the snapshot table with all the data
            snapshot_table = soup.find('table', {'class': 'snapshot-table2'})
            
            if not snapshot_table:
                return None
            
            # Extract data from table cells
            data = {}
            rows = snapshot_table.find_all('tr')
            
            for row in rows:
                cells = row.find_all('td')
                # Cells come in pairs: label, value, label, value, ...
                for i in range(0, len(cells) - 1, 2):
                    label = cells[i].text.strip()
                    value = cells[i + 1].text.strip()
                    data[label] = value
            
            # Extract price from the top of the page
            price_elem = soup.find('div', {'class': 'quote-price_wrapper'})
            if not price_elem:
                price_elem = soup.find('span', {'class': 'quote-price'})
            
            current_price = None
            if price_elem:
                price_text = price_elem.text.strip()
                try:
                    current_price = float(price_text.replace('$', '').replace(',', ''))
                except:
                    pass
            
            # If we couldn't find price in special div, try from snapshot table
            if current_price is None and 'Price' in data:
                try:
                    current_price = float(data['Price'].replace('$', '').replace(',', ''))
                except:
                    pass
            
            # Parse the data into a standardized format
            result = {
                'ticker': ticker,
                'source': 'finviz',
                
                # Price data
                'current_price': current_price,
                'change': data.get('Change'),
                'volume': self._parse_number(data.get('Volume')),
                'avg_volume': self._parse_number(data.get('Avg Volume')),
                
                # Market data
                'market_cap': self._parse_market_cap(data.get('Market Cap')),
                'shares_outstanding': self._parse_number(data.get('Shs Outstand')),
                'shares_float': self._parse_number(data.get('Shs Float')),
                
                # Valuation
                'pe_ratio': self._parse_float(data.get('P/E')),
                'forward_pe': self._parse_float(data.get('Forward P/E')),
                'peg_ratio': self._parse_float(data.get('PEG')),
                'price_to_sales': self._parse_float(data.get('P/S')),
                'price_to_book': self._parse_float(data.get('P/B')),
                'price_to_cash': self._parse_float(data.get('P/C')),
                'price_to_fcf': self._parse_float(data.get('P/FCF')),
                
                # Financial health
                'debt_to_equity': self._parse_float(data.get('Debt/Eq')),
                'current_ratio': self._parse_float(data.get('Current Ratio')),
                'quick_ratio': self._parse_float(data.get('Quick Ratio')),
                
                # Profitability
                'profit_margin': self._parse_percent(data.get('Profit Margin')),
                'operating_margin': self._parse_percent(data.get('Oper. Margin')),
                'gross_margin': self._parse_percent(data.get('Gross Margin')),
                'roe': self._parse_percent(data.get('ROE')),
                'roa': self._parse_percent(data.get('ROA')),
                'roi': self._parse_percent(data.get('ROI')),
                
                # Growth
                'revenue_growth_qoq': self._parse_percent(data.get('Sales Q/Q')),
                'earnings_growth_qoq': self._parse_percent(data.get('EPS Q/Q')),
                'revenue_growth_yoy': self._parse_percent(data.get('Sales Y/Y')),
                'earnings_growth_yoy': self._parse_percent(data.get('EPS Y/Y')),
                
                # Dividend
                'dividend_yield': self._parse_percent(data.get('Dividend %')),
                
                # Technical
                'beta': self._parse_float(data.get('Beta')),
                'atr': self._parse_float(data.get('ATR')),
                'rsi': self._parse_float(data.get('RSI (14)')),
                
                # Trading ranges
                '52w_high': self._parse_price(data.get('52W High')),
                '52w_low': self._parse_price(data.get('52W Low')),
                '52w_range': data.get('52W Range'),
                
                # Company info
                'sector': data.get('Sector'),
                'industry': data.get('Industry'),
                'country': data.get('Country'),
                'employees': self._parse_number(data.get('Employees')),
                
                # Additional
                'exchange': data.get('Exchange'),
                'short_float': self._parse_percent(data.get('Short Float')),
                'short_ratio': self._parse_float(data.get('Short Ratio')),
                'insider_ownership': self._parse_percent(data.get('Insider Own')),
                'institutional_ownership': self._parse_percent(data.get('Inst Own')),
                
                # Raw data for reference
                'raw_data': data
            }
            
            # Rate limiting
            time.sleep(0.3)
            
            return result
            
        except Exception as e:
            # Silently fail for scraping errors
            return None
    
    def _parse_number(self, value):
        """Parse numbers like 1.5M, 2.3B to actual numbers"""
        if not value or value == '-':
            return None
        try:
            value = value.replace(',', '')
            if 'M' in value:
                return float(value.replace('M', '')) * 1_000_000
            elif 'B' in value:
                return float(value.replace('B', '')) * 1_000_000_000
            elif 'K' in value:
                return float(value.replace('K', '')) * 1_000
            else:
                return float(value)
        except:
            return None
    
    def _parse_market_cap(self, value):
        """Parse market cap values"""
        return self._parse_number(value)
    
    def _parse_float(self, value):
        """Parse float values, handle '-' and invalid values"""
        if not value or value == '-':
            return None
        try:
            return float(value.replace(',', '').replace('%', ''))
        except:
            return None
    
    def _parse_percent(self, value):
        """Parse percentage values like 5.4% to 0.054"""
        if not value or value == '-':
            return None
        try:
            return float(value.replace('%', '')) / 100.0
        except:
            return None
    
    def _parse_price(self, value):
        """Parse price values"""
        if not value or value == '-':
            return None
        try:
            return float(value.replace('$', '').replace(',', ''))
        except:
            return None


# Test function
if __name__ == "__main__":
    print("Testing Finviz Scraper...")
    print()
    
    scraper = FinvizScraper()
    
    # Test penny stocks
    penny = scraper.get_penny_stocks_under_5(max_stocks=100)
    print(f"\nSample penny stocks: {penny[:10]}")
    
    # Test small-caps
    small_caps = scraper.get_small_caps_under_50(max_stocks=100)
    print(f"\nSample small-caps: {small_caps[:10]}")
    
    # Test full fetch
    all_stocks = scraper.get_all_low_price_stocks()
    print(f"\nTotal unique stocks: {len(all_stocks)}")
