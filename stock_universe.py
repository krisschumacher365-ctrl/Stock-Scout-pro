"""
Stock Universe Manager
Manages the complete list of tradable stocks and provides dynamic category-based selection.
Downloads and caches NYSE/NASDAQ stocks, categorizes them, and rotates through unscanned stocks.
"""

import json
import random
import requests
from pathlib import Path
from datetime import datetime, timedelta
import sqlite3


class StockUniverse:
    """
    Manages a complete universe of stocks with categorization and rotation.
    - Downloads all NYSE/NASDAQ tickers
    - Categorizes by sector, market cap, type
    - Tracks which stocks have been scanned
    - Provides fresh stocks each time
    """
    
    def __init__(self, data_dir=None):
        self.data_dir = Path(data_dir) if data_dir else Path(__file__).parent
        self.universe_file = self.data_dir / "stock_universe.json"
        self.scanned_db = self.data_dir / "scanned_stocks.db"
        self.universe = {}
        self.categories = {}
        self._setup_db()
        self._load_or_fetch_universe()
    
    def _setup_db(self):
        """Track which stocks have been scanned recently"""
        conn = sqlite3.connect(self.scanned_db)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS scanned (
                ticker TEXT PRIMARY KEY,
                last_scanned TEXT,
                scan_count INTEGER DEFAULT 1
            )
        ''')
        conn.commit()
        conn.close()
    
    def _load_or_fetch_universe(self):
        """Load cached universe or fetch fresh"""
        if self.universe_file.exists():
            age = datetime.now() - datetime.fromtimestamp(self.universe_file.stat().st_mtime)
            if age < timedelta(days=7):  # Refresh weekly
                with open(self.universe_file) as f:
                    data = json.load(f)
                    self.universe = data.get('stocks', {})
                    self.categories = data.get('categories', {})
                    print(f"StockUniverse: Loaded {len(self.universe)} stocks from cache")
                    return
        
        # Fetch fresh data
        self._fetch_all_stocks()
    
    def _fetch_all_stocks(self):
        """Fetch complete stock list from multiple sources"""
        print("StockUniverse: Fetching complete stock list...")
        all_tickers = set()
        
        # Source 1: NASDAQ API (if available)
        try:
            # NYSE stocks
            url = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&exchange=nyse&limit=10000"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                rows = data.get('data', {}).get('table', {}).get('rows', [])
                for row in rows:
                    ticker = row.get('symbol', '').strip()
                    if ticker and self._is_valid_ticker(ticker):
                        all_tickers.add(ticker)
                        self.universe[ticker] = {
                            'name': row.get('name', ''),
                            'exchange': 'NYSE',
                            'market_cap': self._parse_cap(row.get('marketCap', '')),
                            'sector': row.get('sector', ''),
                            'industry': row.get('industry', ''),
                            'country': row.get('country', 'USA'),
                        }
                print(f"  NYSE: {len([t for t in self.universe if self.universe[t].get('exchange')=='NYSE'])} stocks")
        except Exception as e:
            print(f"  NYSE fetch error: {e}")
        
        try:
            # NASDAQ stocks
            url = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&exchange=nasdaq&limit=10000"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                rows = data.get('data', {}).get('table', {}).get('rows', [])
                for row in rows:
                    ticker = row.get('symbol', '').strip()
                    if ticker and self._is_valid_ticker(ticker):
                        all_tickers.add(ticker)
                        self.universe[ticker] = {
                            'name': row.get('name', ''),
                            'exchange': 'NASDAQ',
                            'market_cap': self._parse_cap(row.get('marketCap', '')),
                            'sector': row.get('sector', ''),
                            'industry': row.get('industry', ''),
                            'country': row.get('country', 'USA'),
                        }
                print(f"  NASDAQ: {len([t for t in self.universe if self.universe[t].get('exchange')=='NASDAQ'])} stocks")
        except Exception as e:
            print(f"  NASDAQ fetch error: {e}")
        
        # Source 2: Fallback hardcoded popular tickers if API fails
        if len(self.universe) < 100:
            print("  Using fallback stock list...")
            self._add_fallback_stocks()
        
        # Categorize all stocks
        self._categorize_stocks()
        
        # Save to cache
        self._save_universe()
        print(f"StockUniverse: Total {len(self.universe)} stocks loaded and categorized")
    
    def _is_valid_ticker(self, ticker):
        """Filter out warrants, units, and other non-common stocks"""
        if not ticker:
            return False
        # Skip warrants, units, preferred shares
        if any(x in ticker for x in ['.W', '.U', '-W', '-U', '/WS', '/UN']):
            return False
        # Skip if contains weird characters
        if any(c in ticker for c in ['$', '^', ' ']):
            return False
        # Skip if too long (usually not common stock)
        if len(ticker) > 5:
            return False
        return True
    
    def _parse_cap(self, cap_str):
        """Parse market cap string like '$1.5B' to number"""
        if not cap_str or cap_str == 'N/A':
            return 0
        try:
            cap_str = cap_str.replace('$', '').replace(',', '').strip()
            if 'T' in cap_str:
                return float(cap_str.replace('T', '')) * 1_000_000_000_000
            elif 'B' in cap_str:
                return float(cap_str.replace('B', '')) * 1_000_000_000
            elif 'M' in cap_str:
                return float(cap_str.replace('M', '')) * 1_000_000
            elif 'K' in cap_str:
                return float(cap_str.replace('K', '')) * 1_000
            return float(cap_str)
        except:
            return 0
    
    def _add_fallback_stocks(self):
        """Add known popular stocks as fallback"""
        # This is a backup if the API fails
        fallback = {
            # Mega cap tech
            'AAPL': {'sector': 'Technology', 'market_cap': 3000000000000},
            'MSFT': {'sector': 'Technology', 'market_cap': 2800000000000},
            'GOOGL': {'sector': 'Technology', 'market_cap': 1800000000000},
            'AMZN': {'sector': 'Consumer Cyclical', 'market_cap': 1500000000000},
            'NVDA': {'sector': 'Technology', 'market_cap': 1200000000000},
            'META': {'sector': 'Technology', 'market_cap': 900000000000},
            'TSLA': {'sector': 'Consumer Cyclical', 'market_cap': 800000000000},
            # ... would add thousands more in real implementation
        }
        for ticker, info in fallback.items():
            if ticker not in self.universe:
                self.universe[ticker] = info
    
    def _categorize_stocks(self):
        """Categorize all stocks into groups"""
        self.categories = {
            'mega_cap': [],      # > $200B
            'large_cap': [],     # $10B - $200B
            'mid_cap': [],       # $2B - $10B
            'small_cap': [],     # $300M - $2B
            'micro_cap': [],     # $50M - $300M
            'penny': [],         # < $50M or known penny
            'tech': [],
            'biotech': [],
            'finance': [],
            'healthcare': [],
            'energy': [],
            'consumer': [],
            'industrial': [],
            'meme': [],          # Known meme stocks
            'recent_ipo': [],    # Will be updated dynamically
            'high_volume': [],   # Popular trading stocks
        }
        
        # Known meme stocks (hardcoded, these don't change much)
        meme_tickers = {'GME', 'AMC', 'BB', 'NOK', 'BBBY', 'SPCE', 'CLOV', 'WISH', 
                       'WKHS', 'RIDE', 'SNDL', 'TLRY', 'SOFI', 'HOOD', 'PLTR'}
        
        # Known tech stocks (since API often doesn't have sector data)
        known_tech = {'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'META', 'AMZN', 'NVDA', 'AMD', 'INTC', 'CRM', 
                     'ORCL', 'ADBE', 'NOW', 'INTU', 'CSCO', 'IBM', 'QCOM', 'TXN', 'AVGO', 'MU',
                     'AMAT', 'LRCX', 'KLAC', 'SNPS', 'CDNS', 'MRVL', 'ADI', 'NXPI', 'MCHP', 'SWKS',
                     'PLTR', 'SNOW', 'DDOG', 'NET', 'CRWD', 'ZS', 'PANW', 'FTNT', 'OKTA', 'MDB',
                     'TEAM', 'DOCU', 'ZEN', 'TWLO', 'U', 'RBLX', 'COIN', 'HOOD', 'PATH', 'AI',
                     'SOFI', 'AFRM', 'UPST', 'SQ', 'PYPL', 'SHOP', 'SPOT', 'ROKU', 'TTD', 'PINS',
                     'SNAP', 'UBER', 'LYFT', 'DASH', 'ABNB', 'ZM', 'DKNG', 'OPEN', 'RIVN', 'LCID',
                     'TSLA', 'IONQ', 'RGTI', 'QUBT', 'SMCI', 'DELL', 'HPQ', 'HPE', 'NTAP', 'WDC'}
        
        # Known biotech/pharma
        known_biotech = {'MRNA', 'BNTX', 'NVAX', 'PFE', 'JNJ', 'MRK', 'ABBV', 'LLY', 'BMY', 'GILD',
                        'AMGN', 'BIIB', 'REGN', 'VRTX', 'ILMN', 'ISRG', 'DXCM', 'ALGN', 'IDXX', 'VEEV',
                        'ALNY', 'EXAS', 'BMRN', 'SRPT', 'NTLA', 'CRSP', 'EDIT', 'BEAM', 'BLUE', 'SGMO',
                        'SGEN', 'IONS', 'ACAD', 'NBIX', 'ARCT', 'NVAX', 'INO', 'OCGN', 'VXRT', 'ATRA',
                        'XBI', 'IBB', 'LABU', 'ACRS', 'AXSM', 'CORT', 'RARE', 'RCKT', 'FOLD', 'ARWR'}
        
        # Known finance
        known_finance = {'JPM', 'BAC', 'WFC', 'C', 'GS', 'MS', 'USB', 'PNC', 'TFC', 'SCHW',
                        'BK', 'STT', 'NTRS', 'AXP', 'V', 'MA', 'BLK', 'SPGI', 'CME', 'ICE',
                        'COF', 'DFS', 'SYF', 'ALLY', 'CFG', 'FITB', 'KEY', 'RF', 'HBAN', 'MTB',
                        'BRK-A', 'BRK-B', 'AIG', 'MET', 'PRU', 'AFL', 'ALL', 'TRV', 'CB', 'PGR'}
        
        # Known energy
        known_energy = {'XOM', 'CVX', 'COP', 'EOG', 'SLB', 'MPC', 'PSX', 'VLO', 'OXY', 'HAL',
                       'DVN', 'PXD', 'FANG', 'HES', 'APA', 'MRO', 'OVV', 'CTRA', 'MTDR', 'PR',
                       'NEE', 'DUK', 'SO', 'D', 'AEP', 'EXC', 'SRE', 'XEL', 'ED', 'PEG',
                       'ENPH', 'SEDG', 'FSLR', 'RUN', 'PLUG', 'BLDP', 'BE', 'CHPT', 'EVGO', 'QS'}
        
        for ticker, info in self.universe.items():
            cap = info.get('market_cap', 0)
            sector = info.get('sector', '').lower()
            industry = info.get('industry', '').lower()
            
            # Market cap categories
            if cap >= 200_000_000_000:
                self.categories['mega_cap'].append(ticker)
            elif cap >= 10_000_000_000:
                self.categories['large_cap'].append(ticker)
            elif cap >= 2_000_000_000:
                self.categories['mid_cap'].append(ticker)
            elif cap >= 300_000_000:
                self.categories['small_cap'].append(ticker)
            elif cap >= 50_000_000:
                self.categories['micro_cap'].append(ticker)
            else:
                self.categories['penny'].append(ticker)
            
            # Sector categories - use known lists + API data
            if ticker in known_tech or 'tech' in sector or 'software' in industry or 'semiconductor' in industry:
                self.categories['tech'].append(ticker)
            if ticker in known_biotech or 'biotech' in industry or 'pharma' in industry or 'health' in sector:
                if ticker in known_biotech or 'biotech' in industry or 'pharma' in industry:
                    self.categories['biotech'].append(ticker)
                else:
                    self.categories['healthcare'].append(ticker)
            if ticker in known_finance or 'financ' in sector or 'bank' in industry:
                self.categories['finance'].append(ticker)
            if ticker in known_energy or 'energy' in sector or 'oil' in industry:
                self.categories['energy'].append(ticker)
            if 'consumer' in sector or 'retail' in industry:
                self.categories['consumer'].append(ticker)
            if 'industrial' in sector:
                self.categories['industrial'].append(ticker)
            
            # Meme stocks
            if ticker in meme_tickers:
                self.categories['meme'].append(ticker)
        
        # Print category counts
        print("  Categories:")
        for cat, tickers in self.categories.items():
            if tickers:
                print(f"    {cat}: {len(tickers)} stocks")
    
    def _save_universe(self):
        """Save universe to cache file"""
        with open(self.universe_file, 'w') as f:
            json.dump({
                'stocks': self.universe,
                'categories': self.categories,
                'updated': datetime.now().isoformat()
            }, f)
    
    def mark_scanned(self, tickers):
        """Mark stocks as recently scanned"""
        conn = sqlite3.connect(self.scanned_db)
        c = conn.cursor()
        now = datetime.now().isoformat()
        for ticker in tickers:
            c.execute('''
                INSERT INTO scanned (ticker, last_scanned, scan_count)
                VALUES (?, ?, 1)
                ON CONFLICT(ticker) DO UPDATE SET
                    last_scanned = ?,
                    scan_count = scan_count + 1
            ''', (ticker, now, now))
        conn.commit()
        conn.close()
    
    def get_unscanned(self, category, count=20, days_fresh=3):
        """Get stocks from category that haven't been scanned in X days"""
        if category not in self.categories:
            return []
        
        all_in_category = set(self.categories[category])
        
        # Get recently scanned
        conn = sqlite3.connect(self.scanned_db)
        c = conn.cursor()
        cutoff = (datetime.now() - timedelta(days=days_fresh)).isoformat()
        c.execute('SELECT ticker FROM scanned WHERE last_scanned > ?', (cutoff,))
        recently_scanned = set(row[0] for row in c.fetchall())
        conn.close()
        
        # Get unscanned stocks
        unscanned = list(all_in_category - recently_scanned)
        
        # If not enough unscanned, allow recently scanned
        if len(unscanned) < count:
            unscanned = list(all_in_category)
        
        # Random selection
        random.shuffle(unscanned)
        return unscanned[:count]
    
    def get_random(self, category, count=20):
        """Get random stocks from category (ignores scan history)"""
        if category not in self.categories:
            return []
        
        tickers = self.categories[category].copy()
        random.shuffle(tickers)
        return tickers[:count]
    
    def get_mixed_batch(self, count=50):
        """Get a mixed batch across multiple categories"""
        batch = []
        categories_to_sample = ['small_cap', 'mid_cap', 'tech', 'biotech', 'meme']
        per_category = count // len(categories_to_sample)
        
        for cat in categories_to_sample:
            batch.extend(self.get_unscanned(cat, per_category))
        
        random.shuffle(batch)
        return batch[:count]
    
    def refresh_universe(self):
        """Force refresh of stock universe"""
        if self.universe_file.exists():
            self.universe_file.unlink()
        self.universe = {}
        self.categories = {}
        self._fetch_all_stocks()
    
    def get_stats(self):
        """Get statistics about the universe"""
        return {
            'total_stocks': len(self.universe),
            'categories': {cat: len(tickers) for cat, tickers in self.categories.items()},
            'last_updated': datetime.fromtimestamp(
                self.universe_file.stat().st_mtime
            ).isoformat() if self.universe_file.exists() else None
        }


# Quick test
if __name__ == "__main__":
    universe = StockUniverse()
    print("\n=== Stock Universe Stats ===")
    stats = universe.get_stats()
    print(f"Total stocks: {stats['total_stocks']}")
    print(f"Last updated: {stats['last_updated']}")
    print("\nCategories:")
    for cat, count in stats['categories'].items():
        print(f"  {cat}: {count}")
    
    print("\n=== Sample Stocks ===")
    print("Small caps:", universe.get_random('small_cap', 10))
    print("Biotech:", universe.get_random('biotech', 10))
    print("Meme:", universe.get_random('meme', 10))
