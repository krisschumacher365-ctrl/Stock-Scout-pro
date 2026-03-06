"""
Russell 2000 Stock Fetcher
Downloads Russell 2000 holdings from iShares Russell 2000 ETF (IWM)
FREE - No API key required
Target: 2,000 small-cap US stocks
"""

import requests
import pandas as pd
from io import StringIO


class Russell2000Fetcher:
    """Fetches Russell 2000 stock list from iShares ETF holdings"""
    
    def __init__(self):
        # iShares Russell 2000 ETF (IWM) holdings CSV
        self.holdings_url = "https://www.ishares.com/us/products/239710/ishares-russell-2000-etf/1467271812596.ajax?fileType=csv&fileName=IWM_holdings&dataType=fund"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_russell_2000_tickers(self):
        """
        Download and parse Russell 2000 holdings
        Returns list of ticker symbols
        """
        print("  📊 Fetching Russell 2000 stocks from iShares...")
        
        try:
            # Download CSV file
            response = requests.get(self.holdings_url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            # Parse CSV - skip header rows (iShares has metadata at top)
            csv_text = response.text
            
            # Find where the actual data starts (look for "Ticker" header)
            lines = csv_text.split('\n')
            data_start = 0
            for i, line in enumerate(lines):
                if 'Ticker' in line or 'Symbol' in line:
                    data_start = i
                    break
            
            # Parse from data start
            df = pd.read_csv(StringIO('\n'.join(lines[data_start:])))
            
            # Get ticker column (might be named 'Ticker', 'Symbol', or similar)
            ticker_col = None
            for col in df.columns:
                if 'ticker' in col.lower() or 'symbol' in col.lower():
                    ticker_col = col
                    break
            
            if ticker_col is None:
                print("    ⚠ Could not find ticker column in Russell 2000 data")
                return []
            
            # Extract tickers and clean
            tickers = df[ticker_col].dropna().astype(str).str.strip().tolist()
            
            # Filter out non-tickers (sometimes has '-' or empty values)
            tickers = [t for t in tickers if t and t != '-' and len(t) <= 5 and t.isalpha()]
            
            print(f"    ✓ Found {len(tickers)} Russell 2000 stocks")
            return tickers
            
        except requests.exceptions.RequestException as e:
            print(f"    ⚠ Russell 2000 download error: {e}")
            return self._get_fallback_russell_tickers()
        except Exception as e:
            print(f"    ⚠ Russell 2000 parse error: {e}")
            return self._get_fallback_russell_tickers()
    
    def _get_fallback_russell_tickers(self):
        """
        Fallback: Return sample of known Russell 2000 stocks
        In case the iShares download fails
        """
        print("    ⚠ Using fallback Russell 2000 sample (100 stocks)")
        
        # Sample of known Russell 2000 component stocks
        fallback = [
            # Small-cap technology
            'ROKU', 'SHOP', 'PINS', 'SNAP', 'TWLO', 'ZM', 'DOCU', 'OKTA', 'CRWD', 'ZS',
            
            # Small-cap healthcare/biotech
            'SRPT', 'VTRS', 'JAZZ', 'EXAS', 'TECH', 'IONS', 'NBIX', 'ALNY', 'INCY', 'BGNE',
            
            # Small-cap industrials
            'JBHT', 'CHRW', 'ODFL', 'EXPD', 'XPO', 'MATX', 'SAIA', 'ARCB', 'WERN', 'CVLG',
            
            # Small-cap energy
            'CTRA', 'DVN', 'FANG', 'MRO', 'APA', 'HES', 'OVV', 'EQT', 'AR', 'SM',
            
            # Small-cap financials
            'EWBC', 'SBNY', 'SIVB', 'PACW', 'WAL', 'FHN', 'ZION', 'HBAN', 'CFR', 'CMA',
            
            # Small-cap consumer
            'TXRH', 'WING', 'CAKE', 'BLMN', 'DRI', 'EAT', 'RUTH', 'BJRI', 'PLAY', 'CBRL',
            
            # Small-cap REITs
            'IRM', 'CUBE', 'LSI', 'EXR', 'PSA', 'COLD', 'REXR', 'NSA', 'TRNO', 'EGP',
            
            # Small-cap materials
            'MP', 'ALB', 'SQM', 'LAC', 'LTHM', 'SXC', 'WPM', 'FNV', 'AEM', 'NEM',
            
            # Small-cap utilities
            'NEE', 'DUK', 'SO', 'D', 'AEP', 'EXC', 'SRE', 'PEG', 'ED', 'XEL',
            
            # Additional small-caps
            'LCID', 'RIVN', 'OPEN', 'HOOD', 'COIN', 'PLTR', 'SNOW', 'U', 'DKNG', 'PENN'
        ]
        
        return fallback


# Test function
if __name__ == "__main__":
    print("Testing Russell 2000 Fetcher...")
    print()
    
    fetcher = Russell2000Fetcher()
    tickers = fetcher.get_russell_2000_tickers()
    
    print(f"\nTotal tickers: {len(tickers)}")
    print(f"Sample tickers: {tickers[:20]}")
