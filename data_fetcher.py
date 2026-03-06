"""
Data Fetcher Module
Orchestrates multiple data sources and cross-validates stock data
Now supports 7+ data sources with validation
"""

import yfinance as yf
import pandas as pd
import time
from datetime import datetime, timedelta
import os
import json
from pathlib import Path
import config

# Import new data sources
from data_sources import (
    FinvizScraper,
    Russell2000Fetcher,
    OTCMarketsFetcher,
    AlphaVantageAPI,
    IEXCloudAPI,
    FinancialModelingPrepAPI,
    InsiderTradingFetcher,
    ShortInterestFetcher
)

# Import validators
from validators import (
    PriceValidator,
    FundamentalValidator,
    ConfidenceScorer
)


class DataFetcher:
    """Fetches and validates stock data from multiple sources"""
    
    def __init__(self):
        self.cache_dir = Path("cache")
        self.cache_dir.mkdir(exist_ok=True)
        
        # Initialize all data sources based on config
        self._init_data_sources()
        
        # Initialize validators
        self._init_validators()
    
    def _init_data_sources(self):
        """Initialize all enabled data sources"""
        # Primary source (always enabled)
        self.yahoo = None  # Will use yfinance directly
        
        # Additional ticker sources
        self.finviz = FinvizScraper() if config.ENABLE_FINVIZ else None
        self.russell2000 = Russell2000Fetcher() if config.ENABLE_RUSSELL2000 else None
        self.otc_markets = OTCMarketsFetcher() if config.ENABLE_OTC_MARKETS else None
        
        # Cross-validation sources (require API keys)
        self.alpha_vantage = AlphaVantageAPI(config.ALPHA_VANTAGE_API_KEY) if config.ENABLE_ALPHA_VANTAGE and config.ALPHA_VANTAGE_API_KEY else None
        self.iex = IEXCloudAPI() if config.ENABLE_IEX_CLOUD and config.IEX_API_KEY else None
        self.fmp = FinancialModelingPrepAPI() if config.ENABLE_FMP_API and config.FMP_API_KEY else None
        
        # Supplemental data sources
        self.insider = InsiderTradingFetcher() if config.ENABLE_INSIDER_TRADING else None
        self.short_interest = ShortInterestFetcher() if config.ENABLE_SHORT_INTEREST else None
        
        # Report which sources are active
        active_sources = []
        if config.ENABLE_YAHOO_FINANCE:
            active_sources.append('Yahoo Finance')
        if self.finviz:
            active_sources.append('Finviz')
        if self.russell2000:
            active_sources.append('Russell 2000')
        if self.otc_markets:
            active_sources.append('OTC Markets')
        if self.alpha_vantage:
            active_sources.append('Alpha Vantage ⭐')
        if self.iex:
            active_sources.append('IEX Cloud')
        if self.fmp:
            active_sources.append('FMP API')
        if self.insider:
            active_sources.append('Insider Trading')
        if self.short_interest:
            active_sources.append('Short Interest')
        
        print(f"Active data sources: {', '.join(active_sources)}")
    
    def _init_validators(self):
        """Initialize validation modules"""
        # Create a simple Yahoo fetcher wrapper for validators
        class YahooFetcher:
            def get_stock_data(self, ticker):
                try:
                    stock = yf.Ticker(ticker)
                    return stock.info
                except:
                    return {}
        
        yahoo_fetcher = YahooFetcher()
        
        # Initialize validators with Alpha Vantage support
        self.price_validator = PriceValidator(yahoo_fetcher, self.alpha_vantage, self.iex, self.fmp)
        self.fundamental_validator = FundamentalValidator(yahoo_fetcher, self.alpha_vantage, self.fmp)
        self.confidence_scorer = ConfidenceScorer(self.price_validator, self.fundamental_validator)
        
    def get_stock_universe(self):
        """
        Get list of stocks to scan from ALL enabled sources
        Returns list of ticker symbols (expanded universe)
        """
        tickers = set()
        
        # Traditional indices (Wikipedia sources)
        if config.STOCK_LISTS.get('sp500', False):
            tickers.update(self._get_sp500_tickers())
        
        if config.STOCK_LISTS.get('nasdaq100', False):
            tickers.update(self._get_nasdaq100_tickers())
        
        if config.STOCK_LISTS.get('tsx_composite', False):
            tickers.update(self._get_tsx_tickers())
        
        # NEW: Russell 2000 from iShares ETF
        if config.STOCK_LISTS.get('russell2000', False) and self.russell2000:
            russell_tickers = self.russell2000.get_russell_2000_tickers()
            tickers.update(russell_tickers)
            print(f"  ✓ Russell 2000: {len(russell_tickers)} small-caps")
        
        # NEW: Finviz penny stocks and small-caps
        if self.finviz:
            finviz_tickers = self.finviz.get_all_low_price_stocks()
            tickers.update(finviz_tickers)
            print(f"  ✓ Finviz: {len(finviz_tickers)} low-price stocks")
        
        # NEW: OTC Markets penny stocks
        if self.otc_markets:
            otc_tickers = self.otc_markets.get_all_otc_stocks()
            tickers.update(otc_tickers)
            print(f"  ✓ OTC Markets: {len(otc_tickers)} OTC stocks")
        
        # Convert to sorted list
        ticker_list = sorted(list(tickers))
        
        # Apply test mode if enabled
        if config.TEST_MODE:
            ticker_list = ticker_list[:config.TEST_STOCK_COUNT]
            print(f"  ℹ TEST MODE: Limited to {config.TEST_STOCK_COUNT} stocks")
            
        print(f"📊 Total stock universe: {len(ticker_list)} tickers (from {self._count_active_sources()} sources)")
        return ticker_list
    
    def _count_active_sources(self):
        """Count number of active data sources"""
        count = 0
        if config.ENABLE_YAHOO_FINANCE:
            count += 1
        if self.finviz:
            count += 1
        if self.russell2000:
            count += 1
        if self.otc_markets:
            count += 1
        return count
    
    def _get_sp500_tickers(self):
        """Get S&P 500 ticker symbols"""
        try:
            # Read from Wikipedia with proper headers to avoid 403
            url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
            
            # Add headers to mimic a browser request
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            tables = pd.read_html(url, storage_options=headers)
            df = tables[0]
            tickers = df['Symbol'].tolist()
            
            # Clean up tickers (remove dots, etc.)
            tickers = [t.replace('.', '-') for t in tickers]
            print(f"  ✓ S&P 500: {len(tickers)} stocks")
            return tickers
        except Exception as e:
            print(f"  ⚠ Warning: Could not fetch S&P 500 list: {e}")
            # Fallback: Return some major tickers
            return self._get_fallback_tickers()
    
    def _get_nasdaq100_tickers(self):
        """Get NASDAQ 100 ticker symbols"""
        try:
            # Read from Wikipedia with proper headers
            url = 'https://en.wikipedia.org/wiki/Nasdaq-100'
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            tables = pd.read_html(url, storage_options=headers)
            df = tables[4]  # The ticker table
            tickers = df['Ticker'].tolist()
            print(f"  ✓ NASDAQ 100: {len(tickers)} stocks")
            return tickers
        except Exception as e:
            print(f"  ⚠ Warning: Could not fetch NASDAQ 100 list: {e}")
            return []
    
    def _get_tsx_tickers(self):
        """Get TSX Composite ticker symbols (Canadian)"""
        try:
            # Read from Wikipedia with headers
            url = 'https://en.wikipedia.org/wiki/S%26P/TSX_Composite_Index'
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            # For now, use major TSX stocks (Wikipedia table structure varies)
            major_tsx = [
                'RY.TO', 'TD.TO', 'BNS.TO', 'BMO.TO', 'CM.TO',  # Banks
                'ENB.TO', 'TRP.TO', 'SU.TO', 'CNQ.TO',           # Energy
                'SHOP.TO', 'T.TO', 'BCE.TO',                     # Tech/Telecom
                'CNR.TO', 'CP.TO',                               # Railroads
                'BAM.TO', 'MFC.TO', 'SLF.TO',                   # Financials
                'ABX.TO', 'WCN.TO', 'ATD.TO',                   # Others
            ]
            print(f"  ✓ TSX: {len(major_tsx)} major stocks")
            return major_tsx
        except Exception as e:
            print(f"  ⚠ Warning: Could not fetch TSX list: {e}")
            # Return major TSX stocks anyway
            return ['RY.TO', 'TD.TO', 'SHOP.TO', 'ENB.TO', 'CNR.TO']
    
    def _get_fallback_tickers(self):
        """
        Fallback list of major tickers if Wikipedia fails
        Returns a curated list of liquid, well-known stocks
        """
        print(f"  ℹ Using fallback ticker list (Wikipedia blocked)")
        
        fallback = [
            # Mega-cap tech
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD', 'INTC',
            # Other mega-caps
            'BRK-B', 'JPM', 'V', 'JNJ', 'WMT', 'PG', 'MA', 'UNH', 'HD', 'DIS',
            # Popular growth
            'NFLX', 'CRM', 'ADBE', 'PYPL', 'SQ', 'SHOP', 'ROKU', 'COIN', 'PLTR',
            # Finance
            'BAC', 'C', 'GS', 'MS', 'WFC', 'AXP',
            # Healthcare
            'PFE', 'ABBV', 'TMO', 'ABT', 'MRK', 'LLY',
            # Energy
            'XOM', 'CVX', 'COP', 'SLB', 'EOG',
            # Consumer
            'KO', 'PEP', 'NKE', 'MCD', 'SBUX', 'TGT',
            # Industrial
            'BA', 'CAT', 'GE', 'HON', 'UPS', 'LMT',
            # Automotive/EV
            'F', 'GM', 'RIVN', 'LCID', 'NIO',
            # Semiconductors
            'AVGO', 'QCOM', 'TXN', 'AMAT', 'MU',
            # Biotech
            'GILD', 'AMGN', 'BIIB', 'VRTX', 'REGN',
            # Popular small/mid caps
            'SOFI', 'HOOD', 'AFRM', 'PATH', 'DKNG', 'RBLX', 'U', 'SNOW',
        ]
        
        return fallback
    
    # ============================================================
    # MULTI-SOURCE DATA FETCHING METHODS
    # ============================================================
    
    def _try_yahoo(self, ticker):
        """
        Try to fetch data from Yahoo Finance
        Returns dict with available data or None
        """
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            # Get historical data - request 90 calendar days to ensure ~60 trading days
            # (accounting for weekends and holidays)
            end_date = datetime.now()
            min_days = config.MIN_PRICE_HISTORY_DAYS if hasattr(config, 'MIN_PRICE_HISTORY_DAYS') else 180
            # Request 3x calendar days to ensure we get enough trading days
            start_date = end_date - timedelta(days=min_days * 3)
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                return None
            
            return {
                'source': 'yahoo',
                'ticker': ticker,
                'name': info.get('longName', ticker),
                'exchange': info.get('exchange', 'Unknown'),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'current_price': info.get('currentPrice', hist['Close'].iloc[-1] if not hist.empty else None),
                'previous_close': info.get('previousClose', hist['Close'].iloc[-2] if len(hist) > 1 else None),
                'market_cap': info.get('marketCap', None),
                'volume': info.get('volume', hist['Volume'].iloc[-1] if not hist.empty else None),
                'avg_volume': info.get('averageVolume', hist['Volume'].mean() if not hist.empty else None),
                'pe_ratio': info.get('trailingPE', None),
                'forward_pe': info.get('forwardPE', None),
                'peg_ratio': info.get('pegRatio', None),
                'price_to_book': info.get('priceToBook', None),
                'debt_to_equity': info.get('debtToEquity', None),
                'current_ratio': info.get('currentRatio', None),
                'roe': info.get('returnOnEquity', None),
                'profit_margin': info.get('profitMargins', None),
                'revenue_growth': info.get('revenueGrowth', None),
                'earnings_growth': info.get('earningsGrowth', None),
                'dividend_yield': info.get('dividendYield', 0),
                'history': hist,
            }
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    Yahoo fetch failed for {ticker}: {e}")
            return None
    
    def _try_finviz(self, ticker):
        """
        Try to fetch basic data from Finviz (fallback source)
        Returns dict with available data or None
        """
        try:
            import requests
            from bs4 import BeautifulSoup
            
            url = f"https://finviz.com/quote.ashx?t={ticker}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code != 200:
                return None
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract data from Finviz table
            data = {'source': 'finviz', 'ticker': ticker}
            
            table = soup.find('table', class_='snapshot-table2')
            if table:
                for row in table.find_all('tr'):
                    cells = row.find_all('td')
                    for i in range(0, len(cells), 2):
                        if i + 1 < len(cells):
                            label = cells[i].text.strip()
                            value = cells[i + 1].text.strip()
                            
                            # Map Finviz labels to our format
                            if label == 'Price':
                                data['current_price'] = float(value)
                            elif label == 'Market Cap':
                                data['market_cap'] = self._parse_market_cap(value)
                            elif label == 'Volume':
                                data['volume'] = self._parse_volume(value)
                            elif label == 'Avg Volume':
                                data['avg_volume'] = self._parse_volume(value)
                            elif label == 'P/E':
                                try:
                                    data['pe_ratio'] = float(value) if value != '-' else None
                                except:
                                    pass
                            elif label == 'Sector':
                                data['sector'] = value
                            elif label == 'Industry':
                                data['industry'] = value
            
            return data if data.get('current_price') else None
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"    Finviz fetch failed for {ticker}: {e}")
            return None
    
    def _parse_market_cap(self, value):
        """Convert Finviz market cap string to number (e.g. '1.5B' -> 1500000000)"""
        if not value or value == '-':
            return None
        try:
            value = value.upper().replace('$', '').strip()
            if 'T' in value:
                return float(value.replace('T', '')) * 1_000_000_000_000
            elif 'B' in value:
                return float(value.replace('B', '')) * 1_000_000_000
            elif 'M' in value:
                return float(value.replace('M', '')) * 1_000_000
            return float(value)
        except:
            return None
    
    def _parse_volume(self, value):
        """Convert Finviz volume string to number (e.g. '1.5M' -> 1500000)"""
        if not value or value == '-':
            return None
        try:
            value = value.upper().replace(',', '').strip()
            if 'M' in value:
                return int(float(value.replace('M', '')) * 1_000_000)
            elif 'K' in value:
                return int(float(value.replace('K', '')) * 1_000)
            return int(value)
        except:
            return None
    
    def _try_api_sources(self, ticker):
        """
        Try to fetch data from API sources (Alpha Vantage, IEX, FMP)
        Returns dict with available data or None
        """
        data = {'source': 'api', 'ticker': ticker}
        
        # Try Alpha Vantage
        if self.alpha_vantage:
            try:
                av_quote = self.alpha_vantage.get_quote(ticker)
                if av_quote:
                    data['current_price'] = av_quote.get('price')
                    data['volume'] = av_quote.get('volume')
                
                av_overview = self.alpha_vantage.get_company_overview(ticker)
                if av_overview:
                    data.update({
                        'name': av_overview.get('name'),
                        'sector': av_overview.get('sector'),
                        'industry': av_overview.get('industry'),
                        'market_cap': av_overview.get('market_cap'),
                        'pe_ratio': av_overview.get('pe_ratio'),
                        'price_to_book': av_overview.get('price_to_book'),
                        'profit_margin': av_overview.get('profit_margin'),
                        'roe': av_overview.get('roe'),
                    })
            except Exception as e:
                if config.DEBUG_MODE:
                    print(f"    Alpha Vantage fetch failed for {ticker}: {e}")
        
        # Try IEX Cloud
        if self.iex and not data.get('current_price'):
            try:
                iex_price = self.iex.get_price(ticker)
                if iex_price:
                    data['current_price'] = iex_price
            except:
                pass
        
        # Try FMP
        if self.fmp and not data.get('current_price'):
            try:
                fmp_quote = self.fmp.get_quote(ticker)
                if fmp_quote:
                    data['current_price'] = fmp_quote.get('price')
                    data['market_cap'] = fmp_quote.get('marketCap')
                    data['volume'] = fmp_quote.get('volume')
                    data['pe_ratio'] = fmp_quote.get('pe')
            except:
                pass
        
        return data if data.get('current_price') else None
    
    def _merge_data(self, *data_sources):
        """
        Merge data from multiple sources, preferring more complete/recent data
        
        Priority:
        1. Use Yahoo Finance for fundamentals (most complete)
        2. Use API sources for cross-validation
        3. Use Finviz as fallback for missing data
        
        Args:
            *data_sources: Variable number of data dicts from different sources
        
        Returns:
            Merged dict with best available data from all sources
        """
        merged = {}
        sources_used = []
        
        for data in data_sources:
            if not data:
                continue
            
            source = data.get('source', 'unknown')
            sources_used.append(source)
            
            # Merge each field, preferring non-None values
            for key, value in data.items():
                if key == 'source':
                    continue
                
                # If we don't have this field yet, use it
                if key not in merged or merged[key] is None:
                    merged[key] = value
                # If we have it, but current value is better, use current
                elif value is not None:
                    # Prefer Yahoo for fundamentals
                    if source == 'yahoo' and key in ['pe_ratio', 'roe', 'profit_margin', 'debt_to_equity']:
                        merged[key] = value
                    # Prefer API sources for price validation
                    elif source == 'api' and key in ['current_price', 'market_cap']:
                        # Average if both exist (cross-validation)
                        if isinstance(merged[key], (int, float)) and isinstance(value, (int, float)):
                            merged[key] = (merged[key] + value) / 2
                        else:
                            merged[key] = value
                    # Prefer Finviz for basic data if nothing else
                    elif source == 'finviz' and merged[key] is None:
                        merged[key] = value
        
        # Add metadata about sources used
        merged['data_sources'] = sources_used
        merged['data_quality'] = len(sources_used) / 3.0 * 100  # Up to 3 sources = 100%
        
        return merged
    
    def fetch_stock_data(self, ticker):
        """
        Fetch comprehensive data for a single stock using MULTIPLE SOURCES
        
        NEW: Tries Yahoo -> Finviz -> API sources and merges results
        Accepts partial data - only rejects if NO sources have data
        
        Returns dict with all necessary data or None if failed
        """
        try:
            # Check cache first
            cached_data = self._get_cached_data(ticker)
            if cached_data:
                return cached_data
            
            # TRY MULTIPLE SOURCES
            yahoo_data = self._try_yahoo(ticker)
            finviz_data = None
            api_data = None
            
            # If Yahoo failed or incomplete, try Finviz
            if not yahoo_data or not yahoo_data.get('current_price'):
                finviz_data = self._try_finviz(ticker)
            
            # Try API sources for cross-validation (if available)
            if config.ENABLE_ALPHA_VANTAGE or config.ENABLE_IEX_CLOUD or config.ENABLE_FMP_API:
                api_data = self._try_api_sources(ticker)
            
            # MERGE DATA from all available sources
            data = self._merge_data(yahoo_data, finviz_data, api_data)
            
            # Reject only if NO sources provided ANY data
            if not data or not data.get('current_price'):
                return None
            
            # For stocks with price but no history, create minimal history
            if 'history' not in data or data['history'] is None or data['history'].empty:
                # Create a minimal single-row history DataFrame
                import pandas as pd
                data['history'] = pd.DataFrame({
                    'Close': [data['current_price']],
                    'Volume': [data.get('volume', 0)],
                    'Open': [data['current_price']],
                    'High': [data['current_price']],
                    'Low': [data['current_price']]
                })
            
            # Add metadata
            data['fetch_time'] = datetime.now().isoformat()
            data['ticker'] = ticker
            
            # Enhance with validation if we have enough data
            if yahoo_data:  # Only enhance if we have Yahoo data (most complete)
                data = self._enhance_with_validation(ticker, data)
            
            # Cache the data
            self._cache_data(ticker, data)
            
            # Respect API rate limits
            time.sleep(config.API_DELAY)
            
            return data
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"  ⚠ Error fetching {ticker}: {e}")
            return None
    
    def _enhance_with_validation(self, ticker, data):
        """
        Enhance stock data with cross-validation and supplemental signals
        
        Args:
            ticker: Stock ticker
            data: Base stock data from Yahoo
        
        Returns:
            Enhanced data with validation and supplemental fields
        """
        # Calculate confidence score using validators
        try:
            confidence_data = self.confidence_scorer.calculate_confidence_score(ticker, data)
            data['confidence'] = confidence_data
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"  ⚠ Confidence scoring failed for {ticker}: {e}")
            data['confidence'] = {
                'overall_confidence': 60,  # Default moderate confidence
                'is_reliable': True
            }
        
        # Get insider trading data
        if self.insider:
            try:
                insider_score, insider_signal = self.insider.get_insider_score(ticker, days=30)
                data['insider_activity'] = {
                    'score': insider_score,
                    'signal': insider_signal
                }
            except Exception as e:
                if config.DEBUG_MODE:
                    print(f"  ⚠ Insider data failed for {ticker}: {e}")
                data['insider_activity'] = {'score': 50, 'signal': 'NEUTRAL'}
        else:
            data['insider_activity'] = {'score': 50, 'signal': 'NEUTRAL'}
        
        # Get short interest data
        if self.short_interest:
            try:
                # Use fundamental score if available for squeeze potential
                fundamental_strength = data.get('fundamental_score', 50)
                squeeze_score, squeeze_signal = self.short_interest.get_short_squeeze_score(
                    ticker, 
                    fundamental_strength
                )
                short_data = self.short_interest.get_short_interest(ticker)
                data['short_interest'] = {
                    'short_percent': short_data['short_percent'],
                    'squeeze_score': squeeze_score,
                    'squeeze_signal': squeeze_signal
                }
            except Exception as e:
                if config.DEBUG_MODE:
                    print(f"  ⚠ Short interest data failed for {ticker}: {e}")
                data['short_interest'] = {'short_percent': 0, 'squeeze_score': 0, 'squeeze_signal': 'UNKNOWN'}
        else:
            data['short_interest'] = {'short_percent': 0, 'squeeze_score': 0, 'squeeze_signal': 'UNKNOWN'}
        
        return data
    
    def _get_cached_data(self, ticker):
        """Check if we have recent cached data"""
        cache_file = self.cache_dir / f"{ticker}.json"
        
        if not cache_file.exists():
            return None
        
        try:
            with open(cache_file, 'r') as f:
                data = json.load(f)
            
            # Check if cache is still valid
            fetch_time = datetime.fromisoformat(data['fetch_time'])
            cache_age = datetime.now() - fetch_time
            
            if cache_age < timedelta(hours=config.CACHE_HOURS):
                # Convert history back to DataFrame
                if 'history' in data and data['history']:
                    # Handle the new 'index' format (dict of dicts with string dates as keys)
                    df = pd.DataFrame.from_dict(data['history'], orient='index')
                    # Convert the string index back to DatetimeIndex
                    df.index = pd.to_datetime(df.index)
                    df.index.name = 'Date'
                    data['history'] = df
                return data
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"  ⚠ Cache read error for {ticker}: {e}")
        
        return None
    def _cache_data(self, ticker, data):
        """Cache stock data to disk"""
        try:
            cache_file = self.cache_dir / f"{ticker}.json"
            
            # Convert DataFrame to dict for JSON serialization
            cache_data = data.copy()
            if 'history' in cache_data and isinstance(cache_data['history'], pd.DataFrame):
                # Convert DataFrame to records format with string dates
                hist_df = cache_data['history']
                hist_df.index = hist_df.index.astype(str)  # Convert Timestamp index to string
                cache_data['history'] = hist_df.to_dict('index')
            
            # Convert any remaining datetime objects to strings
            for key, value in cache_data.items():
                if isinstance(value, (pd.Timestamp, datetime)):
                    cache_data[key] = str(value)
            
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f, default=str)  # Use default=str as fallback
                
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"  ⚠ Cache write error for {ticker}: {e}")
    
    def clear_cache(self):
        """Clear all cached data"""
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
            print("✓ Cache cleared")
        except Exception as e:
            print(f"⚠ Error clearing cache: {e}")


# Test function
if __name__ == "__main__":
    print("Testing Data Fetcher...")
    fetcher = DataFetcher()
    
    # Test getting stock universe
    tickers = fetcher.get_stock_universe()
    print(f"\nFound {len(tickers)} tickers")
    
    # Test fetching single stock
    if tickers:
        test_ticker = tickers[0]
        print(f"\nTesting fetch for {test_ticker}...")
        data = fetcher.fetch_stock_data(test_ticker)
        
        if data:
            print(f"✓ Successfully fetched {data['name']}")
            print(f"  Price: ${data['current_price']:.2f}")
            print(f"  Market Cap: ${data['market_cap']:,}" if data['market_cap'] else "  Market Cap: N/A")
            print(f"  P/E Ratio: {data['pe_ratio']:.2f}" if data['pe_ratio'] else "  P/E Ratio: N/A")
        else:
            print(f"✗ Failed to fetch data")
