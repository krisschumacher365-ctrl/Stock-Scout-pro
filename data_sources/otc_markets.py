"""
OTC Markets Fetcher
Fetches OTC (Over-The-Counter) stocks from OTC Markets API
FREE - No API key required
Targets: OTCQX (premium), OTCQB (venture), Pink Sheets (speculative)
"""

import requests
import time


class OTCMarketsFetcher:
    """Fetches OTC stock tickers from OTC Markets API"""
    
    def __init__(self):
        self.api_base = "https://backend.otcmarkets.com/otcapi"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json'
        }
    
    def get_otcqx_stocks(self, max_stocks=500):
        """
        Get OTCQX stocks (highest tier OTC - quality companies)
        Criteria: Price > $0.10, Volume > 5k
        """
        print("  📊 Fetching OTCQX stocks (premium tier)...")
        
        return self._fetch_otc_tier('OTCQX', max_stocks=max_stocks)
    
    def get_otcqb_stocks(self, max_stocks=500):
        """
        Get OTCQB stocks (venture market - early stage)
        Criteria: Price > $0.10, Volume > 5k
        """
        print("  📊 Fetching OTCQB stocks (venture market)...")
        
        return self._fetch_otc_tier('OTCQB', max_stocks=max_stocks)
    
    def get_pink_sheets(self, max_stocks=300):
        """
        Get Pink Sheet stocks (highest risk - speculative)
        Criteria: Price > $0.10, Volume > 10k (higher volume for pink)
        """
        print("  📊 Fetching Pink Sheet stocks (speculative)...")
        
        # Pink sheets are riskier, use higher volume filter
        return self._fetch_otc_tier('Pink', max_stocks=max_stocks, min_volume=10000)
    
    def _fetch_otc_tier(self, tier, max_stocks=500, min_volume=5000):
        """
        Fetch stocks from a specific OTC tier
        
        Args:
            tier: 'OTCQX', 'OTCQB', or 'Pink'
            max_stocks: Maximum number of stocks to return
            min_volume: Minimum average volume filter
        """
        try:
            # OTC Markets screener API endpoint
            url = f"{self.api_base}/stock/screener"
            
            params = {
                'pageSize': min(max_stocks, 1000),  # API limit is usually 1000
                'page': 1,
                'tier': tier,
                'minPrice': 0.10,  # Minimum $0.10
                'minVolume': min_volume,  # Minimum volume
                'sortField': 'volume',  # Sort by volume (most liquid first)
                'sortDir': 'desc'
            }
            
            response = requests.get(url, headers=self.headers, params=params, timeout=15)
            
            # OTC API might return 403 or require different approach
            if response.status_code == 403:
                print(f"    ⚠ OTC API access restricted for {tier}, using fallback...")
                return self._get_fallback_otc_tickers(tier)
            
            response.raise_for_status()
            data = response.json()
            
            # Extract tickers from response
            tickers = []
            if 'stocks' in data:
                for stock in data['stocks']:
                    ticker = stock.get('symbol') or stock.get('ticker')
                    if ticker:
                        tickers.append(ticker.strip())
            elif 'records' in data:
                for record in data['records']:
                    ticker = record.get('symbol') or record.get('ticker')
                    if ticker:
                        tickers.append(ticker.strip())
            
            if tickers:
                print(f"    ✓ Found {len(tickers)} {tier} stocks")
                return tickers[:max_stocks]
            else:
                print(f"    ⚠ No tickers found in {tier} response, using fallback...")
                return self._get_fallback_otc_tickers(tier)
                
        except Exception as e:
            print(f"    ⚠ {tier} fetch error: {e}")
            return self._get_fallback_otc_tickers(tier)
    
    def _get_fallback_otc_tickers(self, tier):
        """
        Fallback: Sample of known OTC stocks by tier
        Used when API is unavailable
        """
        fallback_otc = {
            'OTCQX': [
                # Premium OTC stocks (higher quality)
                'RHHBY', 'NSRGY', 'TCEHY', 'ADDYY', 'NTDOY', 'FUJHY', 'TOYOF',
                'HNHPF', 'BYDDY', 'HYMTF', 'VLKAF', 'AUDVF', 'PCRFY', 'BAMXF',
                'LRLCF', 'HENOY', 'SMFG', 'MBFJF', 'KNBWY', 'LUKOY', 'HESAF',
                'DANOY', 'HTHIY', 'ALIZY', 'NGLOY', 'PHPPY', 'SBGSY', 'UNLVF',
                'CMXHF', 'CRHCY'
            ],
            'OTCQB': [
                # Venture market stocks (early stage, some penny stocks)
                'CBDL', 'HEMP', 'TLSS', 'OZSC', 'HPIL', 'USMJ', 'NHMD', 'SING',
                'MCOA', 'TSNP', 'AITX', 'ABML', 'MINE', 'PVDG', 'CCTL', 'PHIL',
                'PASO', 'QBAN', 'RTON', 'RLTR', 'ALPP', 'GTXO', 'PULM', 'ENZC',
                'INKW', 'FERN', 'RXMD', 'TTCM', 'SNPW', 'COUV'
            ],
            'Pink': [
                # Pink sheets (highest risk, often penny stocks)
                'GRSO', 'SANP', 'HIPH', 'DEWM', 'GRNF', 'PRPM', 'CELZ', 'GVSI',
                'INKW', 'EEGI', 'VDRM', 'MNGG', 'GDSI', 'SUTI', 'KGET', 'ACGX',
                'WOGI', 'MJTK', 'DSCR', 'GTII', 'DOLV', 'RETC', 'PVSP', 'BOTY',
                'SRGE', 'TGGI', 'FDBL', 'GNCP', 'HMNU', 'BDGR'
            ]
        }
        
        tickers = fallback_otc.get(tier, [])
        print(f"    Using {len(tickers)} fallback {tier} tickers")
        return tickers
    
    def get_all_otc_stocks(self, include_pink=False):
        """
        Get all OTC stocks across tiers
        
        Args:
            include_pink: Include Pink Sheets (higher risk)
        """
        print("🔍 Fetching OTC stocks...")
        
        all_tickers = set()
        
        # Get premium tier
        otcqx = self.get_otcqx_stocks(max_stocks=500)
        all_tickers.update(otcqx)
        
        time.sleep(1)  # Rate limiting
        
        # Get venture tier
        otcqb = self.get_otcqb_stocks(max_stocks=500)
        all_tickers.update(otcqb)
        
        # Optionally include pink sheets
        if include_pink:
            time.sleep(1)
            pink = self.get_pink_sheets(max_stocks=300)
            all_tickers.update(pink)
        
        print(f"✓ OTC Markets total: {len(all_tickers)} unique OTC stocks")
        return list(all_tickers)


# Test function
if __name__ == "__main__":
    print("Testing OTC Markets Fetcher...")
    print()
    
    fetcher = OTCMarketsFetcher()
    
    # Test OTCQX
    otcqx = fetcher.get_otcqx_stocks(max_stocks=50)
    print(f"\nSample OTCQX: {otcqx[:10]}")
    
    # Test OTCQB
    otcqb = fetcher.get_otcqb_stocks(max_stocks=50)
    print(f"\nSample OTCQB: {otcqb[:10]}")
    
    # Test all
    all_otc = fetcher.get_all_otc_stocks(include_pink=True)
    print(f"\nTotal unique OTC stocks: {len(all_otc)}")
