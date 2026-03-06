"""
Stock Scout - Simple Edition
Find breakout stocks, assess risk, track watchlist
Now with MULTI-SOURCE data: Yahoo + Insider Trading + Short Interest + Finviz
"""

import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import json
import threading
from pathlib import Path
from datetime import datetime
import yfinance as yf
import requests
from bs4 import BeautifulSoup
import sqlite3
import time

# ===== YFINANCE RATE LIMITER =====

class YFinanceRateLimiter:
    """Rate limiter and cache for yfinance to avoid 'too many requests' errors"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._last_request_time = 0
            cls._instance._min_delay = 0.3  # 300ms between requests
            cls._instance._cache = {}  # ticker -> (timestamp, data)
            cls._instance._cache_ttl = 30  # Cache valid for 30 seconds
            cls._instance._lock = threading.Lock()
        return cls._instance
    
    def get_ticker(self, ticker):
        """Get a yfinance Ticker object with rate limiting and caching"""
        with self._lock:
            now = time.time()
            
            # Check cache first
            if ticker in self._cache:
                cache_time, cached_stock = self._cache[ticker]
                if now - cache_time < self._cache_ttl:
                    return cached_stock
            
            # Rate limit
            elapsed = now - self._last_request_time
            if elapsed < self._min_delay:
                time.sleep(self._min_delay - elapsed)
            
            # Create new ticker
            stock = yf.Ticker(ticker)
            self._last_request_time = time.time()
            self._cache[ticker] = (time.time(), stock)
            return stock
    
    def clear_cache(self, ticker=None):
        """Clear cache for a specific ticker or all"""
        with self._lock:
            if ticker:
                self._cache.pop(ticker, None)
            else:
                self._cache.clear()

# Global instance
yf_limiter = YFinanceRateLimiter()

# ===== DATA SOURCES =====

class InsiderTrading:
    """Get insider buying/selling from OpenInsider"""
    
    def get_activity(self, ticker, days=30):
        try:
            url = f"http://openinsider.com/screener?s={ticker}&o=&pl=&ph=&ll=&lh=&fd={days}&fdr=&td=0"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=3)
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            table = soup.find('table', {'class': 'tinytable'})
            if not table:
                return {'buys': 0, 'sells': 0, 'signal': None}
            
            buys, sells = 0, 0
            for row in table.find_all('tr')[1:]:
                cols = row.find_all('td')
                if len(cols) >= 5:
                    trans = cols[4].text.strip()
                    if trans == 'P': buys += 1
                    elif trans == 'S': sells += 1
            
            signal = None
            if buys > sells + 2: signal = "🟢 INSIDER BUYING"
            elif sells > buys + 2: signal = "🔴 INSIDER SELLING"
            
            return {'buys': buys, 'sells': sells, 'signal': signal}
        except:
            return {'buys': 0, 'sells': 0, 'signal': None}


class ShortInterest:
    """Get short interest / squeeze potential"""
    
    def get_short_data(self, ticker):
        try:
            # Try Finviz for short interest
            url = f"https://finviz.com/quote.ashx?t={ticker}"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=3)
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            short_pct = 0
            tables = soup.find_all('table', {'class': 'snapshot-table2'})
            for table in tables:
                for row in table.find_all('tr'):
                    cells = row.find_all('td')
                    for i, cell in enumerate(cells):
                        if 'Short Float' in cell.text:
                            if i + 1 < len(cells):
                                val = cells[i+1].text.replace('%', '')
                                try: short_pct = float(val)
                                except: pass
            
            signal = None
            if short_pct > 20: signal = "🚀 HIGH SHORT - SQUEEZE POTENTIAL"
            elif short_pct > 10: signal = "⚠️ Elevated short interest"
            
            return {'short_percent': short_pct, 'signal': signal}
        except:
            return {'short_percent': 0, 'signal': None}


class NewsSentiment:
    """Analyze news headlines for bullish/bearish signals AND specific catalysts"""
    
    # ========== MOONSHOT CATALYST PATTERNS ==========
    # These are SPECIFIC events that can cause 20-1000% moves
    # ML will learn which ones actually work
    
    CATALYSTS = {
        # FDA/Biotech catalysts (potential 50-500% moves)
        'FDA Approval': ['fda approves', 'fda approval', 'fda clears', 'receives fda', 'granted fda'],
        'FDA Fast Track': ['fast track', 'breakthrough therapy', 'priority review', 'accelerated approval'],
        'Clinical Trial Success': ['phase 3 success', 'positive phase', 'met primary endpoint', 'trial success', 
                                   'positive results', 'statistically significant', 'met endpoint'],
        'Clinical Trial Failure': ['phase 3 fail', 'missed endpoint', 'trial fail', 'negative results', 
                                   'did not meet', 'discontinued trial'],
        
        # Earnings catalysts (potential 20-100% moves)
        'Earnings Beat': ['beats estimate', 'earnings beat', 'tops estimate', 'exceeds expectations',
                          'blowout quarter', 'crushes estimate', 'beats on revenue', 'beats on eps'],
        'Earnings Miss': ['misses estimate', 'earnings miss', 'falls short', 'disappoints', 
                          'below expectations', 'misses on revenue', 'misses on eps'],
        'Guidance Raised': ['raises guidance', 'raises outlook', 'boosts forecast', 'increases guidance',
                            'lifts outlook', 'upward revision'],
        'Guidance Cut': ['cuts guidance', 'lowers outlook', 'reduces forecast', 'slashes guidance',
                         'warns on', 'downward revision'],
        
        # M&A catalysts (potential 20-50% moves)
        'Acquisition Target': ['acquisition', 'buyout', 'takeover bid', 'merger agreement', 
                               'to be acquired', 'receives offer', 'deal to buy'],
        'Major Partnership': ['partnership with', 'strategic alliance', 'collaboration with',
                              'deal with', 'agreement with', 'teams up with', 'joint venture'],
        'Major Contract': ['wins contract', 'awarded contract', 'secures deal', 'lands contract',
                           'government contract', 'million contract', 'billion contract'],
        
        # Short squeeze catalysts (potential 100-1000% moves)  
        'Short Squeeze': ['short squeeze', 'shorts covering', 'short interest spikes', 'gamma squeeze'],
        'Retail Frenzy': ['wallstreetbets', 'reddit traders', 'meme stock', 'retail army',
                          'retail investors pile', 'social media buzz'],
        
        # Analyst catalysts (potential 10-30% moves)
        'Analyst Upgrade': ['upgrade', 'raised to buy', 'initiates buy', 'price target raised',
                            'outperform', 'overweight'],
        'Analyst Downgrade': ['downgrade', 'cut to sell', 'price target cut', 'underperform',
                              'underweight', 'reduced rating'],
        
        # Product/Business catalysts (potential 20-100% moves)
        'Product Launch': ['launches new', 'unveils', 'introduces', 'announces new product',
                           'rolls out', 'releases new'],
        'Major Customer Win': ['signs deal with', 'new customer', 'wins business from',
                               'selected by', 'chosen by'],
        'Expansion News': ['expands into', 'enters market', 'international expansion',
                           'opens new', 'new locations'],
        
        # Negative catalysts (can cause big drops)
        'Bankruptcy Risk': ['bankruptcy', 'chapter 11', 'creditor', 'debt restructuring',
                            'going concern', 'default'],
        'Legal Trouble': ['lawsuit', 'sued', 'investigation', 'sec probe', 'doj investigation',
                          'fraud allegation', 'class action'],
        'Management Exodus': ['ceo resigns', 'cfo leaves', 'executive departure', 'management shakeup'],
        'Dilution': ['stock offering', 'secondary offering', 'share dilution', 'raises capital',
                     'equity offering', 'atm offering'],
    }
    
    # General sentiment keywords (less specific, lower weight)
    BULLISH = [
        'surge', 'soar', 'rally', 'jump', 'breakout', 'strong', 'growth', 'profit', 
        'record', 'bullish', 'positive', 'buy rating'
    ]
    
    BEARISH = [
        'crash', 'plunge', 'tank', 'drop', 'fall', 'decline', 'weak', 'loss', 
        'bearish', 'negative', 'sell rating', 'warning'
    ]
    
    def detect_catalysts(self, headlines):
        """Detect specific catalysts from headlines - returns list of catalyst signals for ML"""
        if not headlines:
            return []
        
        detected = []
        seen_types = set()  # Avoid duplicate catalyst types
        
        for headline in headlines:
            hl = headline.lower()
            
            for catalyst_type, patterns in self.CATALYSTS.items():
                if catalyst_type in seen_types:
                    continue
                    
                for pattern in patterns:
                    if pattern in hl:
                        # Create a normalized signal that ML can learn from
                        signal = f"🎯 Catalyst: {catalyst_type}"
                        detected.append({
                            'type': catalyst_type,
                            'signal': signal,
                            'headline': headline[:100],
                            'is_positive': catalyst_type not in [
                                'Clinical Trial Failure', 'Earnings Miss', 'Guidance Cut',
                                'Analyst Downgrade', 'Bankruptcy Risk', 'Legal Trouble',
                                'Management Exodus', 'Dilution'
                            ]
                        })
                        seen_types.add(catalyst_type)
                        break
        
        return detected
    
    def analyze_headlines(self, headlines):
        """Analyze headlines for BOTH general sentiment AND specific catalysts"""
        if not headlines:
            return {'score': 0, 'signal': None, 'bullish_count': 0, 'bearish_count': 0, 
                    'catalysts': [], 'catalyst_signals': []}
        
        bullish_count = 0
        bearish_count = 0
        bullish_headlines = []
        bearish_headlines = []
        
        # First: Detect specific catalysts (high value)
        catalysts = self.detect_catalysts(headlines)
        catalyst_signals = [c['signal'] for c in catalysts]
        
        # Calculate catalyst score
        catalyst_score = 0
        for cat in catalysts:
            if cat['is_positive']:
                catalyst_score += 25  # Positive catalysts worth more
            else:
                catalyst_score -= 25  # Negative catalysts hurt
        
        for headline in headlines:
            hl = headline.lower()
            
            # Check for bullish keywords
            for word in self.BULLISH:
                if word in hl:
                    bullish_count += 1
                    if headline not in bullish_headlines:
                        bullish_headlines.append(headline)
                    break
            
            # Check for bearish keywords
            for word in self.BEARISH:
                if word in hl:
                    bearish_count += 1
                    if headline not in bearish_headlines:
                        bearish_headlines.append(headline)
                    break
        
        # Calculate net sentiment
        net = bullish_count - bearish_count
        sentiment_score = net * 10  # +/- 10 points per net headline
        
        # Total score combines sentiment + catalyst bonus
        total_score = sentiment_score + catalyst_score
        
        signal = None
        if catalysts:
            # Lead with the most important catalyst
            signal = catalysts[0]['signal']
        elif net >= 2:
            signal = f"📰 Bullish news ({bullish_count} positive headlines)"
        elif net <= -2:
            signal = f"📰 Bearish news ({bearish_count} negative headlines)"
        elif bullish_count > 0:
            signal = f"📰 Mostly positive news"
        elif bearish_count > 0:
            signal = f"📰 Caution - negative headlines"
        
        return {
            'score': total_score,
            'signal': signal,
            'bullish_count': bullish_count,
            'bearish_count': bearish_count,
            'bullish_headlines': bullish_headlines[:3],
            'bearish_headlines': bearish_headlines[:3],
            'catalysts': catalysts,  # Full catalyst details
            'catalyst_signals': catalyst_signals  # Just the signal strings for ML
        }
    
    def get_stocktwits_sentiment(self, ticker):
        """Get sentiment from StockTwits with volume/trending detection"""
        try:
            url = f"https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=5)
            data = resp.json()
            
            if 'symbol' in data and 'watchlist_count' in data['symbol']:
                watchlist = data['symbol']['watchlist_count']
            else:
                watchlist = 0
            
            bullish = 0
            bearish = 0
            message_count = 0
            
            if 'messages' in data:
                message_count = len(data['messages'])
                for msg in data['messages'][:20]:
                    sentiment = msg.get('entities', {}).get('sentiment', {})
                    if sentiment:
                        if sentiment.get('basic') == 'Bullish':
                            bullish += 1
                        elif sentiment.get('basic') == 'Bearish':
                            bearish += 1
            
            total = bullish + bearish
            signals = []
            
            # High message volume = trending
            if message_count >= 30:
                signals.append(f"🔥 Trending on StockTwits ({message_count} msgs)")
            
            # High watchlist = popular
            if watchlist >= 50000:
                signals.append(f"👀 Popular ({watchlist:,} watching)")
            
            if total > 0:
                bull_pct = bullish / total * 100
                if bull_pct >= 70:
                    signals.append(f"🐂 StockTwits {bull_pct:.0f}% bullish")
                elif bull_pct <= 30:
                    signals.append(f"🐻 StockTwits {100-bull_pct:.0f}% bearish")
            else:
                bull_pct = 50
            
            return {
                'bullish': bullish,
                'bearish': bearish,
                'bull_pct': bull_pct,
                'watchlist_count': watchlist,
                'message_count': message_count,
                'signal': signals[0] if signals else None,
                'all_signals': signals  # Return all social signals
            }
        except:
            return {'bullish': 0, 'bearish': 0, 'signal': None, 'all_signals': []}
    
    def get_reddit_mentions(self, ticker):
        """Check if stock is mentioned on Reddit/WSB - uses free Pushshift or similar"""
        try:
            # Use a free API to check Reddit mentions
            # This checks if ticker appears in recent WSB posts
            url = f"https://api.pushshift.io/reddit/search/submission/?subreddit=wallstreetbets&q={ticker}&size=10&after=1d"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=3)
            
            if resp.status_code == 200:
                data = resp.json()
                mentions = len(data.get('data', []))
                if mentions >= 5:
                    return {
                        'mentions': mentions,
                        'signal': f"🦍 WSB Trending ({mentions} posts)",
                        'is_trending': True
                    }
                elif mentions >= 1:
                    return {
                        'mentions': mentions,
                        'signal': f"🦍 WSB Mentioned ({mentions} posts)",
                        'is_trending': False
                    }
            return {'mentions': 0, 'signal': None, 'is_trending': False}
        except:
            return {'mentions': 0, 'signal': None, 'is_trending': False}
    
    def get_yahoo_news(self, ticker):
        """Get news headlines from Yahoo Finance"""
        try:
            stock = yf_limiter.get_ticker(ticker)
            news = stock.news
            headlines = []
            
            for item in news[:10]:
                title = item.get('title', '')
                if title:
                    headlines.append(title)
            
            return headlines
        except:
            return []


class FinvizData:
    """Get comprehensive data from Finviz - analyst ratings, technicals, fundamentals, news"""
    
    def __init__(self):
        self._last_request_time = 0
        self._min_delay = 0.5  # Minimum seconds between requests
    
    def get_data(self, ticker):
        import time
        
        # Rate limiting - wait if needed
        elapsed = time.time() - self._last_request_time
        if elapsed < self._min_delay:
            time.sleep(self._min_delay - elapsed)
        
        try:
            url = f"https://finviz.com/quote.ashx?t={ticker}"
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            resp = requests.get(url, headers=headers, timeout=5)
            self._last_request_time = time.time()
            
            # Check for rate limiting
            if resp.status_code == 429:
                print(f"⚠️ Finviz rate limited - waiting 5s...")
                time.sleep(5)
                resp = requests.get(url, headers=headers, timeout=5)
            
            if resp.status_code != 200:
                return {'rating': None, 'target': None, 'news': [], 'error': f'HTTP {resp.status_code}'}
            
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            result = {
                'rating': None, 'target': None, 'news': [],
                'rsi': None, 'short_float': None, 'insider_own': None,
                'insider_trans': None, 'inst_own': None, 'inst_trans': None,
                'perf_week': None, 'perf_month': None, 'earnings': None,
                'sma20': None, 'sma50': None, 'sma200': None, 'rel_volume': None,
                # NEW: Fundamental data
                'pe': None, 'forward_pe': None, 'eps': None, 'eps_next_y': None,
                'peg': None, 'ps': None, 'pb': None, 'profit_margin': None
            }
            
            # Parse snapshot table - contains ALL the good stuff
            snapshot = soup.find('table', class_='snapshot-table2')
            if snapshot:
                for row in snapshot.find_all('tr'):
                    cells = row.find_all('td')
                    for i in range(0, len(cells), 2):
                        if i + 1 < len(cells):
                            label = cells[i].text.strip()
                            value = cells[i+1].text.strip()
                            
                            # Extract all catalysts
                            try:
                                if label == 'Recom': result['rating'] = float(value)
                                elif label == 'Target Price': result['target'] = float(value)
                                elif label == 'RSI (14)': result['rsi'] = float(value)
                                elif label == 'Short Float': result['short_float'] = value
                                elif label == 'Insider Own': result['insider_own'] = value
                                elif label == 'Insider Trans': result['insider_trans'] = value
                                elif label == 'Inst Own': result['inst_own'] = value
                                elif label == 'Inst Trans': result['inst_trans'] = value
                                elif label == 'Perf Week': result['perf_week'] = value
                                elif label == 'Perf Month': result['perf_month'] = value
                                elif label == 'Earnings': result['earnings'] = value
                                elif label == 'SMA20': result['sma20'] = value
                                elif label == 'SMA50': result['sma50'] = value
                                elif label == 'SMA200': result['sma200'] = value
                                elif label == 'Rel Volume': result['rel_volume'] = float(value)
                                # NEW: Fundamental data
                                elif label == 'P/E': result['pe'] = float(value) if value != '-' else None
                                elif label == 'Forward P/E': result['forward_pe'] = float(value) if value != '-' else None
                                elif label == 'EPS (ttm)': result['eps'] = float(value) if value != '-' else None
                                elif label == 'EPS next Y': result['eps_next_y'] = value
                                elif label == 'PEG': result['peg'] = float(value) if value != '-' else None
                                elif label == 'P/S': result['ps'] = float(value) if value != '-' else None
                                elif label == 'P/B': result['pb'] = float(value) if value != '-' else None
                                elif label == 'Profit Margin': result['profit_margin'] = value
                            except:
                                pass
            
            # Get recent news headlines
            news_table = soup.find('table', {'id': 'news-table'})
            if news_table:
                for row in news_table.find_all('tr')[:5]:
                    link = row.find('a')
                    if link:
                        result['news'].append(link.text.strip()[:80])
            
            return result
        except Exception as e:
            return {'rating': None, 'target': None, 'news': [], 'error': str(e)}


class MarketContext:
    """Capture market conditions at prediction time for ML training"""
    
    @staticmethod
    def get_context():
        """Get current market context data"""
        context = {
            'market_trend': 'NEUTRAL',
            'spy_price': None,
            'spy_change_5d': None,
            'vix_level': None,
        }
        
        try:
            # Get SPY data for market trend
            spy = yf.Ticker("SPY")
            hist = spy.history(period="1mo")
            
            if len(hist) >= 5:
                context['spy_price'] = round(hist['Close'].iloc[-1], 2)
                
                # 5-day change
                price_5d_ago = hist['Close'].iloc[-6] if len(hist) >= 6 else hist['Close'].iloc[0]
                context['spy_change_5d'] = round(((hist['Close'].iloc[-1] / price_5d_ago) - 1) * 100, 2)
                
                # Determine trend based on moving averages
                sma_20 = hist['Close'].tail(20).mean() if len(hist) >= 20 else hist['Close'].mean()
                sma_50 = hist['Close'].mean() if len(hist) >= 20 else None
                current = hist['Close'].iloc[-1]
                
                if sma_50 and current > sma_20 > sma_50:
                    context['market_trend'] = 'BULLISH'
                elif sma_50 and current < sma_20 < sma_50:
                    context['market_trend'] = 'BEARISH'
                elif context['spy_change_5d'] and context['spy_change_5d'] > 2:
                    context['market_trend'] = 'BULLISH'
                elif context['spy_change_5d'] and context['spy_change_5d'] < -2:
                    context['market_trend'] = 'BEARISH'
        except Exception as e:
            print(f"Error getting SPY data: {e}")
        
        try:
            # Get VIX for volatility context
            vix = yf.Ticker("^VIX")
            vix_hist = vix.history(period="5d")
            if len(vix_hist) > 0:
                context['vix_level'] = round(vix_hist['Close'].iloc[-1], 2)
        except Exception as e:
            print(f"Error getting VIX data: {e}")
        
        return context
    
    @staticmethod
    def get_stock_ml_features(ticker):
        """Get ML features for a specific stock"""
        features = {
            'sector': None,
            'days_to_earnings': -1,
            'market_cap': None,
        }
        
        try:
            stock = yf_limiter.get_ticker(ticker)
            info = stock.info
            
            # Sector
            features['sector'] = info.get('sector', 'Unknown')
            
            # Market cap category
            market_cap = info.get('marketCap', 0)
            if market_cap >= 200_000_000_000:
                features['market_cap'] = 'MEGA'
            elif market_cap >= 10_000_000_000:
                features['market_cap'] = 'LARGE'
            elif market_cap >= 2_000_000_000:
                features['market_cap'] = 'MID'
            elif market_cap >= 300_000_000:
                features['market_cap'] = 'SMALL'
            else:
                features['market_cap'] = 'MICRO'
            
            # Days to earnings (try to get from calendar)
            try:
                calendar = stock.calendar
                if calendar is not None and 'Earnings Date' in calendar:
                    earnings_date = calendar['Earnings Date']
                    if isinstance(earnings_date, list) and len(earnings_date) > 0:
                        next_earnings = earnings_date[0]
                        if hasattr(next_earnings, 'date'):
                            days = (next_earnings.date() - datetime.now().date()).days
                            features['days_to_earnings'] = max(days, -1)
            except:
                pass
                
        except Exception as e:
            print(f"Error getting ML features for {ticker}: {e}")
        
        return features


class MacroSnapshot:
    """
    Capture global/macro market context for ML learning.
    Tracks commodities, sector ETFs, global indices, and news keywords.
    This data is stored per-day and linked to predictions for future ML correlation.
    """
    
    # Sector ETFs to track
    SECTOR_ETFS = {
        'XLF': 'Financials',
        'XLE': 'Energy', 
        'XLK': 'Technology',
        'XLV': 'Healthcare',
        'XLI': 'Industrials',
        'XLP': 'Consumer Staples',
        'XLY': 'Consumer Discretionary',
        'XLB': 'Materials',
        'XLU': 'Utilities',
        'XLRE': 'Real Estate',
    }
    
    # Commodities and global indices
    MACRO_TICKERS = {
        'GLD': 'Gold',
        'SLV': 'Silver',
        'USO': 'Oil',
        'UNG': 'Natural Gas',
        'DXY': 'US Dollar',  # Note: May need ^DX-Y.NYB for Yahoo
        'TLT': 'Treasury Bonds (20yr)',
        'EEM': 'Emerging Markets',
        'FXI': 'China',
        'EWJ': 'Japan',
        'EWZ': 'Brazil',
        'VWO': 'Intl Emerging',
    }
    
    # News keywords that indicate major global events
    MACRO_KEYWORDS = {
        'war': 'Geopolitical',
        'invasion': 'Geopolitical',
        'military': 'Geopolitical',
        'sanctions': 'Geopolitical',
        'fed': 'Federal Reserve',
        'rate hike': 'Federal Reserve',
        'rate cut': 'Federal Reserve',
        'fomc': 'Federal Reserve',
        'powell': 'Federal Reserve',
        'inflation': 'Inflation',
        'cpi': 'Inflation',
        'recession': 'Recession',
        'layoffs': 'Recession',
        'unemployment': 'Recession',
        'tariff': 'Trade War',
        'china': 'China',
        'taiwan': 'Geopolitical',
        'oil': 'Energy',
        'opec': 'Energy',
        'bitcoin': 'Crypto',
        'crypto': 'Crypto',
        'bank fail': 'Banking Crisis',
        'bank run': 'Banking Crisis',
        'debt ceiling': 'Fiscal Policy',
        'shutdown': 'Government',
        'election': 'Political',
    }
    
    DB_PATH = Path(__file__).parent / "ml_insights.db"
    
    @classmethod
    def init_db(cls):
        """Create macro snapshot table if it doesn't exist"""
        conn = sqlite3.connect(cls.DB_PATH)
        c = conn.cursor()
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS macro_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE,
                timestamp TEXT,
                
                -- Market indices
                spy_price REAL,
                spy_change_1d REAL,
                spy_change_5d REAL,
                vix_level REAL,
                
                -- Sector ETF changes (5-day)
                xlf_change REAL,
                xle_change REAL,
                xlk_change REAL,
                xlv_change REAL,
                xli_change REAL,
                xlp_change REAL,
                xly_change REAL,
                xlb_change REAL,
                xlu_change REAL,
                xlre_change REAL,
                
                -- Commodities (5-day change)
                gold_change REAL,
                silver_change REAL,
                oil_change REAL,
                nat_gas_change REAL,
                treasury_change REAL,
                
                -- Global (5-day change)
                emerging_change REAL,
                china_change REAL,
                japan_change REAL,
                
                -- News/Events
                macro_keywords TEXT,
                macro_events TEXT,
                headlines_json TEXT,
                
                -- Binary Tags (Entity+Action patterns)
                binary_tags TEXT,
                tagged_headlines TEXT,
                untagged_headlines TEXT,
                
                -- Overall macro sentiment
                macro_sentiment TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    @classmethod
    def get_5d_change(cls, ticker):
        """Get 5-day percentage change for a ticker"""
        try:
            stock = yf_limiter.get_ticker(ticker)
            hist = stock.history(period="10d")
            if len(hist) >= 5:
                current = hist['Close'].iloc[-1]
                past = hist['Close'].iloc[-6] if len(hist) >= 6 else hist['Close'].iloc[0]
                return round(((current / past) - 1) * 100, 2)
        except:
            pass
        return None
    
    @classmethod
    def get_1d_change(cls, ticker):
        """Get 1-day percentage change for a ticker"""
        try:
            stock = yf_limiter.get_ticker(ticker)
            hist = stock.history(period="5d")
            if len(hist) >= 2:
                current = hist['Close'].iloc[-1]
                yesterday = hist['Close'].iloc[-2]
                return round(((current / yesterday) - 1) * 100, 2)
        except:
            pass
        return None
    
    @classmethod
    def fetch_macro_news_keywords(cls):
        """Fetch and analyze top news headlines for macro keywords.
        Returns:
            - detected: dict of category -> list of keywords found
            - headlines_by_category: dict of category -> list of actual headline strings
            - all_headlines: list of all headlines (up to 30)
        """
        detected = {}  # category -> keywords found
        headlines_by_category = {}  # category -> list of full headlines
        all_headlines = []
        seen_headlines = set()  # Dedupe
        
        try:
            # Try to get market news from Finviz
            url = "https://finviz.com/news.ashx"
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            resp = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # Find news headlines
            for link in soup.find_all('a', class_='nn-tab-link'):
                headline_text = link.text.strip()
                headline_lower = headline_text.lower()
                
                # Skip dupes
                if headline_lower in seen_headlines:
                    continue
                seen_headlines.add(headline_lower)
                all_headlines.append(headline_text)
                
                # Check for macro keywords and group headlines by category
                for keyword, category in cls.MACRO_KEYWORDS.items():
                    if keyword in headline_lower:
                        # Track keyword counts
                        if category not in detected:
                            detected[category] = []
                        if keyword not in detected[category]:
                            detected[category].append(keyword)
                        
                        # Store the actual headline under this category (dedupe per category)
                        if category not in headlines_by_category:
                            headlines_by_category[category] = []
                        if headline_text not in headlines_by_category[category]:
                            headlines_by_category[category].append(headline_text)
                        break  # Only categorize headline once
                        
        except Exception as e:
            print(f"Error fetching macro news: {e}")
        
        return detected, headlines_by_category, all_headlines[:30]
    
    @classmethod
    def capture_snapshot(cls):
        """
        Capture current macro snapshot. 
        Returns the snapshot data and stores it in DB.
        Only stores one snapshot per day.
        """
        cls.init_db()
        today = datetime.now().strftime('%Y-%m-%d')
        
        # Check if we already have today's snapshot
        conn = sqlite3.connect(cls.DB_PATH)
        c = conn.cursor()
        c.execute("SELECT id FROM macro_snapshots WHERE date = ?", (today,))
        existing = c.fetchone()
        
        if existing:
            # Return existing snapshot
            c.execute("SELECT * FROM macro_snapshots WHERE date = ?", (today,))
            row = c.fetchone()
            conn.close()
            return {'status': 'exists', 'date': today, 'id': existing[0]}
        
        print(f"📊 Capturing macro snapshot for {today}...")
        
        snapshot = {
            'date': today,
            'timestamp': datetime.now().isoformat(),
        }
        
        # SPY data
        try:
            spy = yf.Ticker("SPY")
            hist = spy.history(period="10d")
            if len(hist) > 0:
                snapshot['spy_price'] = round(hist['Close'].iloc[-1], 2)
                snapshot['spy_change_1d'] = cls.get_1d_change("SPY")
                snapshot['spy_change_5d'] = cls.get_5d_change("SPY")
        except:
            pass
        
        # VIX
        try:
            vix = yf.Ticker("^VIX")
            hist = vix.history(period="5d")
            if len(hist) > 0:
                snapshot['vix_level'] = round(hist['Close'].iloc[-1], 2)
        except:
            pass
        
        # Sector ETFs (5-day changes)
        for etf, name in cls.SECTOR_ETFS.items():
            key = f"{etf.lower()}_change"
            snapshot[key] = cls.get_5d_change(etf)
        
        # Commodities
        snapshot['gold_change'] = cls.get_5d_change('GLD')
        snapshot['silver_change'] = cls.get_5d_change('SLV')
        snapshot['oil_change'] = cls.get_5d_change('USO')
        snapshot['nat_gas_change'] = cls.get_5d_change('UNG')
        snapshot['treasury_change'] = cls.get_5d_change('TLT')
        
        # Global indices
        snapshot['emerging_change'] = cls.get_5d_change('EEM')
        snapshot['china_change'] = cls.get_5d_change('FXI')
        snapshot['japan_change'] = cls.get_5d_change('EWJ')
        
        # Macro news keywords and headlines
        keywords, headlines_by_category, all_headlines = cls.fetch_macro_news_keywords()
        snapshot['macro_keywords'] = json.dumps(keywords) if keywords else None
        snapshot['macro_events'] = json.dumps(list(keywords.keys())) if keywords else None
        snapshot['headlines_json'] = json.dumps(headlines_by_category) if headlines_by_category else None
        
        # NEW: Process through Entity+Action pattern matcher for binary tags
        from news_scorer import passes_dual_gate, match_patterns, MACRO_PATTERN_TAGS
        
        active_tags = set()
        tagged_headlines = []
        untagged_headlines = []
        
        for headline in all_headlines:
            passes, gate = passes_dual_gate(headline)
            if not passes:
                continue  # Ignore irrelevant (tigers)
            
            tags = match_patterns(headline)
            if tags:
                active_tags.update(tags)
                tagged_headlines.append({'headline': headline, 'tags': tags})
            else:
                untagged_headlines.append(headline)
        
        # Store binary tags as JSON for this snapshot
        snapshot['binary_tags'] = json.dumps(list(active_tags)) if active_tags else None
        snapshot['tagged_headlines'] = json.dumps(tagged_headlines[:30]) if tagged_headlines else None
        snapshot['untagged_headlines'] = json.dumps(untagged_headlines[:20]) if untagged_headlines else None
        
        print(f"📊 Pattern matcher: {len(active_tags)} binary tags detected")
        
        # Ensure new columns exist (for existing databases)
        for col_sql in [
            "ALTER TABLE macro_snapshots ADD COLUMN headlines_json TEXT",
            "ALTER TABLE macro_snapshots ADD COLUMN binary_tags TEXT",
            "ALTER TABLE macro_snapshots ADD COLUMN tagged_headlines TEXT",
            "ALTER TABLE macro_snapshots ADD COLUMN untagged_headlines TEXT",
        ]:
            try:
                c.execute(col_sql)
            except:
                pass  # Column already exists
        
        # Determine overall sentiment
        bullish_count = 0
        bearish_count = 0
        
        # Count sector trends
        for etf in cls.SECTOR_ETFS.keys():
            change = snapshot.get(f"{etf.lower()}_change")
            if change:
                if change > 2: bullish_count += 1
                elif change < -2: bearish_count += 1
        
        # Factor in VIX
        vix = snapshot.get('vix_level', 20)
        if vix and vix > 25: bearish_count += 2
        elif vix and vix < 15: bullish_count += 2
        
        # Determine sentiment
        if bullish_count > bearish_count + 3:
            snapshot['macro_sentiment'] = 'BULLISH'
        elif bearish_count > bullish_count + 3:
            snapshot['macro_sentiment'] = 'BEARISH'
        else:
            snapshot['macro_sentiment'] = 'NEUTRAL'
        
        # Store in database
        try:
            c.execute('''
                INSERT INTO macro_snapshots (
                    date, timestamp, spy_price, spy_change_1d, spy_change_5d, vix_level,
                    xlf_change, xle_change, xlk_change, xlv_change, xli_change,
                    xlp_change, xly_change, xlb_change, xlu_change, xlre_change,
                    gold_change, silver_change, oil_change, nat_gas_change, treasury_change,
                    emerging_change, china_change, japan_change,
                    macro_keywords, macro_events, headlines_json,
                    binary_tags, tagged_headlines, untagged_headlines,
                    macro_sentiment
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                snapshot.get('date'),
                snapshot.get('timestamp'),
                snapshot.get('spy_price'),
                snapshot.get('spy_change_1d'),
                snapshot.get('spy_change_5d'),
                snapshot.get('vix_level'),
                snapshot.get('xlf_change'),
                snapshot.get('xle_change'),
                snapshot.get('xlk_change'),
                snapshot.get('xlv_change'),
                snapshot.get('xli_change'),
                snapshot.get('xlp_change'),
                snapshot.get('xly_change'),
                snapshot.get('xlb_change'),
                snapshot.get('xlu_change'),
                snapshot.get('xlre_change'),
                snapshot.get('gold_change'),
                snapshot.get('silver_change'),
                snapshot.get('oil_change'),
                snapshot.get('nat_gas_change'),
                snapshot.get('treasury_change'),
                snapshot.get('emerging_change'),
                snapshot.get('china_change'),
                snapshot.get('japan_change'),
                snapshot.get('macro_keywords'),
                snapshot.get('macro_events'),
                snapshot.get('headlines_json'),
                snapshot.get('binary_tags'),
                snapshot.get('tagged_headlines'),
                snapshot.get('untagged_headlines'),
                snapshot.get('macro_sentiment'),
            ))
            conn.commit()
            snapshot_id = c.lastrowid
            print(f"✅ Macro snapshot saved (ID: {snapshot_id})")
        except Exception as e:
            print(f"Error saving macro snapshot: {e}")
            snapshot_id = None
        
        conn.close()
        
        snapshot['id'] = snapshot_id
        snapshot['status'] = 'new'
        return snapshot
    
    @classmethod
    def get_today_snapshot(cls):
        """Get today's macro snapshot (capture if needed)"""
        return cls.capture_snapshot()
    
    @classmethod
    def get_snapshot_summary(cls, snapshot):
        """Get a human-readable summary of the macro snapshot"""
        lines = []
        lines.append(f"📊 MACRO SNAPSHOT - {snapshot.get('date', 'N/A')}")
        lines.append("=" * 40)
        
        # Market
        spy_chg = snapshot.get('spy_change_5d', 0) or 0
        vix = snapshot.get('vix_level', 0) or 0
        sentiment = snapshot.get('macro_sentiment', 'NEUTRAL')
        lines.append(f"Market: SPY {'+' if spy_chg >= 0 else ''}{spy_chg:.1f}% (5d), VIX {vix:.1f}")
        lines.append(f"Sentiment: {sentiment}")
        
        # Top moving sectors
        sector_moves = []
        for etf, name in cls.SECTOR_ETFS.items():
            chg = snapshot.get(f"{etf.lower()}_change")
            if chg:
                sector_moves.append((name, chg))
        sector_moves.sort(key=lambda x: x[1], reverse=True)
        
        if sector_moves:
            lines.append("\nSector Leaders:")
            for name, chg in sector_moves[:3]:
                lines.append(f"  {name}: {'+' if chg >= 0 else ''}{chg:.1f}%")
            lines.append("Sector Laggards:")
            for name, chg in sector_moves[-3:]:
                lines.append(f"  {name}: {'+' if chg >= 0 else ''}{chg:.1f}%")
        
        # Commodities
        lines.append("\nCommodities:")
        gold = snapshot.get('gold_change', 0) or 0
        silver = snapshot.get('silver_change', 0) or 0
        oil = snapshot.get('oil_change', 0) or 0
        lines.append(f"  Gold: {'+' if gold >= 0 else ''}{gold:.1f}%, Silver: {'+' if silver >= 0 else ''}{silver:.1f}%, Oil: {'+' if oil >= 0 else ''}{oil:.1f}%")
        
        # Macro events
        events = snapshot.get('macro_events')
        if events:
            try:
                event_list = json.loads(events) if isinstance(events, str) else events
                if event_list:
                    lines.append(f"\n⚠️ Macro Events: {', '.join(event_list)}")
            except:
                pass
        
        return '\n'.join(lines)


def normalize_signal(signal):
    """
    Normalize specific signals to general patterns for better ML learning.
    
    This converts signals like:
    - "🏦 Institutions buying +47.5%" -> "Institutional Buying"
    - "📅 Earnings soon: Nov 05 AMC" -> "Earnings Within 2 Weeks"
    - "🔥 +29% in 2 weeks" -> "Strong Recent Momentum"
    
    Returns the normalized pattern name.
    """
    if signal is None:
        return ""
    signal = str(signal).strip()
    if not signal:
        return ""
    signal_lower = signal.lower()
    
    # ========== CHECK FOR CATALYST SIGNALS FIRST ==========
    # These take priority and should be preserved as-is
    if '🎯 catalyst:' in signal_lower or 'catalyst:' in signal_lower:
        # Extract the catalyst type and keep it clean
        import re
        match = re.search(r'catalyst:\s*(.+)', signal, re.IGNORECASE)
        if match:
            catalyst_type = match.group(1).strip()
            return f"Catalyst: {catalyst_type}"
    
    # Institutional Buying patterns
    if 'institutions buying' in signal_lower or 'institutional' in signal_lower:
        return "Institutional Buying"
    
    # Insider activity
    if 'insider' in signal_lower:
        if 'accumulation' in signal_lower or 'buying' in signal_lower:
            return "Insider Buying"
        elif 'selling' in signal_lower:
            return "Insider Selling"
        return "Insider Activity"
    
    # Earnings-related (but not catalyst earnings which is caught above)
    if 'earnings' in signal_lower and 'soon' in signal_lower:
        return "Earnings Catalyst"
    
    # Short interest/squeeze (not catalyst short squeeze)
    if 'short' in signal_lower and 'catalyst' not in signal_lower:
        if 'squeeze' in signal_lower:
            return "Short Squeeze Setup"
        if 'high' in signal_lower or 'elevated' in signal_lower:
            return "High Short Interest"
    if 'short interest' in signal_lower or 'elevated short' in signal_lower:
        return "Elevated Short Interest"
    
    # Momentum patterns (🔥 +XX% in 2 weeks)
    if ('🔥' in signal or 'weeks' in signal_lower) and '%' in signal:
        import re
        match = re.search(r'\+?(\d+)%', signal)
        if match:
            pct = int(match.group(1))
            if pct >= 30:
                return "Very Strong Momentum (+30%+)"
            elif pct >= 20:
                return "Strong Momentum (+20%+)"
            elif pct >= 10:
                return "Good Momentum (+10%+)"
            else:
                return "Mild Momentum (<10%)"
        return "Recent Momentum"
    
    # Volume patterns
    if 'vol surge' in signal_lower or 'volume surge' in signal_lower:
        import re
        match = re.search(r'(\d+\.?\d*)x', signal_lower)
        if match:
            vol = float(match.group(1))
            if vol >= 3:
                return "Extreme Volume (3x+)"
            elif vol >= 2:
                return "High Volume (2x+)"
            else:
                return "Elevated Volume"
        return "Volume Surge"
    if 'unusual volume' in signal_lower:
        return "Unusual Volume"
    
    # Analyst ratings
    if 'analyst rating' in signal_lower:
        import re
        match = re.search(r'(\d+\.?\d*)/5', signal)
        if match:
            rating = float(match.group(1))
            if rating <= 1.5:
                return "Strong Buy Rating"
            elif rating <= 2.5:
                return "Buy Rating"
            elif rating <= 3.5:
                return "Hold Rating"
            else:
                return "Sell Rating"
        return "Analyst Rating"
    
    # Analyst targets
    if 'analyst target' in signal_lower:
        import re
        match = re.search(r'\+(\d+)%', signal)
        if match:
            target = int(match.group(1))
            if target >= 50:
                return "High Upside Target (50%+)"
            elif target >= 25:
                return "Good Upside Target (25%+)"
            else:
                return "Moderate Upside Target"
        return "Analyst Target"
    
    # News sentiment
    if 'bullish news' in signal_lower or 'positive headline' in signal_lower:
        return "Bullish News"
    if 'bearish news' in signal_lower or 'negative headline' in signal_lower or 'caution' in signal_lower:
        return "Bearish News"
    if 'mostly positive' in signal_lower:
        return "Mostly Positive News"
    
    # ========== SOCIAL/TRENDING SIGNALS ==========
    # StockTwits trending
    if 'trending on stocktwits' in signal_lower or '🔥' in signal and 'stocktwits' in signal_lower:
        return "Social: Trending StockTwits"
    if 'popular' in signal_lower and 'watching' in signal_lower:
        return "Social: High Watchlist"
    if 'stocktwits' in signal_lower:
        if '🐂' in signal or 'bullish' in signal_lower:
            return "Social: StockTwits Bullish"
        elif '🐻' in signal or 'bearish' in signal_lower:
            return "Social: StockTwits Bearish"
    
    # Reddit/WSB mentions
    if 'wsb' in signal_lower or 'wallstreetbets' in signal_lower or '🦍' in signal:
        if 'trending' in signal_lower:
            return "Social: WSB Trending"
        else:
            return "Social: WSB Mentioned"
    if 'reddit' in signal_lower:
        return "Social: Reddit Mentioned"
    
    # ========== CATALYST SIGNALS (NEW) ==========
    # These are specific high-impact catalysts from news detection
    if '🎯 catalyst:' in signal_lower:
        # Extract the catalyst type from the signal
        # Signal format: "🎯 Catalyst: FDA Approval"
        import re
        match = re.search(r'catalyst:\s*(.+)', signal, re.IGNORECASE)
        if match:
            catalyst_type = match.group(1).strip()
            return f"Catalyst: {catalyst_type}"
    
    # Also normalize any catalyst patterns that might come through differently
    catalyst_keywords = {
        'fda approval': 'Catalyst: FDA Approval',
        'fda approves': 'Catalyst: FDA Approval',
        'fda fast track': 'Catalyst: FDA Fast Track',
        'breakthrough therapy': 'Catalyst: FDA Fast Track',
        'clinical trial': 'Catalyst: Clinical Trial',
        'phase 3': 'Catalyst: Clinical Trial',
        'beats estimate': 'Catalyst: Earnings Beat',
        'earnings beat': 'Catalyst: Earnings Beat',
        'misses estimate': 'Catalyst: Earnings Miss',
        'earnings miss': 'Catalyst: Earnings Miss',
        'raises guidance': 'Catalyst: Guidance Raised',
        'cuts guidance': 'Catalyst: Guidance Cut',
        'acquisition': 'Catalyst: Acquisition',
        'buyout': 'Catalyst: Acquisition',
        'takeover': 'Catalyst: Acquisition',
        'partnership': 'Catalyst: Major Partnership',
        'contract': 'Catalyst: Major Contract',
        'short squeeze': 'Catalyst: Short Squeeze',
        'wallstreetbets': 'Catalyst: Retail Frenzy',
        'reddit': 'Catalyst: Retail Frenzy',
        'meme stock': 'Catalyst: Retail Frenzy',
        'upgrade': 'Catalyst: Analyst Upgrade',
        'downgrade': 'Catalyst: Analyst Downgrade',
        'product launch': 'Catalyst: Product Launch',
        'launches new': 'Catalyst: Product Launch',
        'bankruptcy': 'Catalyst: Bankruptcy Risk',
        'lawsuit': 'Catalyst: Legal Trouble',
        'investigation': 'Catalyst: Legal Trouble',
        'stock offering': 'Catalyst: Dilution',
        'secondary offering': 'Catalyst: Dilution',
    }
    
    for keyword, normalized in catalyst_keywords.items():
        if keyword in signal_lower:
            return normalized
    
    # Technical signals - map to exact DB values
    signal_mapping = {
        'above moving averages': 'Above Moving Averages',
        'rsi in sweet spot': 'RSI In Sweet Spot',
        'macd bullish': 'MACD Bullish',
        'macd bearish': 'MACD Bearish',
        'volume surge': 'Volume Surge',
        'near 52-week high': 'Near 52-Week High',
        'near 52w high': 'Near 52-Week High',
        'strong momentum': 'Strong Momentum',
        'breakout pattern': 'Breakout Pattern',
        'rsi overbought': 'RSI Overbought',
        'rsi oversold': 'RSI Oversold',
        'bullish ma cross': 'Bullish MA Cross',
        'golden cross': 'Golden Cross',
        'death cross': 'Death Cross',
        'support bounce': 'Support Bounce',
        'resistance break': 'Resistance Break',
        'catalyst upcoming': 'Catalyst Upcoming',
        'earnings soon': 'Catalyst Upcoming',
    }
    
    for pattern, normalized_value in signal_mapping.items():
        if pattern in signal_lower:
            return normalized_value
    
    # If signal is already short and general (< 30 chars, no specific numbers), keep it
    if len(signal) < 35 and not any(c.isdigit() for c in signal):
        return signal
    
    # Default: clean up and strip ALL numbers for consistent ML learning
    import re
    # Remove emojis and special chars
    cleaned = re.sub(r'[^\w\s\-\+%]', '', signal)
    # Strip ALL numbers aggressively - remove any trailing numbers/percentages/decimals
    cleaned = re.sub(r'\s*[\+\-]?\d+[\.,\d]*%?\s*$', '', cleaned)  # trailing numbers
    cleaned = re.sub(r'\s*P/?E\s*\d+.*$', '', cleaned, flags=re.IGNORECASE)  # P/E patterns
    cleaned = re.sub(r'\s*PEG\s*\d+.*$', '', cleaned, flags=re.IGNORECASE)  # PEG patterns
    cleaned = re.sub(r'\s*\d+\s*[→\->]\s*\d+.*$', '', cleaned)  # 39→13 patterns
    cleaned = re.sub(r'\s+\d*\.?\d+[Xx]\s*$', '', cleaned)  # 2.5x patterns
    cleaned = re.sub(r'\s+[Xx]\d*\.?\d+\s*$', '', cleaned)  # x2.5 patterns
    cleaned = re.sub(r'\s+\d+\s*$', '', cleaned)  # any remaining trailing numbers
    cleaned = cleaned.strip()[:40]
    return cleaned.title() if cleaned else signal[:40]


class MLScorer:
    """
    Scores stocks based on learned patterns from ML Analyzer.
    Reads from ml_insights.db (created by ml_analyzer.py).
    Now includes News/Macro scoring for complete analysis.
    Does NOT modify any data - read-only scoring.
    """
    
    def __init__(self):
        self.insights_db = Path(__file__).parent / "ml_insights.db"
        self.signal_performance = {}
        self.pattern_performance = {}
        self.condition_performance = {}
        self.signal_combos = {}  # 2-signal and 3-signal combinations
        self.technical_factors = {}  # RSI, volatility, momentum patterns
        self.signal_timing = {}  # Timing predictions per signal
        
        # Initialize News/Macro scorer
        self.news_scorer = None
        try:
            from news_scorer import MacroNewsScorer
            self.news_scorer = MacroNewsScorer()
            print("✅ News/Macro scorer loaded")
        except Exception as e:
            print(f"⚠️ News scorer not available: {e}")
        
        self.load_insights()
    
    def load_insights(self):
        """Load learned insights from ML database"""
        if not self.insights_db.exists():
            return  # No ML data yet
        
        try:
            conn = sqlite3.connect(self.insights_db)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            # Load signal performance - use 1-MONTH as primary (more reliable measure of signal quality)
            # 1-week data stored separately for timing predictions ("how fast does it move?")
            c.execute('SELECT * FROM signal_performance WHERE times_seen >= 2')
            for row in c.fetchall():
                # Primary: 1-month win rate (better quality signal), fallback to 1-week
                win_rate = row['win_rate_1m'] if row['win_rate_1m'] is not None else row['win_rate_1w']
                avg_return = row['avg_return_1m'] if row['avg_return_1m'] is not None else row['avg_return_1w']
                
                self.signal_performance[row['signal_name']] = {
                    'win_rate': win_rate,
                    'avg_return': avg_return,
                    'win_rate_1w': row['win_rate_1w'],  # Keep 1w for timing/speed info
                    'times_seen': row['times_seen']
                }
            
            # Load market condition performance
            c.execute('SELECT * FROM market_condition_performance WHERE times_seen >= 3')
            for row in c.fetchall():
                key = f"{row['condition_type']}:{row['condition_value']}"
                self.condition_performance[key] = {
                    'win_rate': row['win_rate'],
                    'times_seen': row['times_seen']
                }
            
            # Load pattern performance
            c.execute('SELECT * FROM pattern_combinations WHERE times_seen >= 3')
            for row in c.fetchall():
                self.pattern_performance[row['pattern_hash']] = {
                    'description': row['pattern_description'],
                    'win_rate': row['win_rate'],
                    'confidence': row['confidence'],
                    'times_seen': row['times_seen']
                }
            
            # NEW: Load signal combinations (2-signal and 3-signal combos)
            try:
                c.execute('SELECT * FROM signal_combos WHERE times_seen >= 3')
                for row in c.fetchall():
                    self.signal_combos[row['combo_key']] = {
                        'win_rate': row['win_rate'],
                        'avg_return': row['avg_return'],
                        'times_seen': row['times_seen'],
                        'signals': [row['signal_1'], row['signal_2'], row['signal_3']]
                    }
            except:
                pass  # Table might not exist yet
            
            # Load technical factor performance (RSI, volatility, momentum patterns)
            try:
                c.execute('SELECT * FROM technical_factor_performance WHERE times_seen >= 3')
                for row in c.fetchall():
                    factor_type = row['factor_type']
                    bucket = row['factor_bucket']
                    if factor_type not in self.technical_factors:
                        self.technical_factors[factor_type] = {}
                    self.technical_factors[factor_type][bucket] = {
                        'win_rate': row['win_rate'],
                        'avg_return': row['avg_return'],
                        'times_seen': row['times_seen']
                    }
            except:
                pass  # Table might not exist yet
            
            # Load signal timing data (how long signals take to hit targets)
            try:
                c.execute('SELECT * FROM signal_timing WHERE times_analyzed >= 3')
                for row in c.fetchall():
                    self.signal_timing[row['signal_name']] = {
                        'times_analyzed': row['times_analyzed'],
                        'avg_days_to_5pct': row['avg_days_to_5pct'],
                        'avg_days_to_10pct': row['avg_days_to_10pct'],
                        'avg_days_to_peak': row['avg_days_to_peak'],
                        'pct_hit_5pct_in_7d': row['pct_hit_5pct_in_7d'],
                        'pct_hit_5pct_in_14d': row['pct_hit_5pct_in_14d'],
                        'pct_hit_10pct_in_14d': row['pct_hit_10pct_in_14d'],
                        'pct_hit_10pct_in_30d': row['pct_hit_10pct_in_30d'],
                        'avg_peak_return': row['avg_peak_return'],
                        'avg_max_drawdown': row['avg_max_drawdown'],
                        'typical_range': row['typical_range_days']
                    }
            except:
                pass  # Table might not exist yet
            
            conn.close()
        except Exception as e:
            print(f"MLScorer: Could not load insights: {e}")
    
    def has_data(self):
        """Check if we have ML data to work with"""
        return len(self.signal_performance) > 0
    
    def calculate_confidence(self, samples_used, factors_matched, total_samples_available):
        """
        Calculate confidence level based on:
        - samples_used: list of sample sizes from each matched signal/factor
        - factors_matched: how many different factors contributed to the score
        - total_samples_available: max samples in our dataset (for relative comparison)
        
        Returns: dict with level (HIGH/MEDIUM/LOW), percentage (0-100), and explanation
        """
        if not samples_used:
            return {'level': 'NONE', 'pct': 0, 'explanation': 'No ML data matched'}
        
        # Calculate average samples per factor
        avg_samples = sum(samples_used) / len(samples_used)
        total_samples = sum(samples_used)
        
        # Sample size score (0-40 points)
        # 100+ samples = full points, scales down from there
        sample_score = min(40, (avg_samples / 100) * 40)
        
        # Consistency score (0-30 points) - more factors = more reliable
        # 5+ factors = full points
        factor_score = min(30, (factors_matched / 5) * 30)
        
        # Data richness score (0-30 points) - total samples across all matches
        # 500+ total samples = full points  
        richness_score = min(30, (total_samples / 500) * 30)
        
        confidence_pct = int(sample_score + factor_score + richness_score)
        
        # Determine level
        if confidence_pct >= 70:
            level = 'HIGH'
            emoji = '🟢'
            explanation = f"Strong data support ({int(avg_samples)} avg samples, {factors_matched} factors)"
        elif confidence_pct >= 45:
            level = 'MEDIUM'
            emoji = '🟡'
            explanation = f"Moderate data support ({int(avg_samples)} avg samples, {factors_matched} factors)"
        elif confidence_pct >= 25:
            level = 'LOW'
            emoji = '🟠'
            explanation = f"Limited data ({int(avg_samples)} avg samples, {factors_matched} factors)"
        else:
            level = 'VERY LOW'
            emoji = '🔴'
            explanation = f"Insufficient data ({int(avg_samples)} avg samples)"
        
        return {
            'level': level,
            'pct': confidence_pct,
            'emoji': emoji,
            'explanation': explanation,
            'avg_samples': int(avg_samples),
            'factors_matched': factors_matched,
            'total_samples': total_samples
        }
    
    def get_timing_prediction(self, signals):
        """
        Get timing prediction based on stock's signals.
        Returns expected days to +5%, +10%, typical drawdown, etc.
        """
        if not self.signal_timing or not signals:
            return None
        
        # Aggregate timing from all matched signals
        matched_timings = []
        for signal in signals:
            normalized = normalize_signal(signal)
            normalized_lower = normalized.lower()
            
            for known_signal, timing in self.signal_timing.items():
                known_lower = known_signal.lower()
                if known_lower == normalized_lower or known_lower in normalized_lower or normalized_lower in known_lower:
                    matched_timings.append(timing)
                    break
        
        if not matched_timings:
            return None
        
        # Average the timing predictions
        avg_days_5pct = []
        avg_days_10pct = []
        avg_days_peak = []
        pct_5pct_7d = []
        pct_5pct_14d = []
        avg_drawdown = []
        avg_peak_return = []
        typical_ranges = []
        total_analyzed = 0
        
        for t in matched_timings:
            total_analyzed += t.get('times_analyzed', 0)
            if t.get('avg_days_to_5pct'):
                avg_days_5pct.append(t['avg_days_to_5pct'])
            if t.get('avg_days_to_10pct'):
                avg_days_10pct.append(t['avg_days_to_10pct'])
            if t.get('avg_days_to_peak'):
                avg_days_peak.append(t['avg_days_to_peak'])
            if t.get('pct_hit_5pct_in_7d'):
                pct_5pct_7d.append(t['pct_hit_5pct_in_7d'])
            if t.get('pct_hit_5pct_in_14d'):
                pct_5pct_14d.append(t['pct_hit_5pct_in_14d'])
            if t.get('avg_max_drawdown'):
                avg_drawdown.append(t['avg_max_drawdown'])
            if t.get('avg_peak_return'):
                avg_peak_return.append(t['avg_peak_return'])
            if t.get('typical_range'):
                typical_ranges.append(t['typical_range'])
        
        # Calculate averages
        result = {
            'signals_matched': len(matched_timings),
            'total_analyzed': total_analyzed
        }
        
        if avg_days_5pct:
            days_5 = sum(avg_days_5pct) / len(avg_days_5pct)
            result['expected_days_to_5pct'] = round(days_5, 1)
            if days_5 <= 5:
                result['speed_rating'] = '🚀 FAST'
            elif days_5 <= 10:
                result['speed_rating'] = '⏱️ MODERATE'
            elif days_5 <= 20:
                result['speed_rating'] = '🐢 SLOW'
            else:
                result['speed_rating'] = '🦥 VERY SLOW'
        
        if avg_days_10pct:
            result['expected_days_to_10pct'] = round(sum(avg_days_10pct) / len(avg_days_10pct), 1)
        
        if avg_days_peak:
            result['expected_days_to_peak'] = round(sum(avg_days_peak) / len(avg_days_peak), 1)
        
        if pct_5pct_7d:
            result['chance_5pct_in_7d'] = round(sum(pct_5pct_7d) / len(pct_5pct_7d), 1)
        
        if pct_5pct_14d:
            result['chance_5pct_in_14d'] = round(sum(pct_5pct_14d) / len(pct_5pct_14d), 1)
        
        if avg_drawdown:
            result['expected_max_drawdown'] = round(sum(avg_drawdown) / len(avg_drawdown), 1)
        
        if avg_peak_return:
            result['expected_peak_return'] = round(sum(avg_peak_return) / len(avg_peak_return), 1)
        
        # Most common typical range
        if typical_ranges:
            from collections import Counter
            result['typical_range'] = Counter(typical_ranges).most_common(1)[0][0]
        
        return result

    def score_stock(self, ticker, signals, sector=None, market_cap=None, market_trend=None,
                    rsi=None, volatility=None, momentum_score=None, technical_score=None,
                    volume_ratio=None, price_change_1w=None, industry=None):
        """
        Score a stock based on its signals, conditions, and technical factors.
        Returns: {'ml_score': 0-100, 'reasons': [], 'warnings': [], 'confidence': {...}}
        """
        if not self.has_data():
            return None  # No ML data yet
        
        score = 50  # Start neutral
        reasons = []
        warnings = []
        boosts = []
        penalties = []
        
        # Track samples and factors for confidence calculation
        samples_used = []
        factors_matched = 0
        
        # Score each signal - NORMALIZE before matching
        for signal in signals:
            # Normalize the signal to match how ML learned it
            normalized = normalize_signal(signal)
            normalized_lower = normalized.lower()
            
            # Try to find matching signal in our learned data
            for known_signal, perf in self.signal_performance.items():
                known_lower = known_signal.lower()
                if known_lower == normalized_lower or known_lower in normalized_lower or normalized_lower in known_lower:
                    win_rate = perf.get('win_rate')
                    times_seen = perf.get('times_seen', 0)
                    if win_rate is not None:
                        # Track for confidence
                        samples_used.append(times_seen)
                        factors_matched += 1
                        
                        # Check average return too for better decisions
                        avg_ret = perf.get('avg_return', 0) or 0
                        
                        # 1-week speed bonus: if signal also has strong 1w rate, extra credit
                        wr_1w = perf.get('win_rate_1w')
                        speed_bonus = 0
                        if wr_1w and wr_1w >= 50:
                            speed_bonus = 2  # Fast mover bonus
                        
                        if win_rate >= 65:
                            # Strong signal - big boost
                            boost = min(12, (win_rate - 50) / 2) + speed_bonus
                            score += boost
                            boosts.append(f"{signal}: {win_rate:.0f}% win rate (n={times_seen})")
                        elif win_rate >= 60:
                            # Good signal - moderate boost  
                            boost = min(8, (win_rate - 50) / 2) + speed_bonus
                            score += boost
                            boosts.append(f"{signal}: {win_rate:.0f}% win rate (n={times_seen})")
                        elif win_rate >= 55:
                            # Decent signal - small boost
                            score += 3 + speed_bonus
                            boosts.append(f"{signal}: {win_rate:.0f}% win rate (n={times_seen})")
                        elif win_rate >= 48:
                            # Neutral signal - slight penalty (was massive before)
                            score -= 2
                            penalties.append(f"{signal}: {win_rate:.0f}% win rate (n={times_seen})")
                        elif win_rate >= 40:
                            # Weak signal - moderate penalty (capped)
                            score -= 5
                            penalties.append(f"{signal}: only {win_rate:.0f}% win rate (n={times_seen})")
                        else:
                            # Very weak signal - stronger penalty but still capped
                            score -= 8
                            penalties.append(f"{signal}: only {win_rate:.0f}% win rate (n={times_seen})")
                    break
        
        # Score sector
        if sector:
            sector_key = f"sector:{sector}"
            if sector_key in self.condition_performance:
                cond = self.condition_performance[sector_key]
                wr = cond.get('win_rate')
                times_seen = cond.get('times_seen', 0)
                if wr:
                    samples_used.append(times_seen)
                    factors_matched += 1
                    if wr >= 55:
                        score += 5
                        boosts.append(f"{sector} sector: {wr:.0f}% historical (n={times_seen})")
                    elif wr < 45:
                        score -= 5
                        penalties.append(f"{sector} sector: only {wr:.0f}% (n={times_seen})")
        
        # Score market cap
        if market_cap:
            cap_key = f"market_cap:{market_cap}"
            if cap_key in self.condition_performance:
                cond = self.condition_performance[cap_key]
                wr = cond.get('win_rate')
                times_seen = cond.get('times_seen', 0)
                if wr:
                    samples_used.append(times_seen)
                    factors_matched += 1
                    if wr >= 55:
                        score += 3
                        boosts.append(f"{market_cap} cap stocks: {wr:.0f}% (n={times_seen})")
        
        # Score market trend
        if market_trend:
            trend_key = f"market_trend:{market_trend}"
            if trend_key in self.condition_performance:
                cond = self.condition_performance[trend_key]
                wr = cond.get('win_rate')
                times_seen = cond.get('times_seen', 0)
                if wr:
                    samples_used.append(times_seen)
                    factors_matched += 1
                    if wr >= 55:
                        score += 5
                        boosts.append(f"{market_trend} market favors picks ({wr:.0f}%, n={times_seen})")
                    elif wr < 45:
                        score -= 5
                        penalties.append(f"{market_trend} market hurts your picks ({wr:.0f}%)")
        
        # NEW: Check for learned signal COMBINATIONS (2-signal and 3-signal combos)
        if signals and len(signals) >= 2 and self.signal_combos:
            from itertools import combinations
            
            # Normalize all signals for matching
            normalized_signals = [normalize_signal(s) for s in signals]
            normalized_signals = sorted(set(normalized_signals))  # Dedupe and sort
            
            best_combo_match = None
            best_combo_wr = 0
            worst_combo_match = None
            worst_combo_wr = 100
            
            # Check 2-signal combinations
            for combo in combinations(normalized_signals[:6], 2):
                combo_key = " + ".join(sorted(combo))
                if combo_key in self.signal_combos:
                    combo_data = self.signal_combos[combo_key]
                    wr = combo_data['win_rate']
                    if wr and wr > best_combo_wr:
                        best_combo_wr = wr
                        best_combo_match = (combo_key, combo_data)
                    if wr and wr < worst_combo_wr:
                        worst_combo_wr = wr
                        worst_combo_match = (combo_key, combo_data)
            
            # Check 3-signal combinations (stronger signal)
            if len(normalized_signals) >= 3:
                for combo in combinations(normalized_signals[:5], 3):
                    combo_key = " + ".join(sorted(combo))
                    if combo_key in self.signal_combos:
                        combo_data = self.signal_combos[combo_key]
                        wr = combo_data['win_rate']
                        if wr and wr > best_combo_wr:
                            best_combo_wr = wr
                            best_combo_match = (combo_key, combo_data)
                        if wr and wr < worst_combo_wr:
                            worst_combo_wr = wr
                            worst_combo_match = (combo_key, combo_data)
            
            # Apply combo bonuses/penalties
            if best_combo_match and best_combo_wr >= 60:
                combo_key, combo_data = best_combo_match
                times_seen = combo_data.get('times_seen', 0)
                samples_used.append(times_seen)
                factors_matched += 1
                bonus = min(15, (best_combo_wr - 50) / 2)
                score += bonus
                boosts.append(f"🔗 Winning combo: {combo_key} = {best_combo_wr:.0f}% (n={times_seen})")
            
            if worst_combo_match and worst_combo_wr < 40:
                combo_key, combo_data = worst_combo_match
                times_seen = combo_data.get('times_seen', 0)
                samples_used.append(times_seen)
                factors_matched += 1
                penalty = min(10, (50 - worst_combo_wr) / 2)
                score -= penalty
                penalties.append(f"🔗 Risky combo: {combo_key} = {worst_combo_wr:.0f}% (n={times_seen})")
        
        # Check for known patterns
        if signals and market_trend:
            pattern_key = f"{signals[0]}|{market_trend}"
            if pattern_key in self.pattern_performance:
                p = self.pattern_performance[pattern_key]
                if p['win_rate'] >= 65:
                    score += 10
                    boosts.append(f"💎 Pattern match: \"{p['description']}\" = {p['win_rate']:.0f}% win rate")
        
        # Score technical factors (RSI, volatility, momentum, etc.)
        if self.technical_factors:
            # RSI scoring
            if rsi is not None and 'rsi' in self.technical_factors:
                if rsi < 30:
                    bucket = 'OVERSOLD (<30)'
                elif rsi < 40:
                    bucket = 'LOW (30-40)'
                elif rsi < 60:
                    bucket = 'NEUTRAL (40-60)'
                elif rsi < 70:
                    bucket = 'HIGH (60-70)'
                else:
                    bucket = 'OVERBOUGHT (>70)'
                
                if bucket in self.technical_factors['rsi']:
                    tf = self.technical_factors['rsi'][bucket]
                    wr = tf['win_rate']
                    if wr >= 60:
                        score += 3
                        boosts.append(f"📊 RSI {bucket}: {wr:.0f}% win rate")
                    elif wr < 40:
                        score -= 3
                        penalties.append(f"📊 RSI {bucket}: only {wr:.0f}% win rate")
            
            # Volatility scoring
            if volatility is not None and 'volatility' in self.technical_factors:
                if volatility < 20:
                    bucket = 'VERY_LOW (<20%)'
                elif volatility < 35:
                    bucket = 'LOW (20-35%)'
                elif volatility < 50:
                    bucket = 'MEDIUM (35-50%)'
                elif volatility < 70:
                    bucket = 'HIGH (50-70%)'
                else:
                    bucket = 'VERY_HIGH (>70%)'
                
                if bucket in self.technical_factors['volatility']:
                    tf = self.technical_factors['volatility'][bucket]
                    wr = tf['win_rate']
                    if wr >= 60:
                        score += 3
                        boosts.append(f"📈 Volatility {bucket}: {wr:.0f}% win rate")
                    elif wr < 40:
                        score -= 3
                        penalties.append(f"📈 Volatility {bucket}: only {wr:.0f}% win rate")
            
            # Momentum score
            if momentum_score is not None and 'momentum_score' in self.technical_factors:
                if momentum_score < 40:
                    bucket = 'WEAK (<40)'
                elif momentum_score < 55:
                    bucket = 'NEUTRAL (40-55)'
                elif momentum_score < 70:
                    bucket = 'GOOD (55-70)'
                else:
                    bucket = 'STRONG (>70)'
                
                if bucket in self.technical_factors['momentum_score']:
                    tf = self.technical_factors['momentum_score'][bucket]
                    wr = tf['win_rate']
                    if wr >= 60:
                        score += 3
                        boosts.append(f"🚀 Momentum {bucket}: {wr:.0f}% win rate")
                    elif wr < 40:
                        score -= 3
                        penalties.append(f"🚀 Momentum {bucket}: only {wr:.0f}% win rate")
            
            # Volume ratio
            if volume_ratio is not None and 'volume_ratio' in self.technical_factors:
                if volume_ratio < 0.5:
                    bucket = 'VERY_LOW (<0.5x)'
                elif volume_ratio < 1.0:
                    bucket = 'BELOW_AVG (0.5-1x)'
                elif volume_ratio < 1.5:
                    bucket = 'NORMAL (1-1.5x)'
                elif volume_ratio < 2.5:
                    bucket = 'ELEVATED (1.5-2.5x)'
                else:
                    bucket = 'HIGH (>2.5x)'
                
                if bucket in self.technical_factors['volume_ratio']:
                    tf = self.technical_factors['volume_ratio'][bucket]
                    wr = tf['win_rate']
                    times_seen = tf.get('times_seen', 0)
                    samples_used.append(times_seen)
                    factors_matched += 1
                    if wr >= 60:
                        score += 2
                        boosts.append(f"📊 Volume {bucket}: {wr:.0f}% (n={times_seen})")
                    elif wr < 40:
                        score -= 2
                        penalties.append(f"📊 Volume {bucket}: only {wr:.0f}% (n={times_seen})")
            
            # Industry scoring (if we have data)
            if industry and 'industry' in self.technical_factors:
                if industry in self.technical_factors['industry']:
                    tf = self.technical_factors['industry'][industry]
                    wr = tf['win_rate']
                    times_seen = tf.get('times_seen', 0)
                    samples_used.append(times_seen)
                    factors_matched += 1
                    if wr >= 60:
                        score += 3
                        boosts.append(f"🏭 {industry}: {wr:.0f}% (n={times_seen})")
                    elif wr < 40:
                        score -= 3
                        penalties.append(f"🏭 {industry}: only {wr:.0f}% (n={times_seen})")
        
        # Clamp score
        score = max(0, min(100, score))
        
        # Build reasons/warnings
        for b in boosts:
            reasons.append(f"✅ {b}")
        for p in penalties:
            warnings.append(f"⚠️ {p}")
        
        # Calculate confidence based on sample sizes and factors
        max_samples = max(self.signal_performance.values(), key=lambda x: x.get('times_seen', 0)).get('times_seen', 1) if self.signal_performance else 1
        confidence = self.calculate_confidence(samples_used, factors_matched, max_samples)
        
        # Get timing prediction for these signals
        timing = self.get_timing_prediction(signals)
        
        # ═══════════════════════════════════════════════════════════════
        # NEWS/MACRO SCORE - Separate score for macro environment
        # ═══════════════════════════════════════════════════════════════
        news_score_data = None
        stock_news_data = None
        if self.news_scorer:
            try:
                # Macro environment scoring (Fed, market sentiment, sector news)
                news_score_data = self.news_scorer.score_stock(
                    ticker=ticker,
                    sector=sector,
                    industry=industry
                )
                # Add macro news reasons/warnings
                for r in news_score_data.get('reasons', []):
                    reasons.append(f"📰 {r}")
                for w in news_score_data.get('warnings', []):
                    warnings.append(f"📰 {w}")
            except Exception as e:
                pass  # News scoring is optional
            
            try:
                # Stock-specific news scoring (company headlines)
                stock_news_data = self.news_scorer.get_stock_news_score(ticker)
                if stock_news_data and stock_news_data.get('news_count', 0) > 0:
                    # Add stock-specific news details
                    sentiment = stock_news_data.get('recent_sentiment', 'neutral')
                    pos = stock_news_data.get('positive_count', 0)
                    neg = stock_news_data.get('negative_count', 0)
                    
                    if sentiment == 'bullish':
                        reasons.append(f"📈 {pos} positive news headlines for {ticker}")
                    elif sentiment == 'bearish':
                        warnings.append(f"📉 {neg} negative news headlines for {ticker}")
                    
                    # Add any learned details
                    for detail in stock_news_data.get('details', []):
                        if '✅' in detail or 'positive' in detail.lower():
                            reasons.append(f"📊 {detail}")
                        elif '⚠' in detail or 'negative' in detail.lower():
                            warnings.append(f"📊 {detail}")
            except Exception as e:
                pass  # Stock news is optional
        
        return {
            'ml_score': score,
            'news_score': news_score_data.get('news_score') if news_score_data else None,
            'stock_news_score': stock_news_data.get('score') if stock_news_data else None,
            'combined_score': self._calculate_combined_score(score, news_score_data, stock_news_data),
            'macro_environment': news_score_data.get('environment') if news_score_data else None,
            'stock_news_sentiment': stock_news_data.get('recent_sentiment') if stock_news_data else None,
            'reasons': reasons,
            'warnings': warnings,
            'confidence': confidence,
            'timing': timing
        }
    
    def _calculate_combined_score(self, ml_score, news_data, stock_news_data=None):
        """
        Calculate combined score from ML, Macro News, and Stock-Specific News scores.
        ML Score weighted 60%, Macro News 25%, Stock News 15%
        """
        if not news_data or news_data.get('news_score') is None:
            if stock_news_data and stock_news_data.get('score'):
                # Only stock news available
                combined = (ml_score * 0.85) + (stock_news_data['score'] * 0.15)
                return int(combined)
            return ml_score
        
        macro_score = news_data['news_score']
        
        if stock_news_data and stock_news_data.get('score'):
            # All three scores available
            stock_score = stock_news_data['score']
            combined = (ml_score * 0.60) + (macro_score * 0.25) + (stock_score * 0.15)
        else:
            # Only ML and macro
            combined = (ml_score * 0.70) + (macro_score * 0.30)
        
        return int(combined)
    
    def get_top_picks(self, stocks, market_context=None):
        """
        From a list of scanned stocks, return ML-ranked picks.
        stocks: list of dicts with 'ticker', 'signals', 'sector', etc.
        Returns: sorted list with ML scores and explanations
        """
        if not self.has_data():
            return []
        
        market_trend = market_context.get('market_trend') if market_context else None
        
        scored = []
        for stock in stocks:
            ml_result = self.score_stock(
                ticker=stock.get('ticker'),
                signals=stock.get('signals', []),
                sector=stock.get('sector'),
                market_cap=stock.get('market_cap'),
                market_trend=market_trend,
                # Pass through technical factors if available
                rsi=stock.get('rsi'),
                volatility=stock.get('volatility'),
                momentum_score=stock.get('momentum_score'),
                technical_score=stock.get('technical_score'),
                volume_ratio=stock.get('volume_ratio') or stock.get('rel_volume'),
                price_change_1w=stock.get('price_change_1w'),
                industry=stock.get('industry')
            )
            
            if ml_result:
                stock['ml_score'] = ml_result['ml_score']
                stock['ml_reasons'] = ml_result['reasons']
                stock['ml_warnings'] = ml_result['warnings']
                stock['ml_confidence'] = ml_result['confidence']
                stock['ml_timing'] = ml_result.get('timing')
                scored.append(stock)
        
        # Sort by ML score
        scored.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
        
        return scored


class StockScout:
    def __init__(self, root=None, parent=None, standalone=True):
        # Support embedding in parent frame OR standalone window
        if parent is not None:
            # Embedded mode - use parent frame as container
            self.root = parent
            self.standalone = False
        elif root is not None:
            self.root = root
            self.standalone = standalone
        else:
            # Standalone mode - create own window
            self.root = ttkb.Window(themename="superhero")
            self.standalone = True
        
        if self.standalone:
            self.root.title("Stock Scout - Multi-Source")
            self.root.geometry("1100x750")
            try:
                self.root.configure(bg='#1e1e1e')
            except:
                pass
        
        # Data sources
        self.insider = InsiderTrading()
        self.short = ShortInterest()
        self.finviz = FinvizData()
        self.news_sentiment = NewsSentiment()  # NEW: News analyzer
        self.ml_scorer = MLScorer()  # ML-based stock scoring
        
        # Check ML data status
        ml_signals = len(self.ml_scorer.signal_performance)
        if ml_signals > 0:
            print(f"✅ ML loaded with {ml_signals} learned signals")
        else:
            print("⚠️ ML has no learned data yet")
        
        # Data
        self.watchlist = self.load_json("watchlist.json", [])
        self.results = []
        
        # Build UI
        self.build_ui()
        
    def build_ui(self):
        # ═══════════════════════════════════════════════════════════════
        # HEADER - Clean, modern styling
        # ═══════════════════════════════════════════════════════════════
        header = tk.Frame(self.root, bg='#1a1f2e')
        header.pack(fill=tk.X, padx=12, pady=8)
        
        # Left side - Title
        tk.Label(header, text="🎯 STOCK SCOUT", font=('Segoe UI', 16, 'bold'),
                bg='#1a1f2e', fg='#00d4aa').pack(side=tk.LEFT)
        
        # ML Status indicator - cleaner pill style
        ml_signals = len(self.ml_scorer.signal_performance)
        ml_combos = len(self.ml_scorer.signal_combos)
        if ml_signals > 0:
            ml_text = f"🧠 ML: {ml_signals} signals, {ml_combos} combos"
            ml_color = '#00d4aa'
        else:
            ml_text = "🧠 ML: No data"
            ml_color = '#ef4444'
        
        ml_frame = tk.Frame(header, bg='#242d3d', padx=10, pady=3)
        ml_frame.pack(side=tk.LEFT, padx=15)
        tk.Label(ml_frame, text=ml_text, font=('Segoe UI', 9),
                bg='#242d3d', fg=ml_color).pack()
        
        # Macro/News Environment indicator
        macro_text = "📰 Macro: Loading..."
        macro_color = '#64748b'
        self.macro_label = tk.Label(header, text=macro_text, font=('Segoe UI', 9),
                                   bg='#1a1f2e', fg=macro_color)
        self.macro_label.pack(side=tk.LEFT, padx=10)
        
        # Update macro status in background
        if self.ml_scorer.news_scorer:
            self.root.after(100, self._update_macro_indicator)
        
        # Right side - Status and screenshot
        self.status = tk.Label(header, text="Ready", font=('Segoe UI', 9),
                              bg='#1a1f2e', fg='#64748b')
        self.status.pack(side=tk.RIGHT)
        
        # Screenshot button - minimal style
        tk.Button(header, text="📷", command=self.take_screenshot,
                 bg='#2d3748', fg='#94a3b8', font=('Segoe UI', 9),
                 relief=tk.FLAT, cursor='hand2',
                 padx=6, pady=2).pack(side=tk.RIGHT, padx=8)
        
        # Bind keyboard shortcut for screenshot
        self.root.bind('<F12>', lambda e: self.take_screenshot())
        self.root.bind('<Control-Shift-S>', lambda e: self.take_screenshot())
        
        # ═══════════════════════════════════════════════════════════════
        # NOTEBOOK (Sub-tabs) - Cleaner styling
        # ═══════════════════════════════════════════════════════════════
        style = ttk.Style()
        style.configure('Scanner.TNotebook.Tab', font=('Segoe UI', 9, 'bold'), padding=[12, 6])
        
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        
        # Tab 0: Cover Page - Password Protected Entry
        self.cover_tab = tk.Frame(notebook, bg='#0d0d1a')
        notebook.add(self.cover_tab, text=" 🔐 ")
        self.build_cover_tab()
        
        # Tab 1: Scan
        self.scan_tab = tk.Frame(notebook, bg='#2d2d2d')
        notebook.add(self.scan_tab, text=" 🔍 Scan ")
        self.build_scan_tab()
        
        # Tab 3: Watchlist
        self.watch_tab = tk.Frame(notebook, bg='#2d2d2d')
        notebook.add(self.watch_tab, text=" ⭐ Watchlist ")
        self.build_watchlist_tab()
        
        # Tab 4: Breakouts - Deep Dive into breakout potential
        self.breakout_tab = tk.Frame(notebook, bg='#2d2d2d')
        notebook.add(self.breakout_tab, text=" 🔥 Breakouts ")
        self.build_breakout_tab()
        
        # Tab 5: Pre-Breakouts - Stocks setting up for potential breakout
        self.prebreakout_tab = tk.Frame(notebook, bg='#2d2d2d')
        notebook.add(self.prebreakout_tab, text=" 🎯 Pre-Breakout ")
        self.build_prebreakout_tab()
        
        # Tab 6: Discover - Find new stocks
        self.discover_tab = tk.Frame(notebook, bg='#2d2d2d')
        notebook.add(self.discover_tab, text=" 🔎 Discover ")
        self.build_discover_tab()
        
        # Tab 7: Portfolio - Track actual positions
        self.portfolio_tab = tk.Frame(notebook, bg='#2d2d2d')
        notebook.add(self.portfolio_tab, text=" 💰 Portfolio ")
        self.build_portfolio_tab()
        
        # Tab 8: Help - How scoring works
        self.help_tab = tk.Frame(notebook, bg='#2d2d2d')
        notebook.add(self.help_tab, text=" 📖 How It Works ")
        self.build_help_tab()
        
        # Tab 9: Stock Education - Learn about stocks
        self.education_tab = tk.Frame(notebook, bg='#1a1a2e')
        notebook.add(self.education_tab, text=" 📚 Stock Education ")
        self.build_education_tab()
        
        # Tab 10: Macro Snapshots - Daily market context
        self.macro_tab = tk.Frame(notebook, bg='#1a1a2e')
        notebook.add(self.macro_tab, text=" 🌍 Macro ")
        self.build_macro_tab()
        
        # Store notebook reference for password lock
        self.notebook = notebook
        self.app_locked = True  # Start locked - must enter password
        
        # Bind tab change event for password lock
        notebook.bind('<<NotebookTabChanged>>', self.on_tab_change)
    
    def build_cover_tab(self):
        """Cover page with password protection - guards all access to the app"""
        import random
        
        # Quotes provided by user for personal use
        self.dune_quotes = [
            ("The truth always carries the ambiguity of the words used to express it.",
             "— Frank Herbert, God Emperor of Dune"),
            ("This wise man observed that wealth is a tool of freedom. But the pursuit of wealth is the way to slavery.",
             "— Frank Herbert, God Emperor of Dune"),
            ("It is difficult to live in the present, pointless to live in the future and impossible to live in the past.",
             "— Frank Herbert, God Emperor of Dune"),
            ("When I need to identify rebels, I look for men with principles.",
             "— Frank Herbert, God Emperor of Dune"),
            ("Most men go through life unchallenged, except at the final moment.",
             "— Frank Herbert, God Emperor of Dune"),
            ("Caution is the path to mediocrity. Gliding, passionless mediocrity is all that most people think they can achieve.",
             "— Frank Herbert, God Emperor of Dune"),
            ("Enemies strengthen you. Allies weaken.",
             "— Frank Herbert, God Emperor of Dune"),
        ]
        
        # Dark desert background
        self.cover_tab.configure(bg='#0d0d1a')
        
        # Center container
        center = tk.Frame(self.cover_tab, bg='#0d0d1a')
        center.place(relx=0.5, rely=0.45, anchor=tk.CENTER)
        
        # Title
        tk.Label(center, text="☀️", font=('Arial', 48),
                bg='#0d0d1a', fg='#d4a84b').pack(pady=(0, 20))
        
        # Pick random quote
        quote_text, quote_attr = random.choice(self.dune_quotes)
        
        # Quote display
        self.cover_quote = tk.Label(center, text=f'"{quote_text}"',
                                    font=('Georgia', 14, 'italic'),
                                    bg='#0d0d1a', fg='#c9a227',
                                    wraplength=600, justify=tk.CENTER)
        self.cover_quote.pack(pady=20)
        
        # Attribution
        self.cover_attr = tk.Label(center, text=quote_attr,
                                   font=('Georgia', 11),
                                   bg='#0d0d1a', fg='#8b7355')
        self.cover_attr.pack(pady=(0, 40))
        
        # Decorative line
        tk.Label(center, text="━" * 40, font=('Arial', 10),
                bg='#0d0d1a', fg='#3d3d5a').pack(pady=10)
        
        # Mystical message
        tk.Label(center, text="🔮 Speak friend, and enter... 🔮",
                font=('Arial', 14, 'italic'), bg='#0d0d1a', fg='#a66cff').pack(pady=10)
        
        # Response message - ABOVE the input
        self.password_msg = tk.Label(center, text="", font=('Arial', 12, 'bold'),
                                   bg='#0d0d1a', fg='#ff6b6b', width=50)
        self.password_msg.pack(pady=5)
        
        # Password entry
        self.password_entry = tk.Entry(center, font=('Arial', 14), width=20,
                                     bg='#2d2d4a', fg='white', justify=tk.CENTER,
                                     insertbackground='white', show='•')
        self.password_entry.pack(pady=10)
        self.password_entry.bind('<Return>', self.check_cover_password)
        
        # Submit button
        self.password_btn = tk.Button(center, text="⟡  Enter the Golden Path  ⟡",
                                    command=self.check_cover_password,
                                    font=('Georgia', 12),
                                    bg='#1a1a2e', fg='#d4a84b',
                                    activebackground='#2d2d4a', activeforeground='#ffd700',
                                    relief=tk.FLAT, padx=30, pady=10,
                                    cursor='hand2')
        self.password_btn.pack(pady=20)
        
        # Focus on entry when tab loads
        self.root.after(100, lambda: self.password_entry.focus_set())
    
    def check_cover_password(self, event=None):
        """Check if the password is correct on the cover page"""
        password = self.password_entry.get().strip().lower()
        
        if password == "gandalf":
            self.app_locked = False
            self.password_msg.config(text="✨ Welcome, friend! You may pass! ✨", fg='#00ff88')
            self.password_entry.delete(0, tk.END)
            # Go to Scan tab after a moment (index 1 since cover is 0)
            self.root.after(1000, lambda: self.notebook.select(1))
        elif password == "":
            self.password_msg.config(text="Speak, friend!", fg='#ffd93d')
        elif password in ["frodo", "bilbo", "hobbit"]:
            self.password_msg.config(text="🧝 A hobbit! But not the password...", fg='#ffd93d')
        elif password in ["sauron", "mordor", "ring"]:
            self.password_msg.config(text="🔥 DARKNESS! Begone! 🔥", fg='#ff0000')
        elif password == "mellon":
            self.password_msg.config(text="🚪 That's for doors, not friends!", fg='#4ecdc4')
        elif password in ["aragorn", "strider"]:
            self.password_msg.config(text="👑 A king, but not a wizard!", fg='#ffd700')
        elif password in ["legolas", "elf"]:
            self.password_msg.config(text="🏹 Your elven eyes deceive you!", fg='#90EE90')
        elif password in ["gimli", "dwarf"]:
            self.password_msg.config(text="⛏️ AND MY AXE! ...but wrong answer", fg='#cd853f')
        elif password in ["saruman", "white"]:
            self.password_msg.config(text="🤍 The WRONG wizard! Try the grey one!", fg='#ffffff')
        elif password in ["radagast", "brown"]:
            self.password_msg.config(text="🐿️ Close! But he talks to animals...", fg='#8b4513')
        elif password == "balrog":
            self.password_msg.config(text="🔥 FLAME OF UDÛN! ...still wrong tho", fg='#ff4500')
        elif password in ["gollum", "smeagol", "precious"]:
            self.password_msg.config(text="💍 Nasty little hobbitses! Wrong!", fg='#9932cc')
        elif password == "boromir":
            self.password_msg.config(text="🛡️ One does not simply guess passwords", fg='#c0c0c0')
        elif password in ["samwise", "sam"]:
            self.password_msg.config(text="🥔 PO-TAY-TOES! But not the answer", fg='#daa520')
        elif password == "elrond":
            self.password_msg.config(text="🧝‍♂️ Lord of Rivendell, not of passwords", fg='#4169e1')
        elif password in ["stonks", "stocks", "money"]:
            self.password_msg.config(text="📈 SIR this is a WIZARD quiz!", fg='#00ff88')
        elif password in ["password", "123456", "admin"]:
            self.password_msg.config(text="🤦 Really? REALLY?!", fg='#ff69b4')
        elif password == "please":
            self.password_msg.config(text="✨ Polite! But still no.", fg='#ffc0cb')
        elif password in ["help", "hint"]:
            self.password_msg.config(text="💡 Grey wizard... big beard... fireworks...", fg='#00d4ff')
        elif password == "wizard":
            self.password_msg.config(text="🧙 Yes I am! But WHICH one?", fg='#a66cff')
        elif password in ["grey", "gray"]:
            self.password_msg.config(text="🌫️ A COLOR, not a name!", fg='#808080')
        elif password == "mithrandir":
            self.password_msg.config(text="🌟 Ah, the Elvish name! But try English...", fg='#e6e6fa')
        elif password in ["ian", "mckellen"]:
            self.password_msg.config(text="🎬 The actor! But try the character!", fg='#ff1493')
        else:
            self.password_msg.config(text="❌ Wrong! Try again...", fg='#ff6b6b')
    
    def on_tab_change(self, event):
        """Handle tab changes - lock user until password entered on cover page"""
        current_tab = self.notebook.index(self.notebook.select())
        cover_tab_index = self.notebook.index(self.cover_tab)
        
        # If app is locked, only allow cover tab (password screen)
        if self.app_locked:
            if current_tab != cover_tab_index:
                self.notebook.select(self.cover_tab)
                self.password_msg.config(text="🔥 YOU SHALL NOT PASS! 🔥", fg='#ff6b6b')
                self.password_entry.focus_set()
            return
    
    def build_scan_tab(self):
        # ═══════════════════════════════════════════════════════════════
        # LEFT PANEL - Controls (cleaner styling)
        # ═══════════════════════════════════════════════════════════════
        left = tk.Frame(self.scan_tab, bg='#1a1f2e', width=240)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=8)
        left.pack_propagate(False)
        
        # Section header
        tk.Label(left, text="SCAN STOCKS", font=('Segoe UI', 11, 'bold'),
                bg='#1a1f2e', fg='#f1f5f9').pack(pady=(0,12))
        
        # Ticker input
        tk.Label(left, text="Enter Tickers (comma separated):", 
                bg='#1a1f2e', fg='#94a3b8', font=('Segoe UI', 9)).pack(anchor=tk.W)
        
        self.ticker_input = tk.Text(left, height=5, width=25, 
                                    bg='#242d3d', fg='#f1f5f9',
                                    insertbackground='#00d4aa',
                                    relief=tk.FLAT, padx=8, pady=6,
                                    font=('Consolas', 9))
        self.ticker_input.pack(pady=6, fill=tk.X, padx=2)
        self.ticker_input.insert('1.0', 'SOFI, HOOD, PLTR, COIN, AFRM')
        
        # Initialize Stock Universe for dynamic lists
        try:
            from stock_universe import StockUniverse
            self.stock_universe = StockUniverse()
            has_universe = True
        except Exception as e:
            print(f"StockUniverse not available: {e}")
            self.stock_universe = None
            has_universe = False
        
        # Quick lists - Dynamic with rotation
        tk.Label(left, text="🔄 Dynamic Lists (rotates):", bg='#1a1f2e', fg='#64748b',
                font=('Segoe UI', 9)).pack(anchor=tk.W, pady=(10,5))
        
        # Dynamic preset categories
        dynamic_presets = [
            ("🖥️ Tech Stocks", "tech"),
            ("📉 Small Caps", "small_cap"),
            ("💊 Biotech", "biotech"),
            ("🎰 Meme Stocks", "meme"),
            ("💰 Penny Stocks", "penny"),
            ("🏢 Mid Caps", "mid_cap"),
        ]
        
        # Create a 2-column grid for preset buttons
        preset_frame = tk.Frame(left, bg='#1a1f2e')
        preset_frame.pack(fill=tk.X, pady=2)
        
        for i, (name, category) in enumerate(dynamic_presets):
            row = i // 2
            col = i % 2
            btn = tk.Button(preset_frame, text=name, 
                           command=lambda c=category, n=name: self.load_dynamic_list(c, n),
                           bg='#242d3d', fg='#94a3b8', 
                           activebackground='#374151', activeforeground='#f1f5f9',
                           width=12, font=('Segoe UI', 8),
                           relief=tk.FLAT, cursor='hand2')
            btn.grid(row=row, column=col, padx=2, pady=2, sticky='ew')
        
        preset_frame.columnconfigure(0, weight=1)
        preset_frame.columnconfigure(1, weight=1)
        
        # Separator
        tk.Frame(left, bg='#374151', height=1).pack(fill=tk.X, pady=10)
        
        # Discover button
        tk.Button(left, text="🔍 DISCOVER STOCKS", command=self.discover_stocks,
                 bg='#f59e0b', fg='#0f1419', font=('Segoe UI', 9, 'bold'),
                 activebackground='#fbbf24', activeforeground='#0f1419',
                 relief=tk.FLAT, cursor='hand2',
                 height=1).pack(pady=4, fill=tk.X, padx=2)
        
        # ─── FILTERS SECTION ───
        tk.Frame(left, bg='#374151', height=1).pack(fill=tk.X, pady=8)
        tk.Label(left, text="FILTERS", bg='#1a1f2e', fg='#64748b',
                font=('Segoe UI', 9, 'bold')).pack(anchor=tk.W)
        
        # Earnings filter checkbox
        self.filter_earnings_var = tk.BooleanVar(value=True)
        earnings_filter = tk.Checkbutton(left, text="⚡ Skip earnings <3 days",
                                        variable=self.filter_earnings_var,
                                        bg='#1a1f2e', fg='#f59e0b', 
                                        selectcolor='#242d3d',
                                        activebackground='#1a1f2e',
                                        font=('Segoe UI', 9))
        earnings_filter.pack(anchor=tk.W, pady=2)
        
        # ML filter with adjustable threshold
        ml_frame = tk.Frame(left, bg='#1a1f2e')
        ml_frame.pack(fill=tk.X, pady=2)
        
        self.filter_ml_var = tk.BooleanVar(value=False)  # OFF by default
        ml_filter = tk.Checkbutton(ml_frame, text="🧠 ML Score ≥",
                                   variable=self.filter_ml_var,
                                   bg='#1a1f2e', fg='#00d4aa', 
                                   selectcolor='#242d3d',
                                   activebackground='#1a1f2e',
                                   font=('Segoe UI', 9))
        ml_filter.pack(side=tk.LEFT)
        
        self.ml_threshold_var = tk.StringVar(value="50")
        ml_threshold = ttk.Combobox(ml_frame, textvariable=self.ml_threshold_var,
                                     values=["40", "50", "60", "70"], 
                                     width=4, state="readonly")
        ml_threshold.pack(side=tk.LEFT, padx=3)
        
        # Scan button - Primary action
        tk.Button(left, text="🚀 SCAN NOW", command=self.run_scan,
                 bg='#00d4aa', fg='#0f1419', font=('Segoe UI', 11, 'bold'),
                 activebackground='#00f5c4', activeforeground='#0f1419',
                 relief=tk.FLAT, cursor='hand2',
                 height=2).pack(pady=12, fill=tk.X, padx=2)
        
        # ═══════════════════════════════════════════════════════════════
        # RIGHT PANEL - Results
        # ═══════════════════════════════════════════════════════════════
        right = tk.Frame(self.scan_tab, bg='#1a1f2e')
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        tk.Label(right, text="RESULTS", font=('Segoe UI', 11, 'bold'),
                bg='#1a1f2e', fg='#f1f5f9').pack(anchor=tk.W)
        
        # Results list with catalyst and earnings columns
        columns = ('ticker', 'price', 'catalyst', 'earnings', 'ml_score', 'risk', 'verdict')
        self.results_tree = ttk.Treeview(right, columns=columns, show='headings', height=15)
        
        self.results_tree.heading('ticker', text='Ticker')
        self.results_tree.heading('price', text='Price')
        self.results_tree.heading('catalyst', text='🎯 Catalyst')
        self.results_tree.heading('earnings', text='📅 Earnings')
        self.results_tree.heading('ml_score', text='ML')
        self.results_tree.heading('risk', text='Risk')
        self.results_tree.heading('verdict', text='Verdict')
        
        self.results_tree.column('ticker', width=55)
        self.results_tree.column('price', width=55)
        self.results_tree.column('catalyst', width=110)
        self.results_tree.column('earnings', width=75)
        self.results_tree.column('ml_score', width=40)
        self.results_tree.column('risk', width=55)
        self.results_tree.column('verdict', width=100)
        
        self.results_tree.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Bind double-click to add to watchlist
        self.results_tree.bind('<Double-1>', self.add_result_to_watchlist)
        
        # Action buttons row for scan results
        scan_actions = tk.Frame(right, bg='#1a1f2e')
        scan_actions.pack(fill=tk.X, pady=5)
        
        tk.Button(scan_actions, text="🧠 ML Top Picks", 
                 command=self.show_ml_top_picks,
                 bg='#00d4aa', fg='#0f1419', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2',
                 padx=15).pack(side=tk.LEFT, padx=4)
        
        tk.Button(scan_actions, text="📊 Log Scan to Tracker", 
                 command=self.log_scan_to_tracker,
                 bg='#a66cff', fg='white', font=('Arial', 10, 'bold'),
                 padx=15).pack(side=tk.LEFT, padx=5)
        
        tk.Label(scan_actions, text="Double-click stock to add to watchlist", 
                bg='#2d2d2d', fg='#666', font=('Arial', 9)).pack(side=tk.RIGHT)
        
        # Details area
        tk.Label(right, text="DETAILS (click a stock) - Data from Yahoo + Insider + Finviz", 
                bg='#2d2d2d', fg='#888').pack(anchor=tk.W, pady=(10,5))
        
        self.details = tk.Text(right, height=12, bg='#3d3d3d', fg='white', wrap=tk.WORD)
        self.details.pack(fill=tk.X)
    
    def build_watchlist_tab(self):
        # Top controls
        top = tk.Frame(self.watch_tab, bg='#2d2d2d')
        top.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(top, text="MY WATCHLIST", font=('Arial', 14, 'bold'),
                bg='#2d2d2d', fg='white').pack(side=tk.LEFT)
        
        tk.Button(top, text="🔄 Update Prices", command=self.update_watchlist,
                 bg='#00d4ff', fg='black').pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="📝 Edit Notes", command=self.edit_watchlist_notes,
                 bg='#9b59b6', fg='white').pack(side=tk.RIGHT, padx=5)
        
        # Add ticker
        tk.Label(top, text="Add:", bg='#2d2d2d', fg='white').pack(side=tk.RIGHT)
        self.add_entry = tk.Entry(top, width=8, bg='#3d3d3d', fg='white')
        self.add_entry.pack(side=tk.RIGHT, padx=5)
        tk.Button(top, text="+", command=self.add_manual_ticker,
                 bg='#00ff88', fg='black', width=3).pack(side=tk.RIGHT)
        
        # Watchlist table - now includes source and score
        columns = ('ticker', 'source', 'verdict', 'added', 'current', 'change', 'pct', 'days', 'accuracy')
        self.watch_tree = ttk.Treeview(self.watch_tab, columns=columns, show='headings', height=12)
        
        self.watch_tree.heading('ticker', text='Ticker')
        self.watch_tree.heading('source', text='Source')
        self.watch_tree.heading('verdict', text='Our Call')
        self.watch_tree.heading('added', text='Added @')
        self.watch_tree.heading('current', text='Current')
        self.watch_tree.heading('change', text='Change')
        self.watch_tree.heading('pct', text='%')
        self.watch_tree.heading('days', text='Days')
        self.watch_tree.heading('accuracy', text='Accurate?')
        
        self.watch_tree.column('ticker', width=60)
        self.watch_tree.column('source', width=90)
        self.watch_tree.column('verdict', width=90)
        self.watch_tree.column('added', width=70)
        self.watch_tree.column('current', width=70)
        self.watch_tree.column('change', width=70)
        self.watch_tree.column('pct', width=55)
        self.watch_tree.column('days', width=45)
        self.watch_tree.column('accuracy', width=75)
        
        self.watch_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Configure color tags for gains/losses
        self.watch_tree.tag_configure('positive', background='#1a3d1a', foreground='#00ff88')  # Green
        self.watch_tree.tag_configure('negative', background='#3d1a1a', foreground='#ff6b6b')  # Red
        self.watch_tree.tag_configure('neutral', background='#2d2d2d', foreground='#ffffff')   # Default
        
        # Bind click to show timeline
        self.watch_tree.bind('<<TreeviewSelect>>', self.show_timeline)
        
        # Right-click to remove
        self.watch_tree.bind('<Button-3>', self.remove_from_watchlist)
        
        # Timeline view
        tk.Label(self.watch_tab, text="📈 PRICE TIMELINE (click a stock above)", 
                bg='#2d2d2d', fg='#888').pack(anchor=tk.W, padx=10)
        
        self.timeline_text = tk.Text(self.watch_tab, height=8, bg='#3d3d3d', fg='white', wrap=tk.WORD)
        self.timeline_text.pack(fill=tk.X, padx=10, pady=5)
        
        # Accuracy summary
        self.accuracy_label = tk.Label(self.watch_tab, text="", font=('Arial', 10),
                                       bg='#2d2d2d', fg='#00ff88')
        self.accuracy_label.pack(pady=5)
        
        # Refresh display
        self.refresh_watchlist()
    
    # ===== HELP TAB =====
    
    def build_discover_tab(self):
        """Tab for discovering new stocks - search any ticker + quick links"""
        
        # ===== TOP: TICKER SEARCH SECTION =====
        search_frame = tk.LabelFrame(self.discover_tab, text=" 🔍 SEARCH ANY TICKER ",
                                     bg='#2d2d2d', fg='#00ff88', font=('Arial', 11, 'bold'))
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Search row
        search_row = tk.Frame(search_frame, bg='#2d2d2d')
        search_row.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(search_row, text="Ticker:", bg='#2d2d2d', fg='white',
                font=('Arial', 11)).pack(side=tk.LEFT, padx=5)
        
        self.discover_ticker_entry = tk.Entry(search_row, font=('Arial', 12), width=15,
                                              bg='#3d3d3d', fg='white', insertbackground='white')
        self.discover_ticker_entry.pack(side=tk.LEFT, padx=5)
        self.discover_ticker_entry.bind('<Return>', lambda e: self.search_ticker())
        
        tk.Button(search_row, text="🔍 Search", command=self.search_ticker,
                 bg='#4CAF50', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=5)
        
        tk.Label(search_row, text="Examples: AAPL, PNG.V, BTC-USD, TSLA, AC.TO",
                bg='#2d2d2d', fg='#888', font=('Arial', 9)).pack(side=tk.LEFT, padx=20)
        
        # Search result display
        self.discover_result_frame = tk.Frame(search_frame, bg='#3d3d3d')
        self.discover_result_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.discover_result_label = tk.Label(self.discover_result_frame, 
                                              text="Enter a ticker and click Search",
                                              bg='#3d3d3d', fg='#888', font=('Arial', 11))
        self.discover_result_label.pack(side=tk.LEFT, padx=10, pady=10)
        
        # Action buttons (hidden until search)
        self.discover_action_frame = tk.Frame(self.discover_result_frame, bg='#3d3d3d')
        self.discover_action_frame.pack(side=tk.RIGHT, padx=10, pady=5)
        
        self.discover_add_watchlist_btn = tk.Button(self.discover_action_frame, 
                                                    text="⭐ Add to Watchlist",
                                                    command=self.discover_add_to_watchlist,
                                                    bg='#ff9800', fg='black', font=('Arial', 9, 'bold'))
        
        self.discover_add_scan_btn = tk.Button(self.discover_action_frame,
                                               text="🔍 Add to Scan",
                                               command=self.discover_add_to_scan,
                                               bg='#2196F3', fg='white', font=('Arial', 9, 'bold'))
        
        self.discover_full_report_btn = tk.Button(self.discover_action_frame,
                                                  text="📄 Full Report",
                                                  command=self.show_full_report,
                                                  bg='#9966ff', fg='white', font=('Arial', 9, 'bold'))
        
        # Store last search result
        self.discover_last_ticker = None
        
        # ===== BOTTOM: TWO COLUMNS =====
        bottom = tk.Frame(self.discover_tab, bg='#2d2d2d')
        bottom.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # ===== LEFT COLUMN: QUICK LINKS =====
        left_frame = tk.LabelFrame(bottom, text=" 🌐 QUICK LINKS ",
                                   bg='#2d2d2d', fg='#00d4ff', font=('Arial', 10, 'bold'))
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Screeners section
        tk.Label(left_frame, text="📊 Screeners", bg='#2d2d2d', fg='#ff9800',
                font=('Arial', 10, 'bold')).pack(anchor=tk.W, padx=10, pady=(10, 5))
        
        screeners = [
            ("Yahoo Finance Screener", "https://finance.yahoo.com/screener"),
            ("Finviz Screener", "https://finviz.com/screener.ashx"),
            ("TradingView Screener", "https://www.tradingview.com/screener/"),
            ("MarketWatch Screener", "https://www.marketwatch.com/tools/stockresearch/screener/"),
        ]
        for name, url in screeners:
            btn = tk.Button(left_frame, text=name, anchor='w',
                           command=lambda u=url: self.open_link(u),
                           bg='#3d3d3d', fg='#00d4ff', font=('Arial', 9),
                           relief=tk.FLAT, cursor='hand2')
            btn.pack(fill=tk.X, padx=10, pady=2)
        
        # Research section
        tk.Label(left_frame, text="📚 Research", bg='#2d2d2d', fg='#ff9800',
                font=('Arial', 10, 'bold')).pack(anchor=tk.W, padx=10, pady=(15, 5))
        
        research = [
            ("Seeking Alpha", "https://seekingalpha.com/"),
            ("SEC Edgar Filings", "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany"),
            ("Nasdaq Earnings Calendar", "https://www.nasdaq.com/market-activity/earnings"),
            ("IPO Calendar", "https://www.nasdaq.com/market-activity/ipos"),
        ]
        for name, url in research:
            btn = tk.Button(left_frame, text=name, anchor='w',
                           command=lambda u=url: self.open_link(u),
                           bg='#3d3d3d', fg='#00d4ff', font=('Arial', 9),
                           relief=tk.FLAT, cursor='hand2')
            btn.pack(fill=tk.X, padx=10, pady=2)
        
        # News section
        tk.Label(left_frame, text="📰 News", bg='#2d2d2d', fg='#ff9800',
                font=('Arial', 10, 'bold')).pack(anchor=tk.W, padx=10, pady=(15, 5))
        
        news = [
            ("Bloomberg Markets", "https://www.bloomberg.com/markets"),
            ("CNBC Markets", "https://www.cnbc.com/markets/"),
            ("Reuters Business", "https://www.reuters.com/business/"),
            ("Yahoo Finance News", "https://finance.yahoo.com/news/"),
        ]
        for name, url in news:
            btn = tk.Button(left_frame, text=name, anchor='w',
                           command=lambda u=url: self.open_link(u),
                           bg='#3d3d3d', fg='#00d4ff', font=('Arial', 9),
                           relief=tk.FLAT, cursor='hand2')
            btn.pack(fill=tk.X, padx=10, pady=2)
        
        # ===== RIGHT COLUMN: STOCK DIRECTORY =====
        right_frame = tk.LabelFrame(bottom, text=" 📁 STOCK DIRECTORY ",
                                    bg='#2d2d2d', fg='#9966ff', font=('Arial', 10, 'bold'))
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Category buttons container
        cat_container = tk.Frame(right_frame, bg='#2d2d2d')
        cat_container.pack(fill=tk.X, padx=5, pady=5)
        
        # By Sector
        tk.Label(cat_container, text="By Sector:", bg='#2d2d2d', fg='#888',
                font=('Arial', 9)).pack(anchor=tk.W, padx=5)
        sector_row = tk.Frame(cat_container, bg='#2d2d2d')
        sector_row.pack(fill=tk.X, padx=5, pady=2)
        
        sectors = {
            "Tech": ["AAPL", "MSFT", "GOOGL", "META", "NVDA", "AMD", "INTC", "CRM", "ORCL", "ADBE"],
            "Health": ["JNJ", "UNH", "PFE", "ABBV", "MRK", "TMO", "ABT", "LLY", "BMY", "AMGN"],
            "Finance": ["JPM", "BAC", "WFC", "GS", "MS", "C", "BLK", "SCHW", "AXP", "V"],
            "Energy": ["XOM", "CVX", "COP", "SLB", "EOG", "MPC", "PSX", "VLO", "OXY", "HAL"],
            "Consumer": ["AMZN", "TSLA", "HD", "MCD", "NKE", "SBUX", "TGT", "COST", "WMT", "LOW"],
        }
        for sector, tickers in sectors.items():
            btn = tk.Button(sector_row, text=sector, 
                           command=lambda t=tickers, s=sector: self.load_directory_stocks(t, s),
                           bg='#4a4a6a', fg='white', font=('Arial', 8))
            btn.pack(side=tk.LEFT, padx=2)
        
        # By Market Cap
        tk.Label(cat_container, text="By Market Cap:", bg='#2d2d2d', fg='#888',
                font=('Arial', 9)).pack(anchor=tk.W, padx=5, pady=(10, 0))
        cap_row = tk.Frame(cat_container, bg='#2d2d2d')
        cap_row.pack(fill=tk.X, padx=5, pady=2)
        
        caps = {
            "Mega": ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "BRK-B", "TSLA", "UNH", "JNJ"],
            "Large": ["NFLX", "ADBE", "CRM", "AMD", "INTC", "QCOM", "TXN", "AVGO", "AMAT", "MU"],
            "Mid": ["CRWD", "DDOG", "ZS", "NET", "OKTA", "MDB", "SNOW", "PLTR", "U", "PATH"],
            "Small": ["SOFI", "HOOD", "UPST", "AFRM", "IONQ", "SOUN", "DNA", "SKLZ", "WISH", "CLOV"],
            "Micro": ["MULN", "BBIG", "ATER", "PROG", "XELA", "CENN", "GFAI", "LMFA", "COSM", "IMPP"],
        }
        for cap, tickers in caps.items():
            btn = tk.Button(cap_row, text=cap,
                           command=lambda t=tickers, c=cap: self.load_directory_stocks(t, f"{c} Cap"),
                           bg='#4a4a6a', fg='white', font=('Arial', 8))
            btn.pack(side=tk.LEFT, padx=2)
        
        # Popular Lists
        tk.Label(cat_container, text="Popular Lists:", bg='#2d2d2d', fg='#888',
                font=('Arial', 9)).pack(anchor=tk.W, padx=5, pady=(10, 0))
        pop_row = tk.Frame(cat_container, bg='#2d2d2d')
        pop_row.pack(fill=tk.X, padx=5, pady=2)
        
        popular = {
            "Mag 7": ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"],
            "Meme": ["GME", "AMC", "BBBY", "BB", "NOK", "EXPR", "KOSS", "NAKD", "SNDL", "TLRY"],
            "Crypto": ["BTC-USD", "ETH-USD", "COIN", "MSTR", "RIOT", "MARA", "HUT", "BITF", "CLSK"],
            "EV": ["TSLA", "RIVN", "LCID", "NIO", "XPEV", "LI", "FSR", "GOEV", "WKHS", "NKLA"],
            "AI": ["NVDA", "AMD", "GOOGL", "MSFT", "PLTR", "AI", "PATH", "SNOW", "MDB", "DDOG"],
            "Canadian": ["RY.TO", "TD.TO", "ENB.TO", "CNR.TO", "CP.TO", "BMO.TO", "BNS.TO", "SU.TO", "TRP.TO", "PNG.V"],
        }
        for name, tickers in popular.items():
            btn = tk.Button(pop_row, text=name,
                           command=lambda t=tickers, n=name: self.load_directory_stocks(t, n),
                           bg='#4a4a6a', fg='white', font=('Arial', 8))
            btn.pack(side=tk.LEFT, padx=2)
        
        # Stock list display
        list_frame = tk.Frame(right_frame, bg='#2d2d2d')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.discover_category_label = tk.Label(list_frame, text="Select a category above",
                                                bg='#2d2d2d', fg='#888', font=('Arial', 10))
        self.discover_category_label.pack(anchor=tk.W)
        
        self.discover_listbox = tk.Listbox(list_frame, bg='#3d3d3d', fg='white',
                                           font=('Arial', 10), selectmode=tk.EXTENDED, height=10)
        self.discover_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # List action buttons
        list_btn_row = tk.Frame(list_frame, bg='#2d2d2d')
        list_btn_row.pack(fill=tk.X)
        
        tk.Button(list_btn_row, text="⭐ Add Selected to Watchlist",
                 command=self.discover_list_to_watchlist,
                 bg='#ff9800', fg='black', font=('Arial', 9)).pack(side=tk.LEFT, padx=2)
        
        tk.Button(list_btn_row, text="🔍 Add Selected to Scan",
                 command=self.discover_list_to_scan,
                 bg='#2196F3', fg='white', font=('Arial', 9)).pack(side=tk.LEFT, padx=2)
    
    def search_ticker(self):
        """Search for any ticker using Yahoo Finance"""
        ticker = self.discover_ticker_entry.get().strip().upper()
        if not ticker:
            self.discover_result_label.config(text="Please enter a ticker", fg='#ff6b6b')
            return
        
        self.discover_result_label.config(text=f"Searching {ticker}...", fg='#888')
        self.discover_tab.update()
        
        def do_search():
            try:
                stock = yf_limiter.get_ticker(ticker)
                info = stock.info
                
                # Check if valid
                name = info.get('shortName') or info.get('longName')
                price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
                exchange = info.get('exchange', 'Unknown')
                currency = info.get('currency', 'USD')
                market_cap = info.get('marketCap', 0)
                
                if not name and not price:
                    self.root.after(0, lambda: self.discover_result_label.config(
                        text=f"❌ '{ticker}' not found. Check the symbol.", fg='#ff6b6b'))
                    self.discover_last_ticker = None
                    return
                
                # Format market cap
                if market_cap:
                    if market_cap >= 1e12:
                        cap_str = f"{market_cap/1e12:.1f}T"
                    elif market_cap >= 1e9:
                        cap_str = f"{market_cap/1e9:.1f}B"
                    elif market_cap >= 1e6:
                        cap_str = f"{market_cap/1e6:.1f}M"
                    else:
                        cap_str = str(market_cap)
                else:
                    cap_str = "N/A"
                
                result_text = f"✅ {ticker} - {name or 'N/A'}  |  ${price:.2f} {currency}  |  Cap: {cap_str}  |  {exchange}"
                
                def update_ui():
                    self.discover_result_label.config(text=result_text, fg='#00ff88')
                    self.discover_last_ticker = ticker
                    # Show action buttons
                    self.discover_add_watchlist_btn.pack(side=tk.LEFT, padx=5)
                    self.discover_add_scan_btn.pack(side=tk.LEFT, padx=5)
                    self.discover_full_report_btn.pack(side=tk.LEFT, padx=5)
                
                self.root.after(0, update_ui)
                
            except Exception as e:
                self.root.after(0, lambda: self.discover_result_label.config(
                    text=f"❌ Error searching '{ticker}': {str(e)[:50]}", fg='#ff6b6b'))
                self.discover_last_ticker = None
        
        threading.Thread(target=do_search, daemon=True).start()
    
    def discover_add_to_watchlist(self):
        """Add the searched ticker to watchlist - fetches current price"""
        if not self.discover_last_ticker:
            return
        
        ticker = self.discover_last_ticker
        self.status.config(text=f"Adding {ticker} to watchlist...")
        
        def fetch_and_add():
            try:
                stock = yf_limiter.get_ticker(ticker)
                info = stock.info
                price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose') or 0
                name = info.get('shortName') or info.get('longName') or ticker
                
                self.root.after(0, lambda: self._complete_discover_add(ticker, price, name))
            except Exception as e:
                self.root.after(0, lambda: self.status.config(text=f"Error adding {ticker}: {e}"))
        
        threading.Thread(target=fetch_and_add, daemon=True).start()
    
    def _complete_discover_add(self, ticker, price, name):
        """Complete adding discovered ticker to watchlist"""
        self.add_to_watchlist(ticker, price, name, source="DISCOVER")
        self.status.config(text=f"⭐ Added {ticker} @ ${price:.2f} to watchlist!")
    
    def discover_add_to_scan(self):
        """Add the searched ticker to the scan entry"""
        if self.discover_last_ticker:
            current = self.ticker_entry.get().strip()
            if current:
                self.ticker_entry.delete(0, tk.END)
                self.ticker_entry.insert(0, f"{current}, {self.discover_last_ticker}")
            else:
                self.ticker_entry.insert(0, self.discover_last_ticker)
            self.status.config(text=f"🔍 Added {self.discover_last_ticker} to scan box!")
            # Switch to scan tab
            self.notebook.select(1)
    
    def load_directory_stocks(self, tickers, category_name):
        """Load a list of stocks into the directory listbox"""
        self.discover_category_label.config(text=f"📁 {category_name} ({len(tickers)} stocks)")
        self.discover_listbox.delete(0, tk.END)
        for ticker in tickers:
            self.discover_listbox.insert(tk.END, ticker)
    
    def discover_list_to_watchlist(self):
        """Add selected stocks from directory list to watchlist"""
        selection = self.discover_listbox.curselection()
        if not selection:
            messagebox.showinfo("No Selection", "Select stocks from the list first (Ctrl+click for multiple)")
            return
        
        tickers = [self.discover_listbox.get(idx) for idx in selection]
        self.status.config(text=f"Adding {len(tickers)} stocks to watchlist...")
        
        def fetch_and_add_all():
            added = 0
            for ticker in tickers:
                try:
                    stock = yf_limiter.get_ticker(ticker)
                    info = stock.info
                    price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose') or 0
                    name = info.get('shortName') or info.get('longName') or ticker
                    
                    # Check if already in watchlist
                    if not any(w['ticker'] == ticker for w in self.watchlist):
                        self.root.after(0, lambda t=ticker, p=price, n=name: 
                                       self.add_to_watchlist(t, p, n, source="DISCOVER"))
                        added += 1
                except:
                    pass  # Skip failed tickers
            
            self.root.after(0, lambda: self.status.config(text=f"⭐ Added {added} stocks to watchlist!"))
        
        threading.Thread(target=fetch_and_add_all, daemon=True).start()
    
    def discover_list_to_scan(self):
        """Add selected stocks from directory list to scan entry"""
        selection = self.discover_listbox.curselection()
        if not selection:
            messagebox.showinfo("No Selection", "Select stocks from the list first (Ctrl+click for multiple)")
            return
        
        tickers = [self.discover_listbox.get(idx) for idx in selection]
        current = self.ticker_entry.get().strip()
        
        if current:
            self.ticker_entry.delete(0, tk.END)
            self.ticker_entry.insert(0, f"{current}, {', '.join(tickers)}")
        else:
            self.ticker_entry.delete(0, tk.END)
            self.ticker_entry.insert(0, ', '.join(tickers))
        
        self.status.config(text=f"🔍 Added {len(tickers)} stocks to scan box!")
        self.notebook.select(1)  # Switch to scan tab
    
    def open_link(self, url):
        """Open a URL in the default browser"""
        import webbrowser
        webbrowser.open(url)
    
    def show_full_report(self):
        """Show comprehensive stock report in a popup window"""
        if not self.discover_last_ticker:
            return
        
        ticker = self.discover_last_ticker
        self.status.config(text=f"📄 Generating full report for {ticker}...")
        
        # Create popup window
        report_window = tk.Toplevel(self.root)
        report_window.title(f"📄 Full Report: {ticker}")
        report_window.geometry("900x800")
        report_window.configure(bg='#1a1a2e')
        
        # Header
        header = tk.Frame(report_window, bg='#1a1a2e')
        header.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(header, text=f"📄 COMPREHENSIVE STOCK REPORT", 
                font=('Arial', 16, 'bold'), bg='#1a1a2e', fg='#ffd700').pack(side=tk.LEFT)
        
        def copy_report():
            """Copy report text to clipboard"""
            report_text.config(state=tk.NORMAL)
            content = report_text.get('1.0', tk.END)
            report_text.config(state=tk.DISABLED)
            report_window.clipboard_clear()
            report_window.clipboard_append(content)
            self.status.config(text=f"📋 Report copied to clipboard!")
        
        tk.Button(header, text="📋 Copy", 
                 command=copy_report,
                 bg='#9b59b6', fg='white', font=('Arial', 10)).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(header, text="🔄 Refresh", 
                 command=lambda: self.refresh_full_report(ticker, report_text),
                 bg='#4ecdc4', fg='black', font=('Arial', 10)).pack(side=tk.RIGHT, padx=5)
        
        # Scrollable text area
        text_frame = tk.Frame(report_window, bg='#1a1a2e')
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        report_text = tk.Text(text_frame, bg='#1e1e2e', fg='#e0e0e0',
                             font=('Consolas', 10), wrap=tk.WORD,
                             yscrollcommand=scrollbar.set, padx=15, pady=15)
        report_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=report_text.yview)
        
        # Configure tags for formatting
        report_text.tag_configure('header', font=('Arial', 14, 'bold'), foreground='#ffd700')
        report_text.tag_configure('section', font=('Arial', 12, 'bold'), foreground='#4ecdc4')
        report_text.tag_configure('subsection', font=('Arial', 10, 'bold'), foreground='#ff9800')
        report_text.tag_configure('positive', foreground='#00ff88')
        report_text.tag_configure('negative', foreground='#ff6b6b')
        report_text.tag_configure('neutral', foreground='#e0e0e0')
        report_text.tag_configure('highlight', foreground='#ffaa00')
        report_text.tag_configure('muted', foreground='#888888')
        
        report_text.insert(tk.END, f"Loading report for {ticker}...\n", 'muted')
        report_text.config(state=tk.DISABLED)
        
        # Load data in background
        threading.Thread(target=lambda: self.generate_full_report(ticker, report_text), 
                        daemon=True).start()
    
    def refresh_full_report(self, ticker, report_text):
        """Refresh the full report data"""
        report_text.config(state=tk.NORMAL)
        report_text.delete('1.0', tk.END)
        report_text.insert(tk.END, f"Refreshing report for {ticker}...\n", 'muted')
        report_text.config(state=tk.DISABLED)
        threading.Thread(target=lambda: self.generate_full_report(ticker, report_text), 
                        daemon=True).start()
    
    def generate_full_report(self, ticker, report_text):
        """Generate comprehensive stock report with all available data"""
        try:
            stock = yf_limiter.get_ticker(ticker)
            info = stock.info
            
            def update_text(content, tag='neutral'):
                report_text.config(state=tk.NORMAL)
                report_text.insert(tk.END, content, tag)
                report_text.config(state=tk.DISABLED)
                report_text.see(tk.END)
            
            def clear_and_start():
                report_text.config(state=tk.NORMAL)
                report_text.delete('1.0', tk.END)
            
            self.root.after(0, clear_and_start)
            time.sleep(0.1)
            
            # ===== HEADER =====
            name = info.get('shortName') or info.get('longName') or ticker
            price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose') or 0
            currency = info.get('currency', 'USD')
            exchange = info.get('exchange', 'N/A')
            
            self.root.after(0, lambda: update_text(f"{'='*70}\n", 'muted'))
            self.root.after(10, lambda: update_text(f"  {ticker} - {name}\n", 'header'))
            self.root.after(20, lambda: update_text(f"  ${price:.2f} {currency}  |  {exchange}\n", 'neutral'))
            self.root.after(30, lambda: update_text(f"  Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n", 'muted'))
            self.root.after(40, lambda: update_text(f"{'='*70}\n\n", 'muted'))
            
            # ===== COMPANY OVERVIEW =====
            self.root.after(50, lambda: update_text("📋 COMPANY OVERVIEW\n", 'section'))
            self.root.after(60, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            sector = info.get('sector', 'N/A')
            industry = info.get('industry', 'N/A')
            employees = info.get('fullTimeEmployees', 'N/A')
            if isinstance(employees, int):
                employees = f"{employees:,}"
            country = info.get('country', 'N/A')
            website = info.get('website', 'N/A')
            
            market_cap = info.get('marketCap', 0)
            if market_cap >= 1e12:
                cap_str = f"${market_cap/1e12:.2f}T (Mega Cap)"
            elif market_cap >= 1e11:
                cap_str = f"${market_cap/1e9:.1f}B (Large Cap)"
            elif market_cap >= 1e10:
                cap_str = f"${market_cap/1e9:.1f}B (Large Cap)"
            elif market_cap >= 2e9:
                cap_str = f"${market_cap/1e9:.2f}B (Mid Cap)"
            elif market_cap >= 3e8:
                cap_str = f"${market_cap/1e6:.0f}M (Small Cap)"
            elif market_cap > 0:
                cap_str = f"${market_cap/1e6:.1f}M (Micro Cap)"
            else:
                cap_str = "N/A"
            
            overview_text = f"""  Sector:       {sector}
  Industry:     {industry}
  Market Cap:   {cap_str}
  Employees:    {employees}
  Country:      {country}
  Website:      {website}

"""
            self.root.after(70, lambda: update_text(overview_text, 'neutral'))
            
            # Business description
            description = info.get('longBusinessSummary', '')
            if description:
                # Truncate if too long
                if len(description) > 500:
                    description = description[:500] + "..."
                self.root.after(80, lambda: update_text("  Business:\n", 'subsection'))
                self.root.after(90, lambda: update_text(f"  {description}\n\n", 'muted'))
            
            # ===== PRICE & TECHNICALS =====
            self.root.after(100, lambda: update_text("📈 PRICE & TECHNICALS\n", 'section'))
            self.root.after(110, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            # Get historical data for calculations
            try:
                hist = stock.history(period="3mo")
                if len(hist) > 0:
                    current = hist['Close'].iloc[-1]
                    
                    # Calculate MAs
                    ma20 = hist['Close'].rolling(20).mean().iloc[-1] if len(hist) >= 20 else None
                    ma50 = hist['Close'].rolling(50).mean().iloc[-1] if len(hist) >= 50 else None
                    
                    # RSI
                    delta = hist['Close'].diff()
                    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                    rs = gain / loss
                    rsi = 100 - (100 / (1 + rs.iloc[-1])) if len(hist) >= 14 else None
                    
                    # Volume
                    avg_vol = hist['Volume'].mean()
                    curr_vol = hist['Volume'].iloc[-1]
                    vol_ratio = curr_vol / avg_vol if avg_vol > 0 else 1
                    
                    # 52-week range
                    high_52w = info.get('fiftyTwoWeekHigh', 0)
                    low_52w = info.get('fiftyTwoWeekLow', 0)
                    pct_from_high = ((current / high_52w) - 1) * 100 if high_52w else 0
                    pct_from_low = ((current / low_52w) - 1) * 100 if low_52w else 0
            except:
                ma20 = ma50 = rsi = vol_ratio = high_52w = low_52w = pct_from_high = pct_from_low = None
            
            prev_close = info.get('previousClose', 0)
            day_change = ((price / prev_close) - 1) * 100 if prev_close else 0
            day_tag = 'positive' if day_change >= 0 else 'negative'
            
            self.root.after(120, lambda: update_text(f"  Current Price:    ${price:.2f}\n", 'neutral'))
            self.root.after(130, lambda: update_text(f"  Day Change:       {'+' if day_change >= 0 else ''}{day_change:.2f}%\n", day_tag))
            
            if high_52w and low_52w:
                self.root.after(140, lambda: update_text(f"  52-Week High:     ${high_52w:.2f} ({pct_from_high:.1f}% from current)\n", 'neutral'))
                self.root.after(150, lambda: update_text(f"  52-Week Low:      ${low_52w:.2f} (+{pct_from_low:.1f}% from current)\n", 'neutral'))
            
            if ma20:
                ma20_pct = ((price / ma20) - 1) * 100
                ma20_tag = 'positive' if price > ma20 else 'negative'
                self.root.after(160, lambda: update_text(f"  20-Day MA:        ${ma20:.2f} ({'above' if price > ma20 else 'below'} by {abs(ma20_pct):.1f}%)\n", ma20_tag))
            
            if ma50:
                ma50_pct = ((price / ma50) - 1) * 100
                ma50_tag = 'positive' if price > ma50 else 'negative'
                self.root.after(170, lambda: update_text(f"  50-Day MA:        ${ma50:.2f} ({'above' if price > ma50 else 'below'} by {abs(ma50_pct):.1f}%)\n", ma50_tag))
            
            if rsi:
                if rsi > 70:
                    rsi_status = "OVERBOUGHT"
                    rsi_tag = 'negative'
                elif rsi < 30:
                    rsi_status = "OVERSOLD"
                    rsi_tag = 'positive'
                else:
                    rsi_status = "Neutral"
                    rsi_tag = 'neutral'
                self.root.after(180, lambda: update_text(f"  RSI (14):         {rsi:.1f} ({rsi_status})\n", rsi_tag))
            
            if vol_ratio:
                vol_tag = 'highlight' if vol_ratio > 1.5 else 'neutral'
                self.root.after(190, lambda: update_text(f"  Volume Ratio:     {vol_ratio:.2f}x average\n", vol_tag))
            
            self.root.after(200, lambda: update_text("\n", 'neutral'))
            
            # ===== FUNDAMENTALS =====
            self.root.after(210, lambda: update_text("💰 FUNDAMENTALS\n", 'section'))
            self.root.after(220, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            pe = info.get('trailingPE')
            fwd_pe = info.get('forwardPE')
            peg = info.get('pegRatio')
            pb = info.get('priceToBook')
            ps = info.get('priceToSalesTrailing12Months')
            
            revenue_growth = info.get('revenueGrowth')
            earnings_growth = info.get('earningsGrowth')
            profit_margin = info.get('profitMargins')
            roe = info.get('returnOnEquity')
            debt_equity = info.get('debtToEquity')
            
            if pe:
                pe_tag = 'positive' if pe < 20 else ('negative' if pe > 40 else 'neutral')
                self.root.after(230, lambda: update_text(f"  P/E Ratio:        {pe:.2f}\n", pe_tag))
            if fwd_pe:
                self.root.after(240, lambda: update_text(f"  Forward P/E:      {fwd_pe:.2f}\n", 'neutral'))
            if peg:
                peg_tag = 'positive' if peg < 1 else ('negative' if peg > 2 else 'neutral')
                self.root.after(250, lambda: update_text(f"  PEG Ratio:        {peg:.2f} {'(undervalued)' if peg < 1 else '(overvalued)' if peg > 2 else ''}\n", peg_tag))
            if pb:
                self.root.after(260, lambda: update_text(f"  Price/Book:       {pb:.2f}\n", 'neutral'))
            if ps:
                self.root.after(270, lambda: update_text(f"  Price/Sales:      {ps:.2f}\n", 'neutral'))
            
            self.root.after(280, lambda: update_text("\n", 'neutral'))
            
            if revenue_growth:
                rg_tag = 'positive' if revenue_growth > 0 else 'negative'
                self.root.after(290, lambda: update_text(f"  Revenue Growth:   {revenue_growth*100:.1f}%\n", rg_tag))
            if earnings_growth:
                eg_tag = 'positive' if earnings_growth > 0 else 'negative'
                self.root.after(300, lambda: update_text(f"  Earnings Growth:  {earnings_growth*100:.1f}%\n", eg_tag))
            if profit_margin:
                pm_tag = 'positive' if profit_margin > 0.1 else ('negative' if profit_margin < 0 else 'neutral')
                self.root.after(310, lambda: update_text(f"  Profit Margin:    {profit_margin*100:.1f}%\n", pm_tag))
            if roe:
                roe_tag = 'positive' if roe > 0.15 else ('negative' if roe < 0 else 'neutral')
                self.root.after(320, lambda: update_text(f"  Return on Equity: {roe*100:.1f}%\n", roe_tag))
            if debt_equity:
                de_tag = 'positive' if debt_equity < 50 else ('negative' if debt_equity > 100 else 'neutral')
                self.root.after(330, lambda: update_text(f"  Debt/Equity:      {debt_equity:.1f}%\n", de_tag))
            
            self.root.after(340, lambda: update_text("\n", 'neutral'))
            
            # ===== DIVIDENDS =====
            # Use trailingAnnualDividendYield as it's more accurate than dividendYield
            div_yield = info.get('trailingAnnualDividendYield') or info.get('dividendYield')
            div_rate = info.get('dividendRate')
            payout = info.get('payoutRatio')
            ex_div = info.get('exDividendDate')
            
            if div_yield or div_rate:
                self.root.after(350, lambda: update_text("💵 DIVIDENDS\n", 'section'))
                self.root.after(360, lambda: update_text("-" * 40 + "\n", 'muted'))
                
                if div_yield:
                    # Check if yield is already a percentage (>1) or decimal
                    yield_pct = div_yield * 100 if div_yield < 1 else div_yield
                    self.root.after(370, lambda y=yield_pct: update_text(f"  Dividend Yield:   {y:.2f}%\n", 'positive' if y > 2 else 'neutral'))
                if div_rate:
                    self.root.after(380, lambda: update_text(f"  Annual Dividend:  ${div_rate:.2f}\n", 'neutral'))
                if payout:
                    self.root.after(390, lambda: update_text(f"  Payout Ratio:     {payout*100:.1f}%\n", 'neutral'))
                if ex_div:
                    ex_date = datetime.fromtimestamp(ex_div).strftime('%Y-%m-%d')
                    self.root.after(400, lambda: update_text(f"  Ex-Dividend Date: {ex_date}\n", 'neutral'))
                
                self.root.after(410, lambda: update_text("\n", 'neutral'))
            
            # ===== OWNERSHIP =====
            self.root.after(420, lambda: update_text("🏛️ OWNERSHIP & SHORT INTEREST\n", 'section'))
            self.root.after(430, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            inst_hold = info.get('heldPercentInstitutions')
            insider_hold = info.get('heldPercentInsiders')
            short_pct = info.get('shortPercentOfFloat')
            short_ratio = info.get('shortRatio')
            float_shares = info.get('floatShares')
            
            if inst_hold:
                self.root.after(440, lambda: update_text(f"  Institutional:    {inst_hold*100:.1f}%\n", 'neutral'))
            if insider_hold:
                self.root.after(450, lambda: update_text(f"  Insider:          {insider_hold*100:.2f}%\n", 'neutral'))
            if float_shares:
                float_str = f"{float_shares/1e6:.1f}M" if float_shares >= 1e6 else f"{float_shares/1e3:.0f}K"
                self.root.after(460, lambda: update_text(f"  Float:            {float_str} shares\n", 'neutral'))
            if short_pct:
                short_tag = 'negative' if short_pct > 0.1 else 'neutral'
                self.root.after(470, lambda: update_text(f"  Short % Float:    {short_pct*100:.1f}%\n", short_tag))
            if short_ratio:
                self.root.after(480, lambda: update_text(f"  Short Ratio:      {short_ratio:.1f} days to cover\n", 'neutral'))
            
            self.root.after(490, lambda: update_text("\n", 'neutral'))
            
            # ===== ANALYST RATINGS =====
            self.root.after(500, lambda: update_text("🎯 ANALYST RATINGS\n", 'section'))
            self.root.after(510, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            target_mean = info.get('targetMeanPrice')
            target_high = info.get('targetHighPrice')
            target_low = info.get('targetLowPrice')
            rec = info.get('recommendationKey', '').upper()
            num_analysts = info.get('numberOfAnalystOpinions')
            
            if rec:
                rec_tag = 'positive' if rec in ['BUY', 'STRONG_BUY'] else ('negative' if rec == 'SELL' else 'neutral')
                self.root.after(520, lambda: update_text(f"  Recommendation:   {rec}\n", rec_tag))
            if num_analysts:
                self.root.after(530, lambda: update_text(f"  # of Analysts:    {num_analysts}\n", 'neutral'))
            if target_mean and price:
                upside = ((target_mean / price) - 1) * 100
                upside_tag = 'positive' if upside > 10 else ('negative' if upside < -10 else 'neutral')
                self.root.after(540, lambda: update_text(f"  Avg Target:       ${target_mean:.2f} ({'+' if upside >= 0 else ''}{upside:.1f}% {'upside' if upside >= 0 else 'downside'})\n", upside_tag))
            if target_high and target_low:
                self.root.after(550, lambda: update_text(f"  Target Range:     ${target_low:.2f} - ${target_high:.2f}\n", 'neutral'))
            
            self.root.after(560, lambda: update_text("\n", 'neutral'))
            
            # ===== EARNINGS =====
            self.root.after(570, lambda: update_text("📅 EARNINGS\n", 'section'))
            self.root.after(580, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            # Try to get earnings dates
            try:
                calendar = stock.calendar
                if calendar is not None and not calendar.empty:
                    earnings_date = calendar.get('Earnings Date')
                    if earnings_date is not None:
                        if hasattr(earnings_date, '__iter__') and not isinstance(earnings_date, str):
                            earnings_date = list(earnings_date)[0] if len(list(earnings_date)) > 0 else None
                        if earnings_date:
                            self.root.after(590, lambda: update_text(f"  Next Earnings:    {earnings_date}\n", 'highlight'))
            except:
                pass
            
            # Earnings history
            try:
                earnings = stock.earnings_history
                if earnings is not None and not earnings.empty:
                    self.root.after(600, lambda: update_text("  Recent Quarters:\n", 'subsection'))
                    delay = 605
                    for idx, row in earnings.tail(4).iterrows():
                        eps_actual = row.get('epsActual', 0)
                        eps_est = row.get('epsEstimate', 0)
                        if eps_actual and eps_est:
                            beat = eps_actual > eps_est
                            beat_str = "✅ BEAT" if beat else "❌ MISS"
                            beat_tag = 'positive' if beat else 'negative'
                            # Format date nicely
                            try:
                                date_str = idx.strftime('%Y-%m-%d') if hasattr(idx, 'strftime') else str(idx)[:10]
                            except:
                                date_str = str(idx)[:10]
                            # Fix closure issue by capturing values
                            self.root.after(delay, lambda d=date_str, a=eps_actual, e=eps_est, b=beat_str, t=beat_tag: 
                                          update_text(f"    {d}: ${a:.2f} vs ${e:.2f} est - {b}\n", t))
                            delay += 5
            except:
                pass
            
            self.root.after(620, lambda: update_text("\n", 'neutral'))
            
            # ===== ML INSIGHTS =====
            self.root.after(630, lambda: update_text("🤖 ML INSIGHTS\n", 'section'))
            self.root.after(640, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            # Get ML score - use analyze_stock which already computes ML internally
            try:
                result = self.analyze_stock(ticker)
                if result:
                    signals = result.get('signals', [])
                    # Use ML score already computed by analyze_stock
                    ml_score = result.get('ml_score')
                    ml_reasons = result.get('ml_reasons', [])
                    ml_warnings = result.get('ml_warnings', [])
                    ml_confidence = result.get('ml_confidence')
                    verdict = result.get('verdict', 'UNKNOWN')
                    
                    if ml_score is None:
                        self.root.after(650, lambda: update_text("  (ML has no learned data yet)\n", 'muted'))
                    else:
                        
                        score_tag = 'positive' if ml_score >= 60 else ('negative' if ml_score < 40 else 'neutral')
                        self.root.after(650, lambda s=round(ml_score), t=score_tag: update_text(f"  ML Score:         {s}/100\n", t))
                        
                        # Show confidence
                        if ml_confidence and isinstance(ml_confidence, dict):
                            conf_emoji = ml_confidence.get('emoji', '')
                            conf_level = ml_confidence.get('level', '')
                            conf_pct = ml_confidence.get('pct', 0)
                            conf_tag = 'positive' if conf_pct >= 60 else ('negative' if conf_pct < 35 else 'neutral')
                            self.root.after(652, lambda e=conf_emoji, l=conf_level, p=conf_pct, t=conf_tag: 
                                          update_text(f"  Confidence:       {e} {l} ({p}%)\n", t))
                            # Show sample info
                            avg_samples = ml_confidence.get('avg_samples', 0)
                            factors = ml_confidence.get('factors_matched', 0)
                            self.root.after(654, lambda a=avg_samples, f=factors: 
                                          update_text(f"  Data Support:     {a} avg samples, {f} factors\n", 'muted'))
                        
                        verdict_tag = 'positive' if 'BUY' in str(verdict) else ('negative' if 'AVOID' in str(verdict) else 'neutral')
                        self.root.after(660, lambda v=verdict, t=verdict_tag: update_text(f"  Verdict:          {v}\n", t))
                        
                        # Show ML reasons
                        if ml_reasons:
                            self.root.after(665, lambda: update_text(f"  ML Reasons:\n", 'subsection'))
                            for i, reason in enumerate(ml_reasons[:3]):
                                self.root.after(667 + i, lambda r=reason: update_text(f"    ✓ {r}\n", 'positive'))
                        
                        # Show warnings too
                        if ml_warnings:
                            self.root.after(672, lambda: update_text(f"  ML Warnings:\n", 'subsection'))
                            for i, warning in enumerate(ml_warnings[:3]):
                                self.root.after(674 + i, lambda w=warning: update_text(f"    ⚠ {w}\n", 'negative'))
                        
                        # Show timing prediction
                        ml_timing = result.get('ml_timing')
                        if ml_timing and ml_timing.get('expected_days_to_5pct'):
                            self.root.after(677, lambda: update_text(f"  Expected Timing:\n", 'subsection'))
                            
                            speed = ml_timing.get('speed_rating', '')
                            if speed:
                                self.root.after(678, lambda s=speed: update_text(f"    {s}\n", 'highlight'))
                            
                            days_5 = ml_timing.get('expected_days_to_5pct')
                            chance_7d = ml_timing.get('chance_5pct_in_7d')
                            if days_5:
                                extra = f" ({chance_7d:.0f}% in 7d)" if chance_7d else ""
                                self.root.after(679, lambda d=days_5, e=extra: 
                                              update_text(f"    → +5% target: ~{d:.0f} days{e}\n", 'neutral'))
                            
                            days_10 = ml_timing.get('expected_days_to_10pct')
                            if days_10:
                                self.root.after(680, lambda d=days_10: 
                                              update_text(f"    → +10% target: ~{d:.0f} days\n", 'neutral'))
                            
                            max_dd = ml_timing.get('expected_max_drawdown')
                            if max_dd:
                                self.root.after(681, lambda d=max_dd: 
                                              update_text(f"    ⚠ Typical drawdown: {d:.1f}%\n", 'negative'))
                        
                        if signals:
                            self.root.after(685, lambda n=len(signals): update_text(f"  Signals Detected: {n}\n", 'neutral'))
                            for i, sig in enumerate(signals):
                                self.root.after(687 + i, lambda s=sig: update_text(f"    • {s}\n", 'muted'))
                else:
                    self.root.after(650, lambda: update_text("  No ML insights available for this stock.\n", 'muted'))
                    self.root.after(655, lambda: update_text("  (Stock may be new, thinly traded, or from a foreign exchange)\n", 'muted'))
            except Exception as e:
                # Graceful fallback - don't show error to user
                self.root.after(650, lambda: update_text("  No ML insights available for this stock.\n", 'muted'))
                self.root.after(655, lambda: update_text("  (Insufficient data for ML analysis)\n", 'muted'))
            
            self.root.after(700, lambda: update_text("\n", 'neutral'))
            
            # ===== NEWS =====
            self.root.after(710, lambda: update_text("📰 RECENT NEWS\n", 'section'))
            self.root.after(720, lambda: update_text("-" * 40 + "\n", 'muted'))
            
            try:
                news = stock.news
                if news:
                    news_delay = 730
                    for article in news[:5]:
                        # Handle new yfinance format (nested under 'content')
                        if 'content' in article:
                            content = article['content']
                            title = content.get('title', 'No title')
                            provider = content.get('provider', {})
                            publisher = provider.get('displayName', '') if isinstance(provider, dict) else str(provider)
                            pub_date_str = content.get('pubDate', '')
                            if pub_date_str:
                                try:
                                    # Parse ISO format date
                                    pub_date = pub_date_str[:10]  # Just get YYYY-MM-DD part
                                except:
                                    pub_date = ''
                            else:
                                pub_date = ''
                        else:
                            # Old format fallback
                            title = article.get('title', 'No title')
                            publisher = article.get('publisher', '')
                            pub_time = article.get('providerPublishTime', 0)
                            if pub_time:
                                pub_date = datetime.fromtimestamp(pub_time).strftime('%Y-%m-%d')
                            else:
                                pub_date = ''
                        
                        self.root.after(news_delay, lambda t=title, d=pub_date: 
                                       update_text(f"  [{d}] {t[:70]}{'...' if len(t) > 70 else ''}\n", 'neutral'))
                        news_delay += 15
                        self.root.after(news_delay, lambda p=publisher: update_text(f"         - {p}\n\n", 'muted'))
                        news_delay += 15
                    
                    # Footer comes after all news
                    self.root.after(news_delay + 20, lambda: update_text("=" * 70 + "\n", 'muted'))
                    self.root.after(news_delay + 30, lambda: update_text("  END OF REPORT\n", 'muted'))
                    self.root.after(news_delay + 40, lambda: update_text("=" * 70 + "\n", 'muted'))
                else:
                    self.root.after(730, lambda: update_text("  No recent news available\n", 'muted'))
                    self.root.after(760, lambda: update_text("=" * 70 + "\n", 'muted'))
                    self.root.after(770, lambda: update_text("  END OF REPORT\n", 'muted'))
                    self.root.after(780, lambda: update_text("=" * 70 + "\n", 'muted'))
            except Exception as e:
                self.root.after(730, lambda: update_text(f"  Unable to fetch news: {str(e)[:40]}\n", 'muted'))
                self.root.after(760, lambda: update_text("=" * 70 + "\n", 'muted'))
                self.root.after(770, lambda: update_text("  END OF REPORT\n", 'muted'))
                self.root.after(780, lambda: update_text("=" * 70 + "\n", 'muted'))
            
            self.root.after(0, lambda: self.status.config(text=f"✅ Full report generated for {ticker}"))
            
        except Exception as e:
            self.root.after(0, lambda: report_text.config(state=tk.NORMAL))
            self.root.after(10, lambda: report_text.delete('1.0', tk.END))
            self.root.after(20, lambda: report_text.insert(tk.END, f"❌ Error generating report: {e}\n", 'negative'))
            self.root.after(30, lambda: report_text.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.status.config(text=f"❌ Error generating report for {ticker}"))

    def build_help_tab(self):
        """Tab explaining how the scoring system works"""
        
        # Top buttons
        top = tk.Frame(self.help_tab, bg='#2d2d2d')
        top.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(top, text="📖 HOW IT WORKS", font=('Arial', 14, 'bold'),
                bg='#2d2d2d', fg='white').pack(side=tk.LEFT)
        
        tk.Button(top, text="💾 Backup Data", command=self.backup_data,
                 bg='#4CAF50', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        # Create scrollable text widget
        help_text = tk.Text(self.help_tab, bg='#2d2d2d', fg='white', 
                           font=('Consolas', 10), wrap=tk.WORD, padx=20, pady=20)
        help_text.pack(fill=tk.BOTH, expand=True)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(help_text, command=help_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        help_text.config(yscrollcommand=scrollbar.set)
        
        content = """

                              STOCK SCOUT PRO
                                 User Guide
                                      
                       Your AI-Powered Trading Companion
                               Version 2.0




CHAPTER 1
Welcome to Stock Scout Pro
________________________________________________________________________________

Stock Scout Pro is more than just a stock screener. It's an intelligent 
trading companion that learns from every prediction it makes, getting 
smarter over time.

Think of it like having a research analyst that:

       •  Pulls data from 5 different sources simultaneously
       •  Remembers every stock it's ever analyzed
       •  Tracks whether its predictions were right or wrong
       •  Learns which patterns actually lead to profits
       •  Gets better with every trade you track

The more you use Stock Scout Pro, the smarter it becomes. Every stock 
you add to your watchlist becomes training data that helps the system 
make better predictions in the future.




CHAPTER 2
Understanding the Scanners
________________________________________________________________________________

Stock Scout Pro includes three specialized scanners, each designed 
for different trading strategies.


THE PRE-BREAKOUT SCANNER

This scanner finds stocks BEFORE they make their big move. It looks 
for the telltale signs of accumulation—the quiet period before an 
explosive breakout.

What it looks for:

       •  Stocks trading in a tight, narrow range
       •  Decreasing volatility (the "squeeze")
       •  Unusually quiet volume
       •  Price holding near 52-week highs
       •  A pattern of higher lows
       •  RSI in the neutral zone (40-60)

Best for: Patient traders who want to catch moves early and 
maximize their profit potential.


THE BREAKOUT SCANNER

This scanner finds stocks that are ACTIVELY breaking out with 
strong momentum and volume confirmation.

What it looks for:

       •  Volume surging above 1.5x the average
       •  Strong price momentum (+10% in two weeks)
       •  Bullish moving average crossovers
       •  Insider buying activity
       •  Positive analyst revisions

Best for: Momentum traders who prefer confirmation before entering.


THE BATCH SCANNER

This scanner processes thousands of stocks overnight, organizing 
them alphabetically (A-E, F-J, etc.) and saving results for 
review the next morning.

Best for: Finding opportunities across the entire market while 
you sleep.




CHAPTER 3
Where Your Data Comes From
________________________________________________________________________________

Stock Scout Pro aggregates data from five free sources, giving you 
a comprehensive view of each stock without paying for expensive 
data subscriptions.


YAHOO FINANCE

The foundation of our data. Provides real-time prices, historical 
data, volume, 52-week ranges, moving averages, fundamental metrics, 
dividend information, earnings dates, and news headlines.


OPENINSIDER.COM

Tracks insider buying and selling activity. When a CEO or CFO 
buys shares of their own company with their own money, they're 
putting their money where their mouth is. This is one of the 
most powerful bullish signals available.


FINVIZ.COM

Provides technical indicators like RSI, analyst ratings and 
price targets, short interest data, institutional ownership 
changes, and upcoming earnings dates.


STOCKTWITS

Social sentiment analysis from retail traders. Shows the 
percentage of bullish vs bearish posts, helping you gauge 
market sentiment and spot potential meme stock activity.


NEWS SENTIMENT ANALYSIS

Our AI analyzes headlines from multiple sources, detecting 
bullish keywords (surge, upgrade, beat expectations) and 
bearish keywords (crash, downgrade, miss estimates).




CHAPTER 4
How Stocks Are Scored
________________________________________________________________________________

Every stock receives two scores that combine into a final verdict.


THE BREAKOUT SCORE

This measures upside potential. Points are added for bullish 
signals like volume surges (+25), insider buying (+30), strong 
momentum (+25), and analyst upgrades (+15). The higher the 
score, the more bullish signals are present.


THE RISK SCORE

This measures downside risk. Points are added for warning signs 
like insider selling (+25), overbought RSI (+15), declining 
revenue (+20), and bearish news (+10-30). The higher the score, 
the more risk factors are present.


THE FINAL VERDICT

Your NET SCORE equals Breakout Score minus Risk Score:

       40+ points       STRONG BUY     Multiple strong signals align
       20+ points       BUY            Good breakout potential  
       0+ points        WATCH          Neutral, monitor closely
       -20+ points      CAUTION        Risks outweigh signals
       Below -20        AVOID          High risk, weak setup




CHAPTER 5
The Machine Learning System
________________________________________________________________________________

This is what makes Stock Scout Pro unique. The system doesn't just 
analyze stocks—it LEARNS from every prediction.


HOW LEARNING WORKS

When you add a stock to your watchlist, the system records 
everything: the price, the signals present, the sector, the 
market conditions, and your verdict.

As you update prices over time, the system tracks whether the 
stock went up or down. After enough time passes, it classifies 
the outcome:

       WIN:    Stock gained more than 3%
       LOSS:   Stock lost more than 3%
       EVEN:   Stock moved less than 3% either way

This outcome is then linked back to all the signals that were 
present, teaching the ML which signals actually lead to profits.


WHAT THE ML TRACKS

The system learns patterns at multiple levels:

       •  Which individual signals have the best win rates
       •  Which combinations of 2-3 signals work best together
       •  Which sectors are currently performing well
       •  Whether large, mid, or small caps are winning
       •  How different signals perform in bull vs bear markets
       •  Which scanner type finds the best opportunities


THE ML SCORE

Based on everything it has learned, the system assigns each 
stock an ML Score from 0 to 100.

The score starts at 50 (neutral) and adjusts based on the 
historical performance of the signals present:

       70+          The ML has seen similar setups WIN often
       50-70        Mixed historical results
       Below 50     The ML has seen similar setups LOSE often

A high breakout score with a low ML score means: "This looks 
good on paper, but historically these setups don't work out."




CHAPTER 6
The Discover Tab
________________________________________________________________________________

The Discover tab lets you research any stock in depth. Simply enter 
a ticker symbol and click "Full Report" for a comprehensive analysis.


WHAT'S IN THE FULL REPORT

       Company Overview
       Sector, industry, market cap, employee count, and a 
       description of what the company does.

       Price & Technicals
       Current price, daily change, 52-week range, moving 
       averages, RSI, and volume analysis.

       Fundamentals
       P/E ratio, PEG ratio, profit margins, return on equity, 
       debt levels, and growth rates.

       Dividends
       Yield, annual payout, payout ratio, and ex-dividend date.

       Ownership
       Institutional ownership, insider ownership, float size, 
       and short interest.

       Analyst Ratings
       Consensus recommendation, number of analysts, average 
       price target, and target range.

       Earnings
       Next earnings date and recent beat/miss history.

       ML Insights
       The ML score, verdict, bullish factors, warning signs, 
       and all detected signals.

       Recent News
       The latest headlines with dates and sources.

You can click "Copy" to copy the entire report to your clipboard 
for sharing or saving.




CHAPTER 7
Using the Watchlist
________________________________________________________________________________

The Watchlist serves two purposes: tracking your positions AND 
training the machine learning system.


ADDING STOCKS

When you find an interesting stock in any scanner, click 
"Add to Watchlist" to begin tracking it. The system records 
the entry price and all signals present at that moment.


UPDATING PRICES

Click "Update Prices" regularly to refresh current prices 
and calculate your profit/loss on each position. This is 
also how the ML gets its training data.

Important: The more frequently you update, the more data 
points the ML has to learn from.


TRAINING THE ML

You don't have to actually trade a stock to train the ML. 
Simply adding stocks to your watchlist and updating prices 
over time provides valuable learning data, even for stocks 
you're just watching.




CHAPTER 8
Tips for Success
________________________________________________________________________________

After analyzing thousands of stocks, here's what we've learned:


INSIDER BUYING IS POWERFUL

When executives buy their own stock with their own money, 
pay attention. They know their company better than any 
analyst. This is consistently one of the strongest signals.


VOLUME CONFIRMS EVERYTHING

A breakout without volume is suspicious. Look for at least 
1.5x average volume to confirm that a move is real and has 
institutional participation.


MULTIPLE SIGNALS BEAT SINGLE SIGNALS

Stocks with three or more bullish signals significantly 
outperform stocks with just one. The ML specifically tracks 
signal combinations for this reason.


SHORT INTEREST IS TRICKY

High short interest can mean squeeze potential, but it also 
means smart money is betting against the stock. Use this 
signal carefully and always check WHY shorts are betting 
against it.


RSI OVERSOLD NEEDS CONTEXT

An RSI below 30 often precedes a bounce, but it can also 
mean a stock is in freefall with more downside ahead. 
Always check the fundamentals before buying a dip.


FEED THE MACHINE

The ML needs data to learn. Add interesting stocks to your 
watchlist even if you don't plan to trade them. The more 
examples it sees, the better it gets.




IMPORTANT DISCLAIMER
________________________________________________________________________________

Stock Scout Pro is a data analysis tool, not a financial advisor.

       •  Past performance does not guarantee future results
       •  The ML learns from historical data only
       •  Always do your own research before investing
       •  Never invest money you cannot afford to lose
       •  Consider consulting a licensed financial advisor

This software is provided for educational and informational 
purposes only. Trading stocks involves substantial risk of loss.




________________________________________________________________________________

                              Happy Trading!
                            
                             Stock Scout Pro
                               Version 2.0

________________________________________________________________________________

"""
        
        help_text.insert('1.0', content)
        help_text.config(state=tk.DISABLED)  # Make read-only
    
    # ===== STOCK EDUCATION TAB =====
    
    def build_education_tab(self):
        """Tab for learning about stocks - textbook style"""
        from pathlib import Path
        
        # Main container
        main_frame = tk.Frame(self.education_tab, bg='#1a1a2e')
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Left panel - Table of Contents
        toc_frame = tk.Frame(main_frame, bg='#0d0d1a', width=250)
        toc_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(10,5), pady=10)
        toc_frame.pack_propagate(False)
        
        # TOC Header
        tk.Label(toc_frame, text="📚 STOCK EDUCATION", font=('Georgia', 14, 'bold'),
                bg='#0d0d1a', fg='#ffd700').pack(pady=(15,5))
        tk.Label(toc_frame, text="Table of Contents", font=('Georgia', 10, 'italic'),
                bg='#0d0d1a', fg='#888').pack(pady=(0,15))
        
        # Chapters
        self.education_chapters = [
            ("1. Stock Basics", "01-stock-basics.md"),
            ("2. Stock Trading", "02-stock-trading.md"),
            ("3. Stock Valuation", "03-stock-valuation.md"),
            ("4. Stock Analysis", "04-stock-analysis.md"),
            ("5. Stock Indices", "05-stock-indices.md"),
            ("6. Risk & Regulations", "06-risk-and-regulations.md"),
            ("7. Growth Factors", "07-stock-growth-factors.md"),
        ]
        
        # Store current chapter
        self.current_chapter = tk.StringVar(value="01-stock-basics.md")
        
        # Right panel - Content area
        content_frame = tk.Frame(main_frame, bg='#1a1a2e')
        content_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5,10), pady=10)
        
        # Content header
        self.chapter_title = tk.Label(content_frame, text="", 
                                      font=('Georgia', 16, 'bold'),
                                      bg='#1a1a2e', fg='#ffd700')
        self.chapter_title.pack(pady=(10,5))
        
        # Scrollable content
        content_container = tk.Frame(content_frame, bg='#1a1a2e')
        content_container.pack(fill=tk.BOTH, expand=True)
        
        # Canvas with scrollbar for content
        canvas = tk.Canvas(content_container, bg='#1e1e2e', highlightthickness=0)
        scrollbar = ttk.Scrollbar(content_container, orient=tk.VERTICAL, command=canvas.yview)
        
        self.content_text = tk.Text(canvas, bg='#1e1e2e', fg='#e0e0e0',
                                    font=('Georgia', 11), wrap=tk.WORD,
                                    padx=30, pady=20, relief=tk.FLAT,
                                    insertbackground='white', selectbackground='#4a4a6a')
        
        canvas.create_window((0, 0), window=self.content_text, anchor='nw')
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Configure text tags for formatting
        self.content_text.tag_configure('h1', font=('Georgia', 18, 'bold'), foreground='#ffd700',
                                        spacing1=20, spacing3=10)
        self.content_text.tag_configure('h2', font=('Georgia', 15, 'bold'), foreground='#4ecdc4',
                                        spacing1=15, spacing3=8)
        self.content_text.tag_configure('h3', font=('Georgia', 13, 'bold'), foreground='#ff6b6b',
                                        spacing1=12, spacing3=6)
        self.content_text.tag_configure('h4', font=('Georgia', 12, 'bold'), foreground='#95e1d3',
                                        spacing1=10, spacing3=5)
        self.content_text.tag_configure('code', font=('Consolas', 10), background='#2d2d3d',
                                        foreground='#98c379')
        self.content_text.tag_configure('bullet', foreground='#e0e0e0', lmargin1=30, lmargin2=45)
        self.content_text.tag_configure('bold', font=('Georgia', 11, 'bold'), foreground='#ffffff')
        self.content_text.tag_configure('normal', font=('Georgia', 11), foreground='#e0e0e0')
        
        # Configure canvas scrolling
        def configure_scroll(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(canvas.find_all()[0], width=event.width)
        
        self.content_text.bind('<Configure>', configure_scroll)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Mouse wheel scrolling
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        # Create chapter buttons
        for title, filename in self.education_chapters:
            btn = tk.Button(toc_frame, text=title, 
                           font=('Georgia', 10),
                           bg='#1a1a2e', fg='#e0e0e0',
                           activebackground='#2a2a4e', activeforeground='#ffd700',
                           relief=tk.FLAT, anchor='w', padx=15, pady=8,
                           cursor='hand2',
                           command=lambda f=filename, t=title: self.load_chapter(f, t))
            btn.pack(fill=tk.X, padx=10, pady=2)
            btn.bind('<Enter>', lambda e, b=btn: b.configure(bg='#2a2a4e', fg='#ffd700'))
            btn.bind('<Leave>', lambda e, b=btn: b.configure(bg='#1a1a2e', fg='#e0e0e0'))
        
        # Decorative separator
        tk.Frame(toc_frame, bg='#333355', height=1).pack(fill=tk.X, padx=20, pady=20)
        
        # Info label
        tk.Label(toc_frame, text="📖 Click a chapter\nto start reading",
                font=('Georgia', 9, 'italic'), bg='#0d0d1a', fg='#666',
                justify=tk.CENTER).pack(pady=10)
        
        # Load first chapter
        self.load_chapter("01-stock-basics.md", "1. Stock Basics")
    
    def load_chapter(self, filename, title):
        """Load and display a chapter from the stock-information folder"""
        self.current_chapter.set(filename)
        self.chapter_title.config(text=f"📖 {title}")
        
        # Find the stock-information folder
        stock_info_path = Path(__file__).parent.parent / "stock-information" / filename
        
        if not stock_info_path.exists():
            self.content_text.config(state=tk.NORMAL)
            self.content_text.delete('1.0', tk.END)
            self.content_text.insert(tk.END, f"❌ Could not find: {filename}\n\nPath searched: {stock_info_path}")
            self.content_text.config(state=tk.DISABLED)
            return
        
        # Read the markdown content
        try:
            content = stock_info_path.read_text(encoding='utf-8')
        except Exception as e:
            self.content_text.config(state=tk.NORMAL)
            self.content_text.delete('1.0', tk.END)
            self.content_text.insert(tk.END, f"❌ Error reading file: {e}")
            self.content_text.config(state=tk.DISABLED)
            return
        
        # Parse and display the markdown
        self.content_text.config(state=tk.NORMAL)
        self.content_text.delete('1.0', tk.END)
        
        in_code_block = False
        
        for line in content.split('\n'):
            # Code block detection
            if line.strip().startswith('```'):
                in_code_block = not in_code_block
                continue
            
            if in_code_block:
                self.content_text.insert(tk.END, f"  {line}\n", 'code')
                continue
            
            # Headers
            if line.startswith('# '):
                self.content_text.insert(tk.END, f"\n{line[2:]}\n", 'h1')
            elif line.startswith('## '):
                self.content_text.insert(tk.END, f"\n{line[3:]}\n", 'h2')
            elif line.startswith('### '):
                self.content_text.insert(tk.END, f"\n{line[4:]}\n", 'h3')
            elif line.startswith('#### '):
                self.content_text.insert(tk.END, f"\n{line[5:]}\n", 'h4')
            # Bullet points
            elif line.strip().startswith('- ') or line.strip().startswith('* '):
                self.content_text.insert(tk.END, f"  • {line.strip()[2:]}\n", 'bullet')
            elif line.strip().startswith('• '):
                self.content_text.insert(tk.END, f"  {line.strip()}\n", 'bullet')
            # Numbered lists
            elif len(line.strip()) > 2 and line.strip()[0].isdigit() and line.strip()[1] in '.)':
                self.content_text.insert(tk.END, f"  {line.strip()}\n", 'bullet')
            # Bold text (simple handling)
            elif '**' in line:
                # Simple bold text handling
                parts = line.split('**')
                for i, part in enumerate(parts):
                    if i % 2 == 1:  # Bold part
                        self.content_text.insert(tk.END, part, 'bold')
                    else:
                        self.content_text.insert(tk.END, part, 'normal')
                self.content_text.insert(tk.END, '\n')
            # Table lines
            elif line.strip().startswith('|') or line.strip().startswith('┌') or line.strip().startswith('├') or line.strip().startswith('└') or line.strip().startswith('│'):
                self.content_text.insert(tk.END, f"{line}\n", 'code')
            # Empty lines
            elif not line.strip():
                self.content_text.insert(tk.END, "\n")
            # Normal text
            else:
                self.content_text.insert(tk.END, f"{line}\n", 'normal')
        
        self.content_text.config(state=tk.DISABLED)
        
        # Scroll to top
        self.content_text.yview_moveto(0)
    
    # ===== MACRO SNAPSHOT TAB =====
    
    def build_macro_tab(self):
        """Tab for viewing daily macro snapshots - global market context"""
        
        # Main container
        main_frame = tk.Frame(self.macro_tab, bg='#1a1a2e')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        header = tk.Frame(main_frame, bg='#1a1a2e')
        header.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(header, text="🌍 MACRO SNAPSHOTS", font=('Arial', 16, 'bold'),
                bg='#1a1a2e', fg='#ffd700').pack(side=tk.LEFT)
        
        tk.Button(header, text="🔄 Capture Today", command=self.capture_macro_now,
                 bg='#4ecdc4', fg='black', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(header, text="📊 Refresh List", command=self.load_macro_list,
                 bg='#666', fg='white', font=('Arial', 10)).pack(side=tk.RIGHT, padx=5)
        
        # Description
        tk.Label(main_frame, 
                text="Daily market context: sectors, commodities, global indices, and macro news keywords",
                bg='#1a1a2e', fg='#888', font=('Arial', 9)).pack(anchor=tk.W)
        
        # Split view: Left = date list, Right = details
        content_frame = tk.Frame(main_frame, bg='#1a1a2e')
        content_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Left panel - Date list
        left_frame = tk.Frame(content_frame, bg='#0d0d1a', width=200)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_frame.pack_propagate(False)
        
        tk.Label(left_frame, text="📅 Snapshot Dates", font=('Arial', 11, 'bold'),
                bg='#0d0d1a', fg='#4ecdc4').pack(pady=10)
        
        # Listbox for dates
        self.macro_date_listbox = tk.Listbox(left_frame, bg='#1e1e2e', fg='#e0e0e0',
                                              font=('Arial', 10), selectbackground='#4ecdc4',
                                              selectforeground='black', relief=tk.FLAT)
        self.macro_date_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.macro_date_listbox.bind('<<ListboxSelect>>', self.on_macro_date_select)
        
        # Right panel - Snapshot details
        right_frame = tk.Frame(content_frame, bg='#1e1e2e')
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.macro_details_text = tk.Text(right_frame, bg='#1e1e2e', fg='#e0e0e0',
                                          font=('Consolas', 10), wrap=tk.WORD,
                                          padx=15, pady=15, relief=tk.FLAT)
        self.macro_details_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure text tags
        self.macro_details_text.tag_configure('header', font=('Arial', 14, 'bold'), foreground='#ffd700')
        self.macro_details_text.tag_configure('section', font=('Arial', 11, 'bold'), foreground='#4ecdc4')
        self.macro_details_text.tag_configure('positive', foreground='#00ff88')
        self.macro_details_text.tag_configure('negative', foreground='#ff6b6b')
        self.macro_details_text.tag_configure('neutral', foreground='#e0e0e0')
        self.macro_details_text.tag_configure('warning', foreground='#ffaa00')
        
        # Load macro list on tab creation
        self.root.after(100, self.load_macro_list)
    
    def load_macro_list(self):
        """Load list of all macro snapshots from database"""
        self.macro_date_listbox.delete(0, tk.END)
        
        try:
            db_path = Path(__file__).parent / "ml_insights.db"
            if not db_path.exists():
                self.macro_date_listbox.insert(tk.END, "No snapshots yet")
                return
            
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            
            # Check if table exists
            c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='macro_snapshots'")
            if not c.fetchone():
                self.macro_date_listbox.insert(tk.END, "No snapshots yet")
                conn.close()
                return
            
            # Get all dates, newest first
            c.execute("SELECT date, macro_sentiment FROM macro_snapshots ORDER BY date DESC")
            rows = c.fetchall()
            conn.close()
            
            if not rows:
                self.macro_date_listbox.insert(tk.END, "No snapshots yet")
                return
            
            for date, sentiment in rows:
                emoji = "🟢" if sentiment == "BULLISH" else ("🔴" if sentiment == "BEARISH" else "⚪")
                self.macro_date_listbox.insert(tk.END, f"{emoji} {date}")
                
        except Exception as e:
            self.macro_date_listbox.insert(tk.END, f"Error: {e}")
    
    def on_macro_date_select(self, event):
        """When user clicks a date, show that snapshot's details"""
        selection = self.macro_date_listbox.curselection()
        if not selection:
            return
        
        item = self.macro_date_listbox.get(selection[0])
        # Extract date from "🟢 2026-02-03" format
        date = item.split(' ', 1)[1] if ' ' in item else item
        
        self.display_macro_snapshot(date)
    
    def display_macro_snapshot(self, date):
        """Display full details of a macro snapshot"""
        self.macro_details_text.config(state=tk.NORMAL)
        self.macro_details_text.delete('1.0', tk.END)
        
        try:
            db_path = Path(__file__).parent / "ml_insights.db"
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row  # Use row factory for column names
            c = conn.cursor()
            
            c.execute("SELECT * FROM macro_snapshots WHERE date = ?", (date,))
            row = c.fetchone()
            conn.close()
            
            if not row:
                self.macro_details_text.insert(tk.END, f"No data for {date}")
                self.macro_details_text.config(state=tk.DISABLED)
                return
            
            # Access by column name (more robust)
            data = {
                'date': row['date'],
                'timestamp': row['timestamp'],
                'spy_price': row['spy_price'],
                'spy_change_1d': row['spy_change_1d'],
                'spy_change_5d': row['spy_change_5d'],
                'vix_level': row['vix_level'],
                'xlf_change': row['xlf_change'],
                'xle_change': row['xle_change'],
                'xlk_change': row['xlk_change'],
                'xlv_change': row['xlv_change'],
                'xli_change': row['xli_change'],
                'xlp_change': row['xlp_change'],
                'xly_change': row['xly_change'],
                'xlb_change': row['xlb_change'],
                'xlu_change': row['xlu_change'],
                'xlre_change': row['xlre_change'],
                'gold_change': row['gold_change'],
                'silver_change': row['silver_change'],
                'oil_change': row['oil_change'],
                'nat_gas_change': row['nat_gas_change'],
                'treasury_change': row['treasury_change'],
                'emerging_change': row['emerging_change'],
                'china_change': row['china_change'],
                'japan_change': row['japan_change'],
                'macro_keywords': row['macro_keywords'],
                'macro_events': row['macro_events'],
                'headlines_json': row['headlines_json'] if 'headlines_json' in row.keys() else None,
                'macro_sentiment': row['macro_sentiment'],
                # New binary tag columns
                'binary_tags': row['binary_tags'] if 'binary_tags' in row.keys() else None,
                'tagged_headlines': row['tagged_headlines'] if 'tagged_headlines' in row.keys() else None,
                'untagged_headlines': row['untagged_headlines'] if 'untagged_headlines' in row.keys() else None,
            }
            
            # Header
            sentiment = data.get('macro_sentiment', 'NEUTRAL')
            emoji = "🟢" if sentiment == "BULLISH" else ("🔴" if sentiment == "BEARISH" else "⚪")
            self.macro_details_text.insert(tk.END, f"🌍 MACRO SNAPSHOT - {date}\n", 'header')
            self.macro_details_text.insert(tk.END, f"Captured: {data.get('timestamp', 'N/A')}\n\n")
            
            # Overall Sentiment
            self.macro_details_text.insert(tk.END, "OVERALL SENTIMENT\n", 'section')
            tag = 'positive' if sentiment == 'BULLISH' else ('negative' if sentiment == 'BEARISH' else 'neutral')
            self.macro_details_text.insert(tk.END, f"  {emoji} {sentiment}\n\n", tag)
            
            # Binary Tags (Entity+Action patterns detected)
            binary_tags = data.get('binary_tags')
            if binary_tags:
                self.macro_details_text.insert(tk.END, "🎯 MACRO SIGNALS (ML Binary Tags)\n", 'section')
                try:
                    tags_list = json.loads(binary_tags) if isinstance(binary_tags, str) else binary_tags
                    
                    # Group tags by category for cleaner display
                    tag_categories = {
                        'Fed/Monetary': ['fed_hawkish', 'fed_dovish', 'rate_hike_signal', 'rate_cut_signal', 'qt_tightening', 'qe_expansion'],
                        'Inflation': ['inflation_hot', 'inflation_cool', 'cpi_above_expect', 'cpi_below_expect'],
                        'Geopolitical': ['russia_escalate', 'russia_deescalate', 'china_tariff_impose', 'china_tariff_ease', 'mideast_conflict', 'sanctions_new'],
                        'Energy': ['oil_supply_cut', 'oil_supply_increase', 'opec_cut', 'opec_increase'],
                        'Economy': ['recession_fear', 'recession_ease', 'gdp_beat', 'gdp_miss', 'jobs_strong', 'jobs_weak'],
                        'Financial': ['bank_crisis', 'bank_stable', 'yield_spike', 'yield_drop', 'credit_tighten', 'credit_ease'],
                        'Sentiment': ['risk_on', 'risk_off', 'volatility_spike'],
                        'Crisis': ['disaster_major', 'pandemic_outbreak', 'terror_attack', 'supply_chain_disrupt'],
                    }
                    
                    # Display active tags grouped
                    for cat_name, cat_tags in tag_categories.items():
                        active_in_cat = [t for t in tags_list if t in cat_tags]
                        if active_in_cat:
                            # Color code by sentiment
                            bearish_tags = ['fed_hawkish', 'rate_hike_signal', 'inflation_hot', 'russia_escalate', 
                                           'china_tariff_impose', 'oil_supply_cut', 'recession_fear', 'bank_crisis',
                                           'yield_spike', 'risk_off', 'volatility_spike', 'disaster_major', 
                                           'pandemic_outbreak', 'terror_attack', 'mideast_conflict']
                            
                            self.macro_details_text.insert(tk.END, f"  {cat_name}: ", 'neutral')
                            for i, t in enumerate(active_in_cat):
                                color = 'negative' if t in bearish_tags else 'positive'
                                separator = ", " if i < len(active_in_cat) - 1 else ""
                                self.macro_details_text.insert(tk.END, f"{t}{separator}", color)
                            self.macro_details_text.insert(tk.END, "\n")
                    
                    self.macro_details_text.insert(tk.END, f"\n  Total: {len(tags_list)} active signals\n\n", 'neutral')
                except Exception as e:
                    self.macro_details_text.insert(tk.END, f"  {binary_tags}\n\n")
            
            # Tagged Headlines (with pattern matches)
            tagged_headlines = data.get('tagged_headlines')
            if tagged_headlines:
                self.macro_details_text.insert(tk.END, "📰 TAGGED HEADLINES\n", 'section')
                try:
                    tagged_list = json.loads(tagged_headlines) if isinstance(tagged_headlines, str) else tagged_headlines
                    for item in tagged_list[:10]:  # Show top 10
                        tags_str = ", ".join(item.get('tags', []))
                        headline = item.get('headline', '')[:80]
                        self.macro_details_text.insert(tk.END, f"  [{tags_str}]\n", 'warning')
                        self.macro_details_text.insert(tk.END, f"    {headline}\n", 'neutral')
                except:
                    pass
                self.macro_details_text.insert(tk.END, "\n")
            
            # Market
            self.macro_details_text.insert(tk.END, "📈 MARKET\n", 'section')
            spy_1d = data.get('spy_change_1d') or 0
            spy_5d = data.get('spy_change_5d') or 0
            vix = data.get('vix_level') or 0
            self.macro_details_text.insert(tk.END, f"  SPY: ${data.get('spy_price', 'N/A')}\n")
            self.macro_details_text.insert(tk.END, f"  1-Day Change: {'+' if spy_1d >= 0 else ''}{spy_1d:.2f}%\n", 
                                           'positive' if spy_1d >= 0 else 'negative')
            self.macro_details_text.insert(tk.END, f"  5-Day Change: {'+' if spy_5d >= 0 else ''}{spy_5d:.2f}%\n",
                                           'positive' if spy_5d >= 0 else 'negative')
            vix_tag = 'negative' if vix > 25 else ('warning' if vix > 20 else 'positive')
            self.macro_details_text.insert(tk.END, f"  VIX: {vix:.1f}\n\n", vix_tag)
            
            # Sectors
            self.macro_details_text.insert(tk.END, "📊 SECTOR ETFS (5-Day Change)\n", 'section')
            sectors = [
                ('XLF - Financials', data.get('xlf_change')),
                ('XLE - Energy', data.get('xle_change')),
                ('XLK - Technology', data.get('xlk_change')),
                ('XLV - Healthcare', data.get('xlv_change')),
                ('XLI - Industrials', data.get('xli_change')),
                ('XLP - Consumer Staples', data.get('xlp_change')),
                ('XLY - Consumer Disc.', data.get('xly_change')),
                ('XLB - Materials', data.get('xlb_change')),
                ('XLU - Utilities', data.get('xlu_change')),
                ('XLRE - Real Estate', data.get('xlre_change')),
            ]
            # Sort by change
            sectors.sort(key=lambda x: x[1] or 0, reverse=True)
            for name, change in sectors:
                if change is not None:
                    tag = 'positive' if change >= 0 else 'negative'
                    self.macro_details_text.insert(tk.END, f"  {name}: {'+' if change >= 0 else ''}{change:.2f}%\n", tag)
            self.macro_details_text.insert(tk.END, "\n")
            
            # Commodities
            self.macro_details_text.insert(tk.END, "🛢️ COMMODITIES (5-Day Change)\n", 'section')
            commodities = [
                ('Gold (GLD)', data.get('gold_change')),
                ('Silver (SLV)', data.get('silver_change')),
                ('Oil (USO)', data.get('oil_change')),
                ('Natural Gas (UNG)', data.get('nat_gas_change')),
                ('Treasury 20yr (TLT)', data.get('treasury_change')),
            ]
            for name, change in commodities:
                if change is not None:
                    tag = 'positive' if change >= 0 else 'negative'
                    self.macro_details_text.insert(tk.END, f"  {name}: {'+' if change >= 0 else ''}{change:.2f}%\n", tag)
            self.macro_details_text.insert(tk.END, "\n")
            
            # Global
            self.macro_details_text.insert(tk.END, "🌐 GLOBAL INDICES (5-Day Change)\n", 'section')
            global_indices = [
                ('Emerging Markets (EEM)', data.get('emerging_change')),
                ('China (FXI)', data.get('china_change')),
                ('Japan (EWJ)', data.get('japan_change')),
            ]
            for name, change in global_indices:
                if change is not None:
                    tag = 'positive' if change >= 0 else 'negative'
                    self.macro_details_text.insert(tk.END, f"  {name}: {'+' if change >= 0 else ''}{change:.2f}%\n", tag)
            self.macro_details_text.insert(tk.END, "\n")
            
            # Macro Events
            events = data.get('macro_events')
            if events:
                self.macro_details_text.insert(tk.END, "⚠️ MACRO EVENTS DETECTED\n", 'section')
                try:
                    event_list = json.loads(events) if isinstance(events, str) else events
                    for event in event_list:
                        self.macro_details_text.insert(tk.END, f"  • {event}\n", 'warning')
                except:
                    self.macro_details_text.insert(tk.END, f"  {events}\n")
            
            # Headlines by category (much more useful than raw keywords)
            headlines_json = data.get('headlines_json')
            if headlines_json:
                self.macro_details_text.insert(tk.END, "\n📰 NEWS HEADLINES BY TOPIC\n", 'section')
                try:
                    headlines_dict = json.loads(headlines_json) if isinstance(headlines_json, str) else headlines_json
                    for category, headline_list in headlines_dict.items():
                        self.macro_details_text.insert(tk.END, f"\n  ⚠️ {category.upper()}\n", 'warning')
                        for headline in headline_list[:5]:  # Show up to 5 per category
                            self.macro_details_text.insert(tk.END, f"    • {headline}\n", 'neutral')
                except:
                    self.macro_details_text.insert(tk.END, f"  {headlines_json}\n")
            else:
                # Fallback to old keyword display for older snapshots
                keywords = data.get('macro_keywords')
                if keywords:
                    self.macro_details_text.insert(tk.END, "\n📰 NEWS KEYWORDS\n", 'section')
                    try:
                        kw_dict = json.loads(keywords) if isinstance(keywords, str) else keywords
                        for category, words in kw_dict.items():
                            unique_words = list(set(words))
                            self.macro_details_text.insert(tk.END, f"  {category}: {', '.join(unique_words)}\n", 'neutral')
                    except:
                        self.macro_details_text.insert(tk.END, f"  {keywords}\n")
            
            # Untagged Headlines (passed relevance filter but no pattern match)
            untagged = data.get('untagged_headlines')
            if untagged:
                self.macro_details_text.insert(tk.END, "\n🔍 UNTAGGED QUEUE (needs patterns)\n", 'section')
                try:
                    untagged_list = json.loads(untagged) if isinstance(untagged, str) else untagged
                    for headline in untagged_list[:8]:
                        self.macro_details_text.insert(tk.END, f"  • {headline[:75]}...\n", 'neutral')
                    if len(untagged_list) > 8:
                        self.macro_details_text.insert(tk.END, f"  ... and {len(untagged_list) - 8} more\n", 'neutral')
                except:
                    pass
            
        except Exception as e:
            self.macro_details_text.insert(tk.END, f"Error loading snapshot: {e}")
        
        self.macro_details_text.config(state=tk.DISABLED)
    
    def capture_macro_now(self):
        """Manually capture today's macro snapshot"""
        self.status.config(text="📊 Capturing macro snapshot...")
        
        def capture():
            try:
                snapshot = MacroSnapshot.capture_snapshot()
                if snapshot.get('status') == 'new':
                    msg = f"✅ New snapshot captured for {snapshot.get('date')}"
                else:
                    msg = f"ℹ️ Snapshot already exists for {snapshot.get('date')}"
                
                self.root.after(0, lambda: self.status.config(text=msg))
                self.root.after(0, self.load_macro_list)
                
                # Show the new snapshot
                if snapshot.get('date'):
                    self.root.after(100, lambda: self.display_macro_snapshot(snapshot.get('date')))
            except Exception as e:
                self.root.after(0, lambda: self.status.config(text=f"❌ Error: {e}"))
        
        threading.Thread(target=capture, daemon=True).start()

    # ===== BREAKOUT TAB =====
    
    def build_breakout_tab(self):
        """Tab dedicated to finding breakout potential stocks"""
        
        # Top controls
        top = tk.Frame(self.breakout_tab, bg='#2d2d2d')
        top.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(top, text="🔥 BREAKOUT HUNTER", font=('Arial', 14, 'bold'),
                bg='#2d2d2d', fg='#ff6600').pack(side=tk.LEFT)
        
        tk.Button(top, text="📝 Log to Tracker", command=self.manual_log_to_tracker,
                 bg='#4ecdc4', fg='black', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="📂 Browse Scans", command=lambda: self.browse_scan_history('breakout'),
                 bg='#666699', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="🔍 Hunt Breakouts", command=self.hunt_breakouts,
                 bg='#ff6600', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="⚡ Quick Scan (50)", command=self.quick_breakout_scan,
                 bg='#ffaa00', fg='black', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="📊 Scan My Watchlist", command=self.scan_watchlist_breakouts,
                 bg='#00d4ff', fg='black').pack(side=tk.RIGHT, padx=5)
        
        # Description
        desc = tk.Label(self.breakout_tab, 
                       text="Finds stocks showing multiple breakout signals across all data sources",
                       bg='#2d2d2d', fg='#888')
        desc.pack(anchor=tk.W, padx=10)
        
        # Breakout criteria legend
        legend_frame = tk.Frame(self.breakout_tab, bg='#3d3d3d')
        legend_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(legend_frame, text="BREAKOUT SIGNALS WE LOOK FOR:", font=('Arial', 9, 'bold'),
                bg='#3d3d3d', fg='white').pack(anchor=tk.W, padx=5, pady=2)
        
        signals_text = ("📊 Volume Surge (1.5x+)  |  📈 Near 52-Week High  |  🔥 Strong Momentum (+10% in 2 weeks)\n"
                       "↗️ Bullish MA Cross  |  🟢 Insider Buying  |  🚀 High Short Squeeze Potential\n"
                       "📉 RSI Oversold Bounce  |  🎯 Analyst Upside 20%+  |  🏦 Institutional Buying")
        tk.Label(legend_frame, text=signals_text, bg='#3d3d3d', fg='#00ff88', 
                font=('Arial', 8)).pack(anchor=tk.W, padx=5, pady=2)
        
        # Results table - breakouts only
        columns = ('rank', 'ticker', 'price', 'score', 'macro', 'signals', 'risk')
        self.breakout_tree = ttk.Treeview(self.breakout_tab, columns=columns, show='headings', height=12)
        
        self.breakout_tree.heading('rank', text='#')
        self.breakout_tree.heading('ticker', text='Ticker')
        self.breakout_tree.heading('price', text='Price')
        self.breakout_tree.heading('score', text='Score (ML)')
        self.breakout_tree.heading('macro', text='📰 Macro')
        self.breakout_tree.heading('signals', text='Key Signals')
        self.breakout_tree.heading('risk', text='Risk')
        
        self.breakout_tree.column('rank', width=40)
        self.breakout_tree.column('ticker', width=70)
        self.breakout_tree.column('price', width=70)
        self.breakout_tree.column('score', width=110)
        self.breakout_tree.column('macro', width=80)
        self.breakout_tree.column('signals', width=280)
        self.breakout_tree.column('risk', width=70)
        
        self.breakout_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Bind double-click to add to watchlist
        self.breakout_tree.bind('<Double-1>', self.add_breakout_to_watchlist)
        self.breakout_tree.bind('<<TreeviewSelect>>', self.show_breakout_details)
        
        # Details area
        tk.Label(self.breakout_tab, text="📋 BREAKOUT ANALYSIS (click a stock above)", 
                bg='#2d2d2d', fg='#888').pack(anchor=tk.W, padx=10)
        
        self.breakout_details = tk.Text(self.breakout_tab, height=10, bg='#3d3d3d', fg='white', wrap=tk.WORD)
        self.breakout_details.pack(fill=tk.X, padx=10, pady=5)
        
        # Store breakout results
        self.breakout_results = []
    
    def build_prebreakout_tab(self):
        """Tab dedicated to finding stocks setting up for breakout - NOT YET breaking out"""
        
        # Top controls
        top = tk.Frame(self.prebreakout_tab, bg='#2d2d2d')
        top.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(top, text="🎯 PRE-BREAKOUT SCANNER", font=('Arial', 14, 'bold'),
                bg='#2d2d2d', fg='#9966ff').pack(side=tk.LEFT)
        
        tk.Button(top, text="📝 Log to Tracker", command=self.prebreakout_log_to_tracker,
                 bg='#4ecdc4', fg='black', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="📂 Browse Scans", command=lambda: self.browse_scan_history('prebreakout'),
                 bg='#666699', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="🎯 Full Scan (800+)", command=self.hunt_prebreakouts,
                 bg='#9966ff', fg='white', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="⚡ Quick Scan (50)", command=self.quick_prebreakout_scan,
                 bg='#ff9966', fg='black', font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="📊 Scan My Watchlist", command=self.scan_watchlist_prebreakouts,
                 bg='#00d4ff', fg='black').pack(side=tk.RIGHT, padx=5)
        
        # ML Filter for pre-breakout
        pb_filter_frame = tk.Frame(top, bg='#2d2d2d')
        pb_filter_frame.pack(side=tk.RIGHT, padx=15)
        
        self.pb_filter_ml_var = tk.BooleanVar(value=False)  # OFF by default - so all stocks get tracked
        tk.Checkbutton(pb_filter_frame, text="🧠 ML ≥",
                      variable=self.pb_filter_ml_var,
                      bg='#2d2d2d', fg='#00ff88', 
                      selectcolor='#3d3d3d',
                      font=('Arial', 9)).pack(side=tk.LEFT)
        
        self.pb_ml_threshold_var = tk.StringVar(value="50")
        ttk.Combobox(pb_filter_frame, textvariable=self.pb_ml_threshold_var,
                     values=["40", "50", "60", "70"], 
                     width=4, state="readonly").pack(side=tk.LEFT, padx=2)
        
        # Description
        desc = tk.Label(self.prebreakout_tab, 
                       text="Finds stocks showing early setup patterns BEFORE breakout - get in early!",
                       bg='#2d2d2d', fg='#888')
        desc.pack(anchor=tk.W, padx=10)
        
        # Pre-breakout criteria legend
        legend_frame = tk.Frame(self.prebreakout_tab, bg='#3d3d3d')
        legend_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(legend_frame, text="PRE-BREAKOUT SIGNALS WE LOOK FOR:", font=('Arial', 9, 'bold'),
                bg='#3d3d3d', fg='white').pack(anchor=tk.W, padx=5, pady=2)
        
        signals_text = ("📊 Consolidation Pattern  |  📈 Approaching Resistance  |  🔥 Building Volume\n"
                       "↗️ Tightening Range  |  🟢 Accumulation Signs  |  🚀 Coiling for Breakout\n"
                       "📉 RSI Mid-Range  |  🎯 Near Key Levels  |  🏦 Quiet Institutional Activity")
        tk.Label(legend_frame, text=signals_text, bg='#3d3d3d', fg='#9966ff', 
                font=('Arial', 8)).pack(anchor=tk.W, padx=5, pady=2)
        
        # Results table - pre-breakouts (macro captured for ML, not displayed)
        columns = ('rank', 'ticker', 'price', 'score', 'signals', 'risk')
        self.prebreakout_tree = ttk.Treeview(self.prebreakout_tab, columns=columns, show='headings', height=12)
        
        self.prebreakout_tree.heading('rank', text='#')
        self.prebreakout_tree.heading('ticker', text='Ticker')
        self.prebreakout_tree.heading('price', text='Price')
        self.prebreakout_tree.heading('score', text='Score (ML)')
        self.prebreakout_tree.heading('signals', text='Key Signals')
        self.prebreakout_tree.heading('risk', text='Risk')
        
        self.prebreakout_tree.column('rank', width=40)
        self.prebreakout_tree.column('ticker', width=80)
        self.prebreakout_tree.column('price', width=80)
        self.prebreakout_tree.column('score', width=120)
        self.prebreakout_tree.column('signals', width=350)
        self.prebreakout_tree.column('risk', width=70)
        
        self.prebreakout_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Bind double-click to add to watchlist
        self.prebreakout_tree.bind('<Double-1>', self.add_prebreakout_to_watchlist)
        self.prebreakout_tree.bind('<<TreeviewSelect>>', self.show_prebreakout_details)
        
        # Details area
        tk.Label(self.prebreakout_tab, text="📋 PRE-BREAKOUT ANALYSIS (click a stock above)", 
                bg='#2d2d2d', fg='#888').pack(anchor=tk.W, padx=10)
        
        self.prebreakout_details = tk.Text(self.prebreakout_tab, height=10, bg='#3d3d3d', fg='white', wrap=tk.WORD)
        self.prebreakout_details.pack(fill=tk.X, padx=10, pady=5)
        
        # Store pre-breakout results
        self.prebreakout_results = []
    
    def hunt_prebreakouts(self):
        """Hunt for stocks SETTING UP for breakout - consolidating, quiet, ready to move"""
        self.status.config(text="🎯 Hunting pre-breakout setups from 6000+ stocks...")
        self.prebreakout_tree.delete(*self.prebreakout_tree.get_children())
        self.prebreakout_results = []
        
        # Capture macro snapshot at scan start
        try:
            macro = MacroSnapshot.capture_snapshot()
            self.current_macro_snapshot = macro
            if macro.get('status') == 'new':
                print(f"📊 New macro snapshot captured: {macro.get('macro_sentiment', 'N/A')} sentiment")
        except Exception as e:
            print(f"Macro snapshot error: {e}")
            self.current_macro_snapshot = None
        
        def hunt():
            candidates = set()
            
            # SOURCE 1: Stock Universe (6400+ stocks!)
            try:
                from stock_universe import StockUniverse
                universe = StockUniverse()
                # Get stocks from all categories
                for category in ['small_cap', 'mid_cap', 'large_cap', 'tech', 'biotech', 'micro_cap']:
                    cat_stocks = universe.categories.get(category, [])
                    candidates.update(cat_stocks)
                self.root.after(0, lambda: self.status.config(
                    text=f"📊 Universe: {len(candidates)} stocks loaded"))
            except Exception as e:
                print(f"Universe error: {e}")
            
            # SOURCE 2: Cache (add any we already have data for)
            cache_dir = Path(__file__).parent.parent / 'cache'
            if not cache_dir.exists():
                cache_dir = Path(__file__).parent / 'cache'
            
            if cache_dir.exists():
                json_files = list(cache_dir.glob('*.json'))
                for f in json_files:
                    ticker = f.stem
                    if '.' not in ticker:
                        candidates.add(ticker)
            
            # SOURCE 3: Finviz - LOW volatility stocks (opposite of breakout scan!)
            self.root.after(0, lambda: self.status.config(
                text=f"🌐 Adding Finviz consolidating stocks... ({len(candidates)} so far)"))
            try:
                # Stocks with low volatility, not already overbought
                url = "https://finviz.com/screener.ashx?v=111&f=cap_smallover,sh_avgvol_o100,sh_price_u50,ta_rsi_nos&r=1"
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                resp = requests.get(url, headers=headers, timeout=15)
                soup = BeautifulSoup(resp.content, 'html.parser')
                
                for link in soup.find_all('a', class_='screener-link-primary'):
                    ticker = link.text.strip()
                    if ticker and len(ticker) <= 5 and ticker.isalpha():
                        candidates.add(ticker)
                
                # Page 2
                url2 = "https://finviz.com/screener.ashx?v=111&f=cap_smallover,sh_avgvol_o100,sh_price_u50,ta_rsi_nos&r=21"
                resp2 = requests.get(url2, headers=headers, timeout=15)
                soup2 = BeautifulSoup(resp2.content, 'html.parser')
                for link in soup2.find_all('a', class_='screener-link-primary'):
                    ticker = link.text.strip()
                    if ticker and len(ticker) <= 5 and ticker.isalpha():
                        candidates.add(ticker)
            except Exception as e:
                print(f"Finviz error: {e}")
            
            # SOURCE 3: Removed - StockUniverse (SOURCE 1) already provides 6400+ stocks
            # including all S&P 500, NASDAQ 100, growth stocks, etc.
            
            self.root.after(0, lambda c=len(candidates): self.status.config(
                text=f"🎯 Scanning {c} stocks for pre-breakout setups..."))
            
            # Shuffle and analyze
            import random
            candidate_list = list(candidates)
            random.shuffle(candidate_list)
            
            total = len(candidate_list)  # Scan ALL candidates
            
            # Analyze for PRE-BREAKOUT patterns (different criteria!)
            setups = []
            for i, ticker in enumerate(candidate_list[:total]):
                try:
                    result = self.analyze_prebreakout_stock(ticker)
                    if result and result['setup_score'] >= 15:  # Widened threshold for more candidates
                        setups.append(result)
                    
                    if i % 5 == 0:
                        self.root.after(0, lambda t=ticker, n=i+1, tot=total, s=len(setups): 
                                       self.status.config(text=f"Scanning {t}... ({n}/{tot}) - Found {s} setups"))
                except:
                    pass
            
            # Sort by setup score
            setups.sort(key=lambda x: x['setup_score'], reverse=True)
            self.prebreakout_results = setups[:100]  # Top 100 setups
            
            # Update UI
            self.root.after(0, self.display_prebreakouts)
            # Auto-log to tracker
            self.root.after(500, lambda: self.auto_log_scan_to_tracker('prebreakout'))
        
        threading.Thread(target=hunt, daemon=True).start()
    
    def quick_prebreakout_scan(self):
        """Quick pre-breakout scan - randomly selects 50 stocks from the full 6000+ universe"""
        import random
        
        self.status.config(text="⚡ Quick pre-breakout scan starting...")
        self.prebreakout_tree.delete(*self.prebreakout_tree.get_children())
        self.prebreakout_results = []
        
        # Pull from the full 6000+ stock universe
        candidates = set()
        try:
            from stock_universe import StockUniverse
            universe = StockUniverse()
            for category in universe.categories:
                candidates.update(universe.categories[category])
        except Exception as e:
            print(f"Universe error: {e}")
        
        # Also add cached stocks
        from pathlib import Path
        cache_dir = Path(__file__).parent.parent / 'cache'
        if not cache_dir.exists():
            cache_dir = Path(__file__).parent / 'cache'
        if cache_dir.exists():
            for f in cache_dir.glob('*.json'):
                ticker = f.stem
                if '.' not in ticker and ticker.isalpha():
                    candidates.add(ticker)
        
        if not candidates:
            self.status.config(text="❌ No stocks found in universe")
            return
        
        # Randomly select 50 from full universe
        unique_stocks = list(candidates)
        quick_list = random.sample(unique_stocks, min(50, len(unique_stocks)))
        
        self.status.config(text=f"⚡ Scanning 50 random stocks from {len(unique_stocks)} universe...")
        
        def scan():
            setups = []
            total = len(quick_list)
            
            for i, ticker in enumerate(quick_list):
                try:
                    result = self.analyze_prebreakout_stock(ticker)
                    if result and result['setup_score'] >= 15:
                        setups.append(result)
                    
                    if i % 5 == 0:
                        self.root.after(0, lambda t=ticker, n=i+1, tot=total, s=len(setups): 
                                       self.status.config(text=f"⚡ Quick scan: {t}... ({n}/{tot}) - Found {s} setups"))
                except:
                    pass
            
            # Sort by setup score
            setups.sort(key=lambda x: x['setup_score'], reverse=True)
            self.prebreakout_results = setups[:100]
            
            # Update UI
            self.root.after(0, self.display_prebreakouts)
            self.root.after(0, lambda: self.status.config(text=f"⚡ Quick scan complete! Found {len(self.prebreakout_results)} setups"))
            # Auto-log to tracker
            self.root.after(500, lambda: self.auto_log_scan_to_tracker('prebreakout'))
        
        threading.Thread(target=scan, daemon=True).start()
    
    def analyze_prebreakout_stock(self, ticker):
        """Analyze a stock for PRE-BREAKOUT setup signals (consolidation, quiet accumulation)"""
        
        # === SOURCE 1: YAHOO FINANCE ===
        stock = yf_limiter.get_ticker(ticker)
        hist = stock.history(period="3mo")
        info = stock.info
        
        if hist.empty or len(hist) < 30:
            return None
        
        price = hist['Close'].iloc[-1]
        
        # === PRE-BREAKOUT SIGNALS (Different from breakout!) ===
        signals = []
        setup_score = 0
        criteria_met = []  # Track which specific criteria triggered
        
        # 1. TIGHT RANGE / CONSOLIDATION (price range shrinking)
        if len(hist) >= 20:
            range_10d = (hist['High'].iloc[-10:].max() - hist['Low'].iloc[-10:].min()) / price * 100
            range_20d = (hist['High'].iloc[-20:].max() - hist['Low'].iloc[-20:].min()) / price * 100
            
            if range_10d < 8:  # Less than 8% range in 10 days = tight
                signals.append(f"📊 Tight range ({range_10d:.1f}%)")
                setup_score += 15
                criteria_met.append(f"tight_range_10d<8%:{range_10d:.1f}")
            
            if range_10d < range_20d * 0.7:  # Range contracting
                signals.append("🔧 Range contracting")
                setup_score += 10
                criteria_met.append("range_contracting:70%")
        
        # 2. VOLUME DRYING UP (quiet accumulation)
        avg_vol_20 = hist['Volume'].iloc[-20:].mean()
        recent_vol = hist['Volume'].iloc[-5:].mean()
        if avg_vol_20 > 0:
            vol_ratio = recent_vol / avg_vol_20
            if vol_ratio < 0.6:  # Volume below 60% of average = quiet
                signals.append(f"🤫 Quiet volume ({vol_ratio:.1f}x)")
                setup_score += 15
                criteria_met.append(f"quiet_volume<60%:{vol_ratio:.2f}")
            elif vol_ratio < 0.8:
                signals.append(f"📉 Low volume ({vol_ratio:.1f}x)")
                setup_score += 8
                criteria_met.append(f"low_volume<80%:{vol_ratio:.2f}")
        
        # 3. NEAR 52-WEEK HIGH BUT NOT BREAKING (approaching resistance)
        high_52 = info.get('fiftyTwoWeekHigh', 0)
        low_52 = info.get('fiftyTwoWeekLow', 0)
        if high_52 and low_52:
            pct_from_high = (high_52 - price) / high_52 * 100
            if 5 <= pct_from_high <= 15:  # 5-15% below high = approaching
                signals.append(f"📈 {pct_from_high:.0f}% from 52w high")
                setup_score += 15
                criteria_met.append(f"near_52w_high:5-15%:{pct_from_high:.1f}")
            
            # Price in upper half of 52-week range
            range_position = (price - low_52) / (high_52 - low_52) * 100 if high_52 != low_52 else 50
            if range_position >= 70:
                signals.append(f"⬆️ Upper range ({range_position:.0f}%)")
                setup_score += 10
                criteria_met.append(f"upper_range>=70%:{range_position:.0f}")
        
        # 4. HIGHER LOWS PATTERN (building pressure)
        if len(hist) >= 20:
            lows = hist['Low'].iloc[-20:]
            low_10d = lows.iloc[-10:].min()
            low_20d = lows.iloc[:10].min()
            if low_10d > low_20d * 1.02:  # Recent low is 2%+ higher
                signals.append("📐 Higher lows forming")
                setup_score += 15
                criteria_met.append("higher_lows:2%+")
        
        # 5. RSI MID-RANGE (not overbought, not oversold)
        if len(hist) >= 14:
            # Calculate RSI
            delta = hist['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs)).iloc[-1]
            
            if 40 <= rsi <= 60:
                signals.append(f"⚖️ RSI neutral ({rsi:.0f})")
                setup_score += 10
                criteria_met.append(f"rsi_neutral:40-60:{rsi:.0f}")
            elif 35 <= rsi <= 65:
                signals.append(f"📊 RSI balanced ({rsi:.0f})")
                setup_score += 5
                criteria_met.append(f"rsi_balanced:35-65:{rsi:.0f}")
        
        # 6. BOLLINGER BAND SQUEEZE (volatility compression)
        if len(hist) >= 20:
            sma20 = hist['Close'].rolling(20).mean()
            std20 = hist['Close'].rolling(20).std()
            bb_width = (std20 / sma20 * 100).iloc[-1]
            bb_width_avg = (std20 / sma20 * 100).iloc[-20:].mean()
            
            if bb_width < bb_width_avg * 0.7:  # Bands squeezing
                signals.append("🎯 Bollinger squeeze")
                setup_score += 15
                criteria_met.append("bollinger_squeeze:<70%")
            elif bb_width < bb_width_avg * 0.85:
                signals.append("📉 Volatility compressing")
                setup_score += 8
                criteria_met.append("volatility_compress:<85%")
        
        # 7. MOVING AVERAGES CONVERGING
        if len(hist) >= 50:
            ma20 = hist['Close'].iloc[-20:].mean()
            ma50 = hist['Close'].iloc[-50:].mean()
            ma_diff_pct = abs(ma20 - ma50) / ma50 * 100
            
            if ma_diff_pct < 3 and ma20 >= ma50:  # MAs close together, 20 above 50
                signals.append("↗️ MAs converging bullish")
                setup_score += 10
                criteria_met.append(f"ma_converging_bullish:<3%:{ma_diff_pct:.1f}")
            elif ma_diff_pct < 5:
                signals.append("➡️ MAs converging")
                setup_score += 5
                criteria_met.append(f"ma_converging:<5%:{ma_diff_pct:.1f}")
        
        # === SOURCE 2: INSIDER TRADING (quiet buying = accumulation) ===
        insider = self.insider.get_activity(ticker)
        if insider.get('buys', 0) > 0 and insider.get('sells', 0) == 0:
            signals.append(f"🟢 Insider buying ({insider['buys']} buys)")
            setup_score += 15
            criteria_met.append(f"insider_only_buys:{insider['buys']}")
        elif insider.get('buys', 0) > insider.get('sells', 0):
            signals.append("👔 Net insider buying")
            setup_score += 10
            criteria_met.append("insider_net_buying")
        
        # === SOURCE 3: FINVIZ DATA ===
        finviz_data = self.finviz.get_data(ticker)
        earnings = finviz_data.get('earnings')
        target_price = finviz_data.get('target')
        inst_trans = finviz_data.get('inst_trans')
        
        # Upcoming catalyst (earnings within ~4 weeks)
        if earnings:
            signals.append(f"📅 Earnings: {earnings}")
            setup_score += 10
            criteria_met.append(f"earnings_upcoming:{earnings}")
        
        # Analyst upside while consolidating
        if target_price and target_price > price * 1.15:
            upside = (target_price - price) / price * 100
            signals.append(f"🎯 Target +{upside:.0f}%")
            setup_score += 8
            criteria_met.append(f"analyst_upside:>15%:{upside:.1f}")
        
        # Institutional accumulation
        if inst_trans:
            try:
                inst_pct = float(inst_trans.replace('%', ''))
                if inst_pct > 0:
                    signals.append(f"🏦 Inst. accumulating +{inst_pct:.1f}%")
                    setup_score += 12
                    criteria_met.append(f"inst_accumulating:>0%:{inst_pct:.1f}")
            except: pass
        
        # === RISK ASSESSMENT ===
        risks = []
        risk_score = 0
        
        # Already extended (not a setup, already broke out)
        if len(hist) >= 10:
            pct_2w = (price - hist['Close'].iloc[-10]) / hist['Close'].iloc[-10] * 100
            if pct_2w > 15:
                risks.append(f"⚠️ Already up {pct_2w:.0f}%")
                risk_score += 20
        
        # High short interest (volatile)
        short_data = self.short.get_short_data(ticker)
        short_pct = short_data.get('short_percent', 0)
        if short_pct > 15:
            risks.append(f"🩳 High short {short_pct:.0f}%")
            risk_score += 15
        
        # Determine risk level
        if risk_score >= 30:
            risk_level = "⚠️ HIGH"
        elif risk_score >= 15:
            risk_level = "😐 MEDIUM"
        else:
            risk_level = "✅ LOW"
        
        # Get catalyst info
        catalyst = ""
        if earnings:
            catalyst = f"Earnings: {earnings}"
        elif finviz_data.get('news'):
            catalyst = finviz_data['news'][0][:30] + "..." if finviz_data['news'] else ""
        
        # === ML SCORING ===
        ml_score = None
        ml_reasons = []
        ml_warnings = []
        news_score = None
        combined_score = None
        macro_env = None
        try:
            # Convert signals to ML format
            ml_signals = []
            for s in signals:
                s_lower = s.lower()
                if '52w' in s_lower or '52-week' in s_lower or 'high' in s_lower:
                    ml_signals.append('Near 52-Week High')
                if 'vol' in s_lower or 'volume' in s_lower:
                    ml_signals.append('Volume Surge')
                if 'higher lows' in s_lower or 'above' in s_lower:
                    ml_signals.append('Above Moving Averages')
                if 'momentum' in s_lower or '2 weeks' in s_lower:
                    ml_signals.append('Strong Momentum')
                if 'rsi oversold' in s_lower:
                    ml_signals.append('RSI Oversold')
                elif 'rsi overbought' in s_lower:
                    ml_signals.append('RSI Overbought')
                elif 'rsi' in s_lower and ('sweet' in s_lower or '40-70' in s_lower or 'healthy' in s_lower or 'neutral' in s_lower or 'balanced' in s_lower):
                    ml_signals.append('RSI in Sweet Spot')
                if 'breakout' in s_lower or 'breaking' in s_lower or 'resistance' in s_lower:
                    ml_signals.append('Breakout Pattern')
            
            # Calculate MACD
            if len(hist) >= 26:
                close = hist['Close']
                ema12 = close.ewm(span=12, adjust=False).mean()
                ema26 = close.ewm(span=26, adjust=False).mean()
                macd_line = ema12 - ema26
                signal_line = macd_line.ewm(span=9, adjust=False).mean()
                if macd_line.iloc[-1] > signal_line.iloc[-1]:
                    ml_signals.append('MACD Bullish')
                else:
                    ml_signals.append('MACD Bearish')
            
            # Get sector/market cap
            sector = info.get('sector', '')
            market_cap_val = info.get('marketCap', 0)
            cap_size = 'LARGE' if market_cap_val > 10e9 else ('MID' if market_cap_val > 2e9 else 'SMALL')
            
            # Extract technical factors for ML
            rsi_val = finviz_data.get('rsi')
            vol_ratio = finviz_data.get('rel_volume')
            
            # Calculate volatility from hist if available
            volatility_val = None
            if len(hist) >= 20:
                daily_returns = hist['Close'].pct_change().dropna()
                volatility_val = daily_returns.std() * 100 * (252 ** 0.5)  # Annualized %
            
            ml_result = self.ml_scorer.score_stock(
                ticker, ml_signals, 
                sector=sector, 
                market_cap=cap_size,
                rsi=rsi_val,
                volatility=volatility_val,
                volume_ratio=vol_ratio,
                industry=info.get('industry')
            )
            if ml_result:
                ml_score = ml_result.get('ml_score')
                ml_reasons = ml_result.get('reasons', [])
                ml_warnings = ml_result.get('warnings', [])
                news_score = ml_result.get('news_score')
                combined_score = ml_result.get('combined_score')
                macro_env = ml_result.get('macro_environment')
        except Exception as e:
            print(f"Pre-breakout ML error for {ticker}: {e}")
        
        return {
            'ticker': ticker,
            'name': info.get('shortName', ticker),
            'price': price,
            'setup_score': setup_score,
            'signals': signals,
            'risks': risks,
            'risk_level': risk_level,
            'risk_score': risk_score,
            'catalyst': catalyst,
            'earnings': earnings,
            'high_52': high_52,
            'insider': insider,
            'short_pct': short_pct,
            'ml_score': ml_score,
            'ml_reasons': ml_reasons,
            'ml_warnings': ml_warnings,
            'news_score': news_score,
            'combined_score': combined_score,
            'macro_env': macro_env,
            'sector': info.get('sector', ''),
            'market_cap': 'LARGE' if info.get('marketCap', 0) > 10e9 else ('MID' if info.get('marketCap', 0) > 2e9 else 'SMALL'),
            'criteria_met': criteria_met  # List of criteria that qualified this stock
        }
    
    def browse_scan_history(self, scan_type='prebreakout'):
        """Show popup with all scan batches from predictions.db to browse/load."""
        try:
            db_path = Path(__file__).parent / "predictions.db"
            if not db_path.exists():
                messagebox.showinfo("No Data", "No scan history found. Run a scan first!")
                return
            
            conn = sqlite3.connect(str(db_path))
            c = conn.cursor()
            
            # Get batches matching scan type
            if scan_type == 'prebreakout':
                c.execute('''
                    SELECT b.id, b.batch_name, b.scan_datetime, b.stock_count, 
                           b.avg_breakout_score, b.source_type, b.requested_by,
                           (SELECT COUNT(*) FROM predictions p WHERE p.batch_id = b.id AND p.correct_1w IS NOT NULL) as has_outcomes,
                           (SELECT AVG(CASE WHEN p.correct_1w = 1 THEN 100.0 ELSE 0.0 END) FROM predictions p WHERE p.batch_id = b.id AND p.correct_1w IS NOT NULL) as accuracy
                    FROM batches b
                    WHERE b.source_type IN ('PRE-BREAKOUT', 'SCAN', 'CUSTOM_SCAN', 'IMPORTED')
                    ORDER BY b.scan_datetime DESC
                    LIMIT 50
                ''')
            else:
                c.execute('''
                    SELECT b.id, b.batch_name, b.scan_datetime, b.stock_count,
                           b.avg_breakout_score, b.source_type, b.requested_by,
                           (SELECT COUNT(*) FROM predictions p WHERE p.batch_id = b.id AND p.correct_1w IS NOT NULL) as has_outcomes,
                           (SELECT AVG(CASE WHEN p.correct_1w = 1 THEN 100.0 ELSE 0.0 END) FROM predictions p WHERE p.batch_id = b.id AND p.correct_1w IS NOT NULL) as accuracy
                    FROM batches b
                    WHERE b.source_type IN ('BREAKOUT', 'BREAKOUT_SCAN', 'SCAN', 'CUSTOM_SCAN', 'IMPORTED')
                    ORDER BY b.scan_datetime DESC
                    LIMIT 50
                ''')
            
            batches = c.fetchall()
            conn.close()
            
            if not batches:
                messagebox.showinfo("No History", f"No {scan_type} scan batches found.")
                return
            
            # Create popup window
            popup = tk.Toplevel(self.root)
            popup.title(f"📂 Scan History — {scan_type.upper()}")
            popup.geometry("750x500")
            popup.configure(bg='#1e1e1e')
            popup.transient(self.root)
            
            tk.Label(popup, text=f"📂 {scan_type.upper()} SCAN HISTORY", 
                    font=('Arial', 14, 'bold'), bg='#1e1e1e', fg='#00ff88').pack(pady=10)
            tk.Label(popup, text="Double-click a scan to load it into the display",
                    font=('Arial', 9), bg='#1e1e1e', fg='#888').pack()
            
            # Treeview
            cols = ('date', 'time', 'source', 'stocks', 'avg_score', 'outcomes', 'accuracy')
            tree = ttk.Treeview(popup, columns=cols, show='headings', height=18)
            
            tree.heading('date', text='Date')
            tree.heading('time', text='Time')
            tree.heading('source', text='Source')
            tree.heading('stocks', text='Stocks')
            tree.heading('avg_score', text='Avg Score')
            tree.heading('outcomes', text='Outcomes')
            tree.heading('accuracy', text='Accuracy')
            
            tree.column('date', width=90, anchor=tk.CENTER)
            tree.column('time', width=65, anchor=tk.CENTER)
            tree.column('source', width=120)
            tree.column('stocks', width=60, anchor=tk.CENTER)
            tree.column('avg_score', width=80, anchor=tk.CENTER)
            tree.column('outcomes', width=80, anchor=tk.CENTER)
            tree.column('accuracy', width=80, anchor=tk.CENTER)
            
            scrollbar = ttk.Scrollbar(popup, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            
            tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
            scrollbar.place(relx=0.97, rely=0.15, relheight=0.7)
            
            # Store batch IDs for selection
            batch_map = {}
            
            for batch in batches:
                batch_id, name, scan_dt, count, avg_score, src_type, requested_by, outcome_count, accuracy = batch
                
                try:
                    dt = datetime.fromisoformat(scan_dt)
                    date_str = dt.strftime('%m/%d/%Y')
                    time_str = dt.strftime('%I:%M %p')
                except:
                    date_str = scan_dt[:10] if scan_dt else '?'
                    time_str = ''
                
                source_label = requested_by or 'Manual'
                if source_label == 'AUTO':
                    source_label = '🤖 Auto'
                elif source_label == 'AUTO-LOG':
                    source_label = '🔄 Auto-Log'
                
                acc_str = f"{accuracy:.0f}%" if accuracy is not None else "—"
                outcome_str = str(outcome_count) if outcome_count else "—"
                score_str = f"{avg_score:.0f}" if avg_score else "—"
                
                # Color coding
                tag = 'normal'
                if accuracy is not None and accuracy >= 60:
                    tag = 'winner'
                elif accuracy is not None and accuracy < 40 and outcome_count and outcome_count >= 3:
                    tag = 'loser'
                elif requested_by == 'AUTO':
                    tag = 'auto'
                
                iid = tree.insert('', tk.END, values=(
                    date_str, time_str, source_label, count or 0,
                    score_str, outcome_str, acc_str
                ), tags=(tag,))
                batch_map[iid] = batch_id
            
            tree.tag_configure('winner', foreground='#00ff88')
            tree.tag_configure('loser', foreground='#ff4444')
            tree.tag_configure('auto', foreground='#6699ff')
            tree.tag_configure('normal', foreground='#cccccc')
            
            def on_double_click(event):
                selection = tree.selection()
                if selection:
                    batch_id = batch_map[selection[0]]
                    popup.destroy()
                    self.load_scan_from_tracker(batch_id, scan_type)
            
            tree.bind('<Double-1>', on_double_click)
            
            # Load button
            btn_frame = tk.Frame(popup, bg='#1e1e1e')
            btn_frame.pack(fill=tk.X, padx=10, pady=10)
            
            def load_selected():
                selection = tree.selection()
                if selection:
                    batch_id = batch_map[selection[0]]
                    popup.destroy()
                    self.load_scan_from_tracker(batch_id, scan_type)
            
            tk.Button(btn_frame, text="📂 Load Selected", command=load_selected,
                     bg='#4ecdc4', fg='black', font=('Arial', 11, 'bold')).pack(side=tk.RIGHT, padx=5)
            tk.Button(btn_frame, text="Cancel", command=popup.destroy,
                     bg='#555', fg='white', font=('Arial', 10)).pack(side=tk.RIGHT, padx=5)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load scan history: {e}")
    
    def load_scan_from_tracker(self, batch_id, scan_type='prebreakout'):
        """Load a scan batch from predictions.db into the current display tab."""
        try:
            db_path = Path(__file__).parent / "predictions.db"
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            c.execute('''
                SELECT ticker, name, scan_price, verdict, breakout_score, risk_score,
                       source, signals, ml_score, sector, industry, rsi, volume_ratio,
                       market_cap, macro_snapshot, current_price, correct_1w, correct_1m
                FROM predictions WHERE batch_id = ?
                ORDER BY breakout_score DESC
            ''', (batch_id,))
            
            rows = c.fetchall()
            
            # Get batch info
            c.execute("SELECT batch_name, scan_datetime, stock_count FROM batches WHERE id = ?", (batch_id,))
            batch_info = c.fetchone()
            conn.close()
            
            if not rows:
                self.status.config(text=f"❌ No predictions found in batch #{batch_id}")
                return
            
            # Convert DB rows back to result dicts that display functions expect
            results = []
            for row in rows:
                risk = row['risk_score'] or 0
                # Derive risk_level from risk_score (matches analyze_stock logic)
                if risk >= 60:
                    risk_level = "HIGH"
                elif risk >= 30:
                    risk_level = "MEDIUM"
                else:
                    risk_level = "LOW"
                
                # Build net_score for breakout results
                bo_score = row['breakout_score'] or 0
                net = bo_score - risk
                
                result = {
                    'ticker': row['ticker'],
                    'name': row['name'] or row['ticker'],
                    'price': row['scan_price'] or 0,
                    'setup_score': bo_score,
                    'breakout_score': bo_score,
                    'net_score': net,
                    'risk_score': risk,
                    'risk_level': risk_level,
                    'signals': row['signals'].split(' | ') if row['signals'] else [],
                    'risks': [],  # Not stored per-item in DB, derive from risk_score
                    'ml_score': row['ml_score'],
                    'sector': row['sector'] or 'Unknown',
                    'industry': row['industry'] or '',
                    'rsi': row['rsi'],
                    'volume_ratio': row['volume_ratio'],
                    'volume_ratio_display': f"{row['volume_ratio']:.1f}x" if row['volume_ratio'] else '',
                    'market_cap': row['market_cap'] or '',
                    'verdict': row['verdict'] or '',
                    'source': row['source'] or '',
                    'current_price': row['current_price'],
                    'correct_1w': row['correct_1w'],
                    'correct_1m': row['correct_1m'],
                    'high_52': 0,  # Not stored in DB
                    'news': [],
                    'news_score': None,
                }
                
                # Parse macro_snapshot if stored
                if row['macro_snapshot']:
                    try:
                        result['macro_snapshot'] = json.loads(row['macro_snapshot']) if isinstance(row['macro_snapshot'], str) else row['macro_snapshot']
                    except:
                        pass
                
                results.append(result)
            
            # Sort appropriately
            if scan_type == 'prebreakout':
                results.sort(key=lambda x: x.get('setup_score', 0), reverse=True)
                self.prebreakout_results = results
                self.display_prebreakouts()
                batch_name = batch_info['batch_name'] if batch_info else f"Batch #{batch_id}"
                self.status.config(text=f"📂 Loaded {len(results)} results from: {batch_name}")
            else:
                results.sort(key=lambda x: x.get('breakout_score', 0), reverse=True)
                self.breakout_results = results
                self.display_breakouts()
                batch_name = batch_info['batch_name'] if batch_info else f"Batch #{batch_id}"
                self.status.config(text=f"📂 Loaded {len(results)} results from: {batch_name}")
                
        except Exception as e:
            self.status.config(text=f"❌ Failed to load batch: {str(e)[:50]}")
    
    def auto_log_scan_to_tracker(self, scan_type='prebreakout'):
        """Automatically log scan results to predictions.db after every scan.
        Runs in background thread so it doesn't block the UI."""
        results = self.prebreakout_results if scan_type == 'prebreakout' else self.breakout_results
        
        if not results:
            return
        
        def do_log():
            try:
                db_path = Path(__file__).parent / "predictions.db"
                conn = sqlite3.connect(str(db_path))
                c = conn.cursor()
                
                # Ensure tables exist
                c.execute('''CREATE TABLE IF NOT EXISTS batches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_name TEXT, scan_datetime TEXT NOT NULL, scan_date TEXT NOT NULL,
                    stock_count INTEGER DEFAULT 0, avg_breakout_score REAL, avg_risk_score REAL,
                    source_type TEXT DEFAULT 'SCAN', notes TEXT, requested_by TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
                
                c.execute('''CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id INTEGER, ticker TEXT NOT NULL,
                    name TEXT, scan_date TEXT NOT NULL, scan_price REAL NOT NULL, verdict TEXT NOT NULL,
                    breakout_score INTEGER, risk_score INTEGER, source TEXT DEFAULT 'BREAKOUT',
                    signals TEXT, price_1w REAL, price_1m REAL, price_3m REAL, current_price REAL,
                    correct_1w INTEGER, correct_1m INTEGER, correct_3m INTEGER, last_updated TEXT,
                    FOREIGN KEY (batch_id) REFERENCES batches(id))''')
                
                # Add columns if missing
                for col_sql in [
                    'ALTER TABLE predictions ADD COLUMN ml_score REAL',
                    'ALTER TABLE predictions ADD COLUMN ml_pick INTEGER DEFAULT 0',
                    'ALTER TABLE predictions ADD COLUMN sector TEXT',
                    'ALTER TABLE predictions ADD COLUMN industry TEXT',
                    'ALTER TABLE predictions ADD COLUMN rsi REAL',
                    'ALTER TABLE predictions ADD COLUMN volume_ratio REAL',
                    'ALTER TABLE predictions ADD COLUMN market_cap TEXT',
                    'ALTER TABLE predictions ADD COLUMN vix_level REAL',
                    'ALTER TABLE predictions ADD COLUMN macro_snapshot TEXT',
                    'ALTER TABLE predictions ADD COLUMN macro_date TEXT',
                    'ALTER TABLE predictions ADD COLUMN stock_news_score REAL',
                    'ALTER TABLE predictions ADD COLUMN stock_news_sentiment TEXT',
                    'ALTER TABLE predictions ADD COLUMN stock_news_count INTEGER',
                    'ALTER TABLE predictions ADD COLUMN macro_tags TEXT',
                    'ALTER TABLE batches ADD COLUMN requested_by TEXT',
                ]:
                    try:
                        c.execute(col_sql)
                    except:
                        pass
                
                now = datetime.now()
                scan_datetime = now.isoformat()
                scan_date = now.strftime('%Y-%m-%d')
                
                scores = [r.get('setup_score', r.get('breakout_score', 0)) for r in results]
                risks = [r.get('risk_score', 0) for r in results]
                avg_score = sum(scores) / len(scores) if scores else 0
                avg_risk = sum(risks) / len(risks) if risks else 0
                
                type_label = 'PRE-BREAKOUT' if scan_type == 'prebreakout' else 'BREAKOUT'
                batch_name = f"{type_label} Scan {now.strftime('%I:%M %p')}"
                
                c.execute('''INSERT INTO batches (batch_name, scan_datetime, scan_date, stock_count,
                            avg_breakout_score, avg_risk_score, source_type, notes, requested_by)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                         (batch_name, scan_datetime, scan_date, len(results),
                          avg_score, avg_risk, type_label,
                          f"Auto-logged {type_label.lower()} scan", 'AUTO-LOG'))
                
                batch_id = c.lastrowid
                
                # Capture macro signals for this scan batch
                scan_id = f"batch_{batch_id}_{scan_datetime}"
                macro_tags_json = None
                try:
                    if hasattr(self, 'news_scorer') and self.news_scorer:
                        macro_result = self.news_scorer.capture_macro_signals(
                            scan_id=scan_id, 
                            use_finnhub=False  # Use scraping for now
                        )
                        active_tags = macro_result.get('active_tags', [])
                        if active_tags:
                            macro_tags_json = json.dumps(active_tags)
                        print(f"📊 Auto-log macro: {len(active_tags)} tags")
                except Exception as e:
                    print(f"⚠️ Macro capture failed: {e}")
                
                # Identify ML top picks
                ml_pick_tickers = set()
                if hasattr(self, 'ml_scorer') and self.ml_scorer.has_data():
                    ml_candidates = [r for r in results if r.get('ml_score') and r['ml_score'] >= 60]
                    ml_candidates.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
                    ml_pick_tickers = {r['ticker'] for r in ml_candidates[:10]}
                
                # Get macro context
                try:
                    macro_date = datetime.now().strftime('%Y-%m-%d')
                except:
                    macro_date = None
                
                logged = 0
                for result in results:
                    try:
                        ticker = result['ticker']
                        signals_str = " | ".join(result.get('signals', [])[:5])
                        
                        source = 'ML_PICK' if ticker in ml_pick_tickers else type_label
                        
                        # Fetch stock-specific news
                        stock_news_score = None
                        stock_news_sentiment = None
                        stock_news_count = None
                        if hasattr(self, 'news_scorer') and self.news_scorer:
                            try:
                                stock_news = self.news_scorer.get_stock_news_score(ticker)
                                if stock_news:
                                    stock_news_score = stock_news.get('score')
                                    stock_news_sentiment = stock_news.get('recent_sentiment')
                                    stock_news_count = stock_news.get('news_count', 0)
                            except:
                                pass
                        
                        # Verdict
                        if scan_type == 'prebreakout':
                            score = result.get('setup_score', 0)
                            if score >= 50:
                                verdict = "STRONG SETUP"
                            elif score >= 35:
                                verdict = "GOOD SETUP"
                            else:
                                verdict = "WATCH"
                        else:
                            net = result.get('net_score', result.get('breakout_score', 0))
                            risk = result.get('risk_score', 0)
                            if net >= 35:
                                verdict = "BUY"
                            elif net >= 15:
                                verdict = "WATCH"
                            elif net >= 0:
                                verdict = "CAUTION"
                            else:
                                verdict = "AVOID"
                        
                        # Macro snapshot JSON
                        macro_json = None
                        if result.get('macro_snapshot'):
                            try:
                                macro_json = json.dumps(result['macro_snapshot'], default=str)
                            except:
                                pass
                        
                        c.execute('''INSERT INTO predictions 
                            (batch_id, ticker, name, scan_date, scan_price, verdict,
                             breakout_score, risk_score, source, signals, ml_score, ml_pick,
                             sector, industry, rsi, volume_ratio, market_cap, macro_snapshot, macro_date,
                             stock_news_score, stock_news_sentiment, stock_news_count, macro_tags)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                                 (batch_id, ticker, result.get('name', ticker), scan_date,
                                  result.get('price', 0), verdict,
                                  result.get('setup_score', result.get('breakout_score', 0)),
                                  result.get('risk_score', 0), source, signals_str,
                                  result.get('ml_score'), 1 if ticker in ml_pick_tickers else 0,
                                  result.get('sector', ''), result.get('industry', ''),
                                  result.get('rsi'), result.get('rel_volume', result.get('volume_ratio')),
                                  result.get('market_cap', ''), macro_json, macro_date,
                                  stock_news_score, stock_news_sentiment, stock_news_count, macro_tags_json))
                        logged += 1
                    except Exception as e:
                        print(f"Auto-log error for {result.get('ticker', '?')}: {e}")
                
                conn.commit()
                conn.close()
                
                self.root.after(0, lambda: self.status.config(
                    text=f"{self.status.cget('text')} | 📝 Auto-logged {logged} to Tracker (Batch #{batch_id})"))
                
            except Exception as e:
                print(f"Auto-log error: {e}")
        
        threading.Thread(target=do_log, daemon=True).start()
    
    def load_automation_results(self, scan_type='prebreakout'):
        """Load results from the latest automation scan JSON file."""
        import json
        from pathlib import Path
        
        # Find batch_results directory (could be in stock-analyzer or parent)
        script_dir = Path(__file__).parent
        batch_dirs = [
            script_dir / 'batch_results',
            script_dir.parent / 'batch_results'
        ]
        
        batch_dir = None
        for d in batch_dirs:
            if d.exists():
                batch_dir = d
                break
        
        if not batch_dir:
            self.status.config(text="❌ No batch_results folder found")
            return
        
        # Find latest scan file for this type
        pattern = f"scan_{scan_type}_*.json"
        files = sorted(batch_dir.glob(pattern), key=lambda x: x.stat().st_mtime, reverse=True)
        
        if not files:
            self.status.config(text=f"❌ No {scan_type} automation scans found")
            return
        
        latest_file = files[0]
        self.status.config(text=f"📂 Loading {latest_file.name}...")
        
        try:
            with open(latest_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both formats: list of stocks or {"stocks": [...]}
            if isinstance(data, list):
                stocks = data
            elif isinstance(data, dict):
                stocks = data.get('stocks', [])
            else:
                stocks = []
            
            if not stocks:
                self.status.config(text=f"❌ No results in {latest_file.name}")
                return
            
            # Convert to the format expected by display methods
            results = []
            for stock in stocks:
                risk = stock.get('risk_score', 0)
                result = {
                    'ticker': stock.get('ticker', ''),
                    'price': stock.get('price', 0),
                    'setup_score': stock.get('setup_score', stock.get('breakout_score', 0)),
                    'breakout_score': stock.get('breakout_score', stock.get('setup_score', 0)),
                    'net_score': stock.get('net_score', stock.get('breakout_score', 0)),
                    'risk_score': risk,
                    'risk_level': 'HIGH' if risk >= 60 else ('MEDIUM' if risk >= 30 else 'LOW'),
                    'signals': stock.get('signals', []),
                    'ml_score': stock.get('ml_score'),
                    'sector': stock.get('sector', 'Unknown'),
                    'industry': stock.get('industry', ''),
                    'rsi': stock.get('rsi'),
                    'macro_snapshot': stock.get('macro_snapshot'),
                    'scan_type': stock.get('scan_type', scan_type)
                }
                results.append(result)
            
            # Sort by score
            score_key = 'setup_score' if scan_type == 'prebreakout' else 'breakout_score'
            results.sort(key=lambda x: x.get(score_key, 0), reverse=True)
            
            # Store and display
            if scan_type == 'prebreakout':
                self.prebreakout_results = results
                self.display_prebreakouts()
                file_time = latest_file.stem.split('_')[-1].replace('-', ':') if '_' in latest_file.stem else ''
                self.status.config(text=f"✅ Loaded {len(results)} pre-breakouts from automation ({file_time})")
            else:
                self.breakout_results = results
                self.display_breakouts()
                file_time = latest_file.stem.split('_')[-1].replace('-', ':') if '_' in latest_file.stem else ''
                self.status.config(text=f"✅ Loaded {len(results)} breakouts from automation ({file_time})")
                
        except Exception as e:
            self.status.config(text=f"❌ Failed to load: {str(e)[:50]}")
    
    def display_prebreakouts(self):
        """Display pre-breakout results in the table with ML picks highlighted"""
        self.prebreakout_tree.delete(*self.prebreakout_tree.get_children())
        
        # Check ML filter settings
        filter_ml = self.pb_filter_ml_var.get() if hasattr(self, 'pb_filter_ml_var') else False
        ml_threshold = int(self.pb_ml_threshold_var.get()) if hasattr(self, 'pb_ml_threshold_var') else 50
        
        # Apply ML filter if enabled
        if filter_ml:
            filtered_results = [r for r in self.prebreakout_results 
                               if r.get('ml_score') and r['ml_score'] >= ml_threshold]
            filtered_count = len(self.prebreakout_results) - len(filtered_results)
        else:
            filtered_results = self.prebreakout_results
            filtered_count = 0
        
        # Find ML top picks from already-scored results
        # Filter out AVOID/CAUTION - ML picks should agree with technicals
        ml_picks = []
        excluded_verdicts = {'AVOID', '❌ AVOID', '⚠️ CAUTION', 'CAUTION'}
        if self.ml_scorer.has_data():
            for result in filtered_results:
                # ML score is already calculated in analyze_prebreakout_stock
                if result.get('ml_score') and result['ml_score'] >= 60:
                    verdict = result.get('verdict', '')
                    if any(v in verdict for v in excluded_verdicts):
                        continue  # Skip - ML and technicals disagree
                    result['ml_confidence'] = 'HIGH' if result['ml_score'] >= 70 else 'MEDIUM'
                    ml_picks.append(result)
            
            # Sort ML picks by ML score
            ml_picks.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
        
        # If we have ML picks, show them first with special formatting
        if ml_picks:
            # Add ML header row
            self.prebreakout_tree.insert('', tk.END, values=(
                "🧠", "ML TOP PICKS", "─────", "─────────", "Based on learned patterns", "─────"
            ), tags=('ml_header',))
            
            for i, result in enumerate(ml_picks[:10], 1):  # Top 10 ML picks
                signals_str = " | ".join(result['signals'][:2]) if result['signals'] else "None"
                ml_display = f"⭐ ML:{result['ml_score']:.0f}%"
                
                self.prebreakout_tree.insert('', tk.END, values=(
                    f"⭐{i}",
                    result['ticker'],
                    f"${result['price']:.2f}",
                    ml_display,
                    signals_str[:40],
                    result['risk_level']
                ), tags=('ml_pick',))
            
            # Add separator
            self.prebreakout_tree.insert('', tk.END, values=(
                "──", "────────", "──────", "──────────", "── ALL RESULTS ──────────────────", "──────"
            ), tags=('separator',))
        
        # Display all results (filtered)
        for i, result in enumerate(filtered_results, 1):
            # Get top signals
            signals_str = " | ".join(result['signals'][:3]) if result['signals'] else "None"
            
            # Color-code by score
            score_display = f"{result['setup_score']} pts"
            if result.get('ml_score'):
                score_display = f"{result['setup_score']}pts (ML:{result['ml_score']:.0f})"
            elif result['setup_score'] >= 50:
                score_display = f"🎯 {result['setup_score']} pts"
            elif result['setup_score'] >= 35:
                score_display = f"📊 {result['setup_score']} pts"
            
            self.prebreakout_tree.insert('', tk.END, values=(
                f"#{i}",
                result['ticker'],
                f"${result['price']:.2f}",
                score_display,
                signals_str[:50],
                result['risk_level']
            ))
        
        # Update status with filter info
        if filtered_count > 0:
            self.status.config(text=f"Showing {len(filtered_results)} stocks ({filtered_count} filtered by ML score < {ml_threshold})")
        
        # Configure tags for styling
        self.prebreakout_tree.tag_configure('ml_header', background='#2d1f3d', foreground='#ff6b6b')
        self.prebreakout_tree.tag_configure('ml_pick', background='#1a2d1a', foreground='#00ff88')
        self.prebreakout_tree.tag_configure('separator', background='#2d2d2d', foreground='#666')
        
        count = len(self.prebreakout_results)
        ml_msg = f" | 🧠 {len(ml_picks)} ML top picks" if ml_picks else " | Run ML Analyzer for AI picks"
        self.status.config(text=f"🎯 Found {count} pre-breakout setups!{ml_msg}")
        
        # Auto-save scan results for ML learning
        if self.prebreakout_results:
            self.save_scan_for_ml(self.prebreakout_results, "prebreakout")
    
    def scan_watchlist_prebreakouts(self):
        """Scan watchlist stocks for pre-breakout setups"""
        if not self.watchlist:
            messagebox.showinfo("Empty", "Add stocks to your watchlist first!")
            return
        
        self.status.config(text="🎯 Scanning watchlist for setups...")
        self.prebreakout_tree.delete(*self.prebreakout_tree.get_children())
        self.prebreakout_results = []
        
        def scan():
            setups = []
            tickers = [w['ticker'] for w in self.watchlist]
            
            for i, ticker in enumerate(tickers):
                try:
                    result = self.analyze_prebreakout_stock(ticker)
                    if result:
                        setups.append(result)
                    
                    self.root.after(0, lambda t=ticker, n=i+1, total=len(tickers): 
                                   self.status.config(text=f"Scanning {t}... ({n}/{total})"))
                except:
                    pass
            
            setups.sort(key=lambda x: x['setup_score'], reverse=True)
            self.prebreakout_results = setups
            
            self.root.after(0, self.display_prebreakouts)
            # Auto-log to tracker
            self.root.after(500, lambda: self.auto_log_scan_to_tracker('prebreakout'))
        
        threading.Thread(target=scan, daemon=True).start()
    
    def prebreakout_log_to_tracker(self):
        """Log pre-breakout scan results to the Prediction Tracker"""
        if not self.prebreakout_results:
            messagebox.showwarning("No Results", "Run a pre-breakout scan first!")
            return
        
        count = len(self.prebreakout_results)
        
        # Ask for label (who requested these picks?)
        label = self.ask_for_batch_label(count, "PRE-BREAKOUT")
        if label is None:  # User cancelled
            return
        
        # Capture market context for ML training
        self.status.config(text="📊 Capturing market context for ML...")
        self.root.update()
        market_ctx = MarketContext.get_context()
        
        try:
            db_path = Path(__file__).parent / "predictions.db"
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            
            # Ensure tables exist
            c.execute('''
                CREATE TABLE IF NOT EXISTS batches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_name TEXT,
                    scan_datetime TEXT NOT NULL,
                    scan_date TEXT NOT NULL,
                    stock_count INTEGER DEFAULT 0,
                    avg_breakout_score REAL,
                    avg_risk_score REAL,
                    source_type TEXT DEFAULT 'SCAN',
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            c.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id INTEGER,
                    ticker TEXT NOT NULL,
                    name TEXT,
                    scan_date TEXT NOT NULL,
                    scan_price REAL NOT NULL,
                    verdict TEXT NOT NULL,
                    breakout_score INTEGER,
                    risk_score INTEGER,
                    source TEXT DEFAULT 'BREAKOUT',
                    signals TEXT,
                    price_1w REAL,
                    price_1m REAL,
                    price_3m REAL,
                    current_price REAL,
                    correct_1w INTEGER,
                    correct_1m INTEGER,
                    correct_3m INTEGER,
                    last_updated TEXT,
                    FOREIGN KEY (batch_id) REFERENCES batches(id)
                )
            ''')
            
            now = datetime.now()
            scan_datetime = now.isoformat()
            scan_date = now.strftime('%Y-%m-%d')
            
            # Calculate averages
            scores = [r.get('setup_score', 0) for r in self.prebreakout_results]
            risks = [r.get('risk_score', 0) for r in self.prebreakout_results]
            avg_score = sum(scores) / len(scores) if scores else 0
            avg_risk = sum(risks) / len(risks) if risks else 0
            
            # Create batch
            batch_name = f"Pre-Breakout Scan {now.strftime('%I:%M %p')}"
            c.execute('''
                INSERT INTO batches (batch_name, scan_datetime, scan_date, stock_count, 
                                    avg_breakout_score, avg_risk_score, source_type, notes, requested_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                batch_name,
                scan_datetime,
                scan_date,
                count,
                avg_score,
                avg_risk,
                'PRE-BREAKOUT',
                f"Pre-breakout setups - looking for consolidation patterns",
                label or None
            ))
            
            batch_id = c.lastrowid
            
            # Identify ML top picks for pre-breakout (top 10 with ml_score >= 60)
            ml_pick_tickers = set()
            if self.ml_scorer.has_data():
                ml_candidates = [r for r in self.prebreakout_results if r.get('ml_score') and r['ml_score'] >= 60]
                ml_candidates.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
                ml_pick_tickers = {r['ticker'] for r in ml_candidates[:10]}
            
            # Add technical columns if they don't exist
            for col_sql in [
                'ALTER TABLE predictions ADD COLUMN rsi REAL',
                'ALTER TABLE predictions ADD COLUMN volatility REAL',
                'ALTER TABLE predictions ADD COLUMN volume_ratio REAL',
                'ALTER TABLE predictions ADD COLUMN industry TEXT',
                'ALTER TABLE predictions ADD COLUMN macro_date TEXT',
                'ALTER TABLE predictions ADD COLUMN stock_news_score REAL',
                'ALTER TABLE predictions ADD COLUMN stock_news_sentiment TEXT',
                'ALTER TABLE predictions ADD COLUMN stock_news_count INTEGER',
            ]:
                try:
                    c.execute(col_sql)
                except:
                    pass  # Column already exists
            
            # Get today's date for macro snapshot link
            macro_date = datetime.now().strftime('%Y-%m-%d')
            
            # Insert predictions
            logged = 0
            for result in self.prebreakout_results:
                try:
                    ticker = result['ticker']
                    signals_str = " | ".join(result['signals'][:5])
                    
                    # Get stock-specific ML features
                    stock_features = MarketContext.get_stock_ml_features(ticker)
                    
                    # Get stock-specific news data
                    stock_news_score = None
                    stock_news_sentiment = None
                    stock_news_count = None
                    if hasattr(self, 'news_scorer') and self.news_scorer:
                        try:
                            stock_news = self.news_scorer.get_stock_news_score(ticker)
                            if stock_news:
                                stock_news_score = stock_news.get('score')
                                stock_news_sentiment = stock_news.get('recent_sentiment')
                                stock_news_count = stock_news.get('news_count', 0)
                        except:
                            pass
                    
                    # Determine source - ML_PICK or PRE-BREAKOUT
                    source = 'ML_PICK' if ticker in ml_pick_tickers else 'PRE-BREAKOUT'
                    
                    # Verdict based on setup score
                    if result['setup_score'] >= 50:
                        verdict = "🎯 STRONG SETUP"
                    elif result['setup_score'] >= 35:
                        verdict = "📊 GOOD SETUP"
                    else:
                        verdict = "👀 WATCH"
                    
                    c.execute('''
                        INSERT OR REPLACE INTO predictions 
                        (batch_id, ticker, name, scan_date, scan_price, verdict, 
                         breakout_score, risk_score, source, signals, ml_score,
                         market_trend, spy_price, spy_change_5d, sector, 
                         days_to_earnings, market_cap, vix_level,
                         rsi, volatility, volume_ratio, industry, macro_date,
                         stock_news_score, stock_news_sentiment, stock_news_count)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        batch_id,
                        ticker,
                        result.get('name', ticker),
                        scan_date,
                        result['price'],
                        verdict,
                        result['setup_score'],
                        result.get('risk_score', 0),
                        source,
                        signals_str,
                        result.get('ml_score'),  # Store ML score
                        market_ctx.get('market_trend'),
                        market_ctx.get('spy_price'),
                        market_ctx.get('spy_change_5d'),
                        stock_features.get('sector'),
                        stock_features.get('days_to_earnings'),
                        stock_features.get('market_cap'),
                        market_ctx.get('vix_level'),
                        # NEW: Technical data for ML learning
                        result.get('rsi'),
                        result.get('volatility'),
                        result.get('rel_volume'),
                        stock_features.get('industry'),
                        macro_date,  # Link to macro_snapshots table
                        # Stock-specific news for ML
                        stock_news_score,
                        stock_news_sentiment,
                        stock_news_count
                    ))
                    logged += 1
                except Exception as e:
                    print(f"Error logging {ticker}: {e}")
            
            # Update batch count
            c.execute("UPDATE batches SET stock_count = ? WHERE id = ?", (logged, batch_id))
            
            conn.commit()
            conn.close()
            
            label_msg = f" for {label}" if label else ""
            messagebox.showinfo("Logged!", f"✅ {logged} pre-breakout predictions logged{label_msg}!\n\n"
                               "Open Prediction Tracker to see them.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to log predictions:\n{e}")
    
    def add_prebreakout_to_watchlist(self, event):
        """Add selected pre-breakout stock to watchlist (double-click)"""
        selection = self.prebreakout_tree.selection()
        if selection:
            item = self.prebreakout_tree.item(selection[0])
            ticker = item['values'][1]  # ticker is second column
            
            # Find the result to get price
            for result in self.prebreakout_results:
                if result.get('ticker') == ticker:
                    price = result.get('price', 0)
                    name = result.get('name', ticker)
                    score = result.get('setup_score', 0)
                    self.add_to_watchlist(ticker, price, name, source="PRE-BREAKOUT", breakout_score=score)
                    return
            
            # Fallback if not found in results
            self.status.config(text=f"Adding {ticker}...")
            def fetch():
                try:
                    stock = yf_limiter.get_ticker(ticker)
                    info = stock.info
                    price = info.get('currentPrice') or info.get('regularMarketPrice') or 0
                    name = info.get('shortName', ticker)
                    self.root.after(0, lambda: self.add_to_watchlist(ticker, price, name, source="PRE-BREAKOUT"))
                except:
                    pass
            threading.Thread(target=fetch, daemon=True).start()
    
    def show_prebreakout_details(self, event):
        """Show details for selected pre-breakout stock"""
        selection = self.prebreakout_tree.selection()
        if not selection:
            return
        
        item = self.prebreakout_tree.item(selection[0])
        ticker = item['values'][1]
        
        # Find the full result data
        for result in self.prebreakout_results:
            if result.get('ticker') == ticker:
                self.prebreakout_details.delete('1.0', tk.END)
                
                details = f"{'='*60}\n"
                details += f"  {ticker} - PRE-BREAKOUT SETUP ANALYSIS\n"
                details += f"{'='*60}\n\n"
                details += f"Setup Score: {result.get('setup_score', 'N/A')} pts\n"
                details += f"Current Price: ${result.get('price', 0):.2f}\n"
                details += f"52-Week High: ${result.get('high_52', 0):.2f}\n"
                details += f"Risk Level: {result.get('risk_level', 'N/A')}\n\n"
                
                # ═══════════════════════════════════════════════════════════════
                # ML INSIGHTS SECTION - Show why ML picked or flagged this stock
                # ═══════════════════════════════════════════════════════════════
                if result.get('ml_score'):
                    details += f"{'═'*60}\n"
                    details += f"🧠 ML SCORE: {result['ml_score']:.0f}% ({result.get('ml_confidence', 'N/A')} confidence)\n"
                    details += f"{'═'*60}\n"
                    
                    if result.get('ml_reasons'):
                        details += "\n📈 WHY ML LIKES THIS:\n"
                        for reason in result['ml_reasons']:
                            details += f"  {reason}\n"
                    
                    if result.get('ml_warnings'):
                        details += "\n⚠️ ML CONCERNS:\n"
                        for warning in result['ml_warnings']:
                            details += f"  {warning}\n"
                    
                    details += "\n"
                
                details += f"{'─'*60}\n"
                details += "📊 SETUP SIGNALS:\n"
                details += f"{'─'*60}\n"
                for signal in result.get('signals', []):
                    details += f"  • {signal}\n"
                
                if result.get('risks'):
                    details += f"\n{'─'*60}\n"
                    details += "⚠️ RISK FACTORS:\n"
                    details += f"{'─'*60}\n"
                    for risk in result.get('risks', []):
                        details += f"  • {risk}\n"
                
                details += f"\n{'─'*60}\n"
                details += "📅 CATALYST:\n"
                details += f"{'─'*60}\n"
                details += f"  {result.get('catalyst', 'None identified')}\n"
                
                # Insider info
                insider = result.get('insider', {})
                if insider.get('buys', 0) > 0 or insider.get('sells', 0) > 0:
                    details += f"\n{'─'*60}\n"
                    details += "👔 INSIDER ACTIVITY (30 days):\n"
                    details += f"{'─'*60}\n"
                    details += f"  Buys: {insider.get('buys', 0)}  |  Sells: {insider.get('sells', 0)}\n"
                
                # Short interest
                if result.get('short_pct', 0) > 0:
                    details += f"\n🩳 Short Interest: {result.get('short_pct', 0):.1f}%\n"
                
                self.prebreakout_details.insert('1.0', details)
                break
    
    def quick_breakout_scan(self):
        """Quick breakout scan - randomly selects 50 stocks from the full 6000+ universe"""
        import random
        
        self.status.config(text="⚡ Quick breakout scan starting...")
        self.breakout_tree.delete(*self.breakout_tree.get_children())
        self.breakout_results = []
        
        # Capture macro snapshot at scan start
        try:
            macro = MacroSnapshot.capture_snapshot()
            self.current_macro_snapshot = macro
        except:
            self.current_macro_snapshot = None
        
        # Pull from the full 6000+ stock universe
        candidates = set()
        try:
            from stock_universe import StockUniverse
            universe = StockUniverse()
            for category in universe.categories:
                candidates.update(universe.categories[category])
        except Exception as e:
            print(f"Universe error: {e}")
        
        # Also add cached stocks
        from pathlib import Path
        cache_dir = Path(__file__).parent.parent / 'cache'
        if not cache_dir.exists():
            cache_dir = Path(__file__).parent / 'cache'
        if cache_dir.exists():
            for f in cache_dir.glob('*.json'):
                ticker = f.stem
                if '.' not in ticker and ticker.isalpha():
                    candidates.add(ticker)
        
        if not candidates:
            self.status.config(text="❌ No stocks found in universe")
            return
        
        # Randomly select 50 from full universe
        unique_stocks = list(candidates)
        quick_list = random.sample(unique_stocks, min(50, len(unique_stocks)))
        
        self.status.config(text=f"⚡ Scanning 50 random stocks from {len(unique_stocks)} universe...")
        
        def scan():
            breakouts = []
            total = len(quick_list)
            
            for i, ticker in enumerate(quick_list):
                try:
                    result = self.analyze_stock(ticker)
                    if result and result['breakout_score'] >= 20:
                        breakouts.append(result)
                    
                    if i % 5 == 0:
                        self.root.after(0, lambda t=ticker, n=i+1, tot=total, b=len(breakouts): 
                                       self.status.config(text=f"⚡ Quick scan: {t}... ({n}/{tot}) - Found {b} breakouts"))
                except:
                    pass
            
            # Sort by breakout score
            breakouts.sort(key=lambda x: x['breakout_score'], reverse=True)
            self.breakout_results = breakouts[:100]
            
            # Update UI
            self.root.after(0, self.display_breakouts)
            self.root.after(0, lambda: self.status.config(text=f"⚡ Quick scan complete! Found {len(self.breakout_results)} breakouts"))
            # Auto-log to tracker
            self.root.after(500, lambda: self.auto_log_scan_to_tracker('breakout'))
        
        threading.Thread(target=scan, daemon=True).start()
    
    def hunt_breakouts(self):
        """Automatically hunt for breakout stocks from MULTIPLE sources"""
        self.status.config(text="🔥 Gathering stocks from 6000+ sources...")
        self.breakout_tree.delete(*self.breakout_tree.get_children())
        self.breakout_results = []
        
        # Capture macro snapshot at scan start
        try:
            macro = MacroSnapshot.capture_snapshot()
            self.current_macro_snapshot = macro
            if macro.get('status') == 'new':
                print(f"📊 New macro snapshot captured: {macro.get('macro_sentiment', 'N/A')} sentiment")
        except Exception as e:
            print(f"Macro snapshot error: {e}")
            self.current_macro_snapshot = None
        
        def hunt():
            candidates = set()  # Use set to avoid duplicates
            
            # SOURCE 1: Stock Universe (6400+ stocks!)
            try:
                from stock_universe import StockUniverse
                universe = StockUniverse()
                # Get stocks from all categories
                for category in ['small_cap', 'mid_cap', 'large_cap', 'tech', 'biotech', 'micro_cap', 'meme']:
                    cat_stocks = universe.categories.get(category, [])
                    candidates.update(cat_stocks)
                self.root.after(0, lambda: self.status.config(
                    text=f"📊 Universe: {len(candidates)} stocks loaded"))
            except Exception as e:
                print(f"Universe error: {e}")
            
            # SOURCE 2: Your cache (add any we already have)
            cache_dir = Path(__file__).parent.parent / 'cache'
            if not cache_dir.exists():
                cache_dir = Path(__file__).parent / 'cache'
            
            if cache_dir.exists():
                json_files = list(cache_dir.glob('*.json'))
                for f in json_files:
                    ticker = f.stem
                    if '.' not in ticker:
                        candidates.add(ticker)
            
            # SOURCE 3: Finviz screener - small caps with volume
            self.root.after(0, lambda: self.status.config(
                text=f"🌐 Adding Finviz stocks... ({len(candidates)} so far)"))
            try:
                # Small-cap, price $1-50, volume > 100k
                url = "https://finviz.com/screener.ashx?v=111&f=cap_smallover,sh_avgvol_o100,sh_price_u50&r=1"
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                resp = requests.get(url, headers=headers, timeout=15)
                soup = BeautifulSoup(resp.content, 'html.parser')
                
                # Find ticker links
                for link in soup.find_all('a', class_='screener-link-primary'):
                    ticker = link.text.strip()
                    if ticker and len(ticker) <= 5 and ticker.isalpha():
                        candidates.add(ticker)
                
                # Get page 2 as well
                url2 = "https://finviz.com/screener.ashx?v=111&f=cap_smallover,sh_avgvol_o100,sh_price_u50&r=21"
                resp2 = requests.get(url2, headers=headers, timeout=15)
                soup2 = BeautifulSoup(resp2.content, 'html.parser')
                for link in soup2.find_all('a', class_='screener-link-primary'):
                    ticker = link.text.strip()
                    if ticker and len(ticker) <= 5 and ticker.isalpha():
                        candidates.add(ticker)
                        
            except Exception as e:
                print(f"Finviz error: {e}")
            
            # SOURCE 3: Removed - StockUniverse (SOURCE 1) already provides 6400+ stocks
            # including all S&P 500, NASDAQ 100, crypto, meme stocks, etc.
            
            self.root.after(0, lambda c=len(candidates): self.status.config(
                text=f"📊 Total: {c} unique stocks to analyze"))
            
            # Shuffle and analyze
            import random
            candidate_list = list(candidates)
            random.shuffle(candidate_list)
            
            total = len(candidate_list)  # Scan ALL candidates
            
            # Analyze each and find breakouts
            breakouts = []
            for i, ticker in enumerate(candidate_list[:total]):
                try:
                    result = self.analyze_stock(ticker)
                    if result and result['breakout_score'] >= 20:
                        breakouts.append(result)
                    
                    if i % 5 == 0:
                        self.root.after(0, lambda t=ticker, n=i+1, tot=total, b=len(breakouts): 
                                       self.status.config(text=f"Analyzing {t}... ({n}/{tot}) - Found {b} breakouts"))
                except:
                    pass
            
            # Sort by breakout score
            breakouts.sort(key=lambda x: x['breakout_score'], reverse=True)
            self.breakout_results = breakouts[:100]  # Top 100 breakouts
            
            # Update UI
            self.root.after(0, self.display_breakouts)
            # Auto-log to tracker
            self.root.after(500, lambda: self.auto_log_scan_to_tracker('breakout'))
        
        threading.Thread(target=hunt, daemon=True).start()
    
    def scan_watchlist_breakouts(self):
        """Scan watchlist stocks for breakout potential"""
        if not self.watchlist:
            messagebox.showinfo("Empty", "Add stocks to your watchlist first!")
            return
        
        self.status.config(text="Analyzing watchlist for breakouts...")
        self.breakout_tree.delete(*self.breakout_tree.get_children())
        self.breakout_results = []
        
        def scan():
            breakouts = []
            tickers = [w['ticker'] for w in self.watchlist]
            
            for i, ticker in enumerate(tickers):
                try:
                    result = self.analyze_stock(ticker)
                    if result:
                        breakouts.append(result)
                    
                    self.root.after(0, lambda t=ticker, n=i+1, total=len(tickers): 
                                   self.status.config(text=f"Analyzing {t}... ({n}/{total})"))
                except:
                    pass
            
            breakouts.sort(key=lambda x: x['breakout_score'], reverse=True)
            self.breakout_results = breakouts
            
            self.root.after(0, self.display_breakouts)
            # Auto-log to tracker
            self.root.after(500, lambda: self.auto_log_scan_to_tracker('breakout'))
        
        threading.Thread(target=scan, daemon=True).start()
    
    def display_breakouts(self):
        """Display breakout results in the table with ML picks highlighted"""
        self.breakout_tree.delete(*self.breakout_tree.get_children())
        
        # Find ML top picks from already-scored results (ml_score calculated in analyze_stock)
        # Filter out AVOID/CAUTION - ML picks should agree with technicals
        ml_picks = []
        excluded_verdicts = {'AVOID', '❌ AVOID', '⚠️ CAUTION', 'CAUTION'}
        if self.ml_scorer.has_data():
            for result in self.breakout_results:
                # ML score is already calculated in analyze_stock
                if result.get('ml_score') and result['ml_score'] >= 60:
                    verdict = result.get('verdict', '')
                    if any(v in verdict for v in excluded_verdicts):
                        continue  # Skip - ML and technicals disagree
                    result['ml_confidence'] = 'HIGH' if result['ml_score'] >= 70 else 'MEDIUM'
                    ml_picks.append(result)
            
            # Sort ML picks by ML score
            ml_picks.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
        
        # If we have ML picks, show them first with special formatting
        if ml_picks:
            # Add ML header row
            self.breakout_tree.insert('', tk.END, values=(
                "🧠", "ML TOP PICKS", "─────", "─────────", "─────", "Based on learned patterns", "─────"
            ), tags=('ml_header',))
            
            for i, result in enumerate(ml_picks[:10], 1):  # Top 10 ML picks
                signals_str = " | ".join(result['signals'][:2]) if result['signals'] else "None"
                ml_display = f"⭐ ML:{result['ml_score']:.0f}%"
                
                # Format macro score
                macro_display = ""
                if result.get('news_score') is not None:
                    ns = result['news_score']
                    if ns >= 60:
                        macro_display = f"🟢 {ns}"
                    elif ns >= 40:
                        macro_display = f"⚪ {ns}"
                    else:
                        macro_display = f"🔴 {ns}"
                
                self.breakout_tree.insert('', tk.END, values=(
                    f"⭐{i}",
                    result['ticker'],
                    f"${result['price']:.2f}",
                    ml_display,
                    macro_display,
                    signals_str[:40],
                    result['risk_level']
                ), tags=('ml_pick',))
            
            # Add separator
            self.breakout_tree.insert('', tk.END, values=(
                "──", "────────", "──────", "──────────", "─────", "── ALL RESULTS ──────────────────", "──────"
            ), tags=('separator',))
        
        for i, result in enumerate(self.breakout_results, 1):
            # Get top signals
            signals_str = " | ".join(result['signals'][:3]) if result['signals'] else "None"
            
            # Color-code by score
            score_display = f"{result['breakout_score']} pts"
            if result.get('ml_score'):
                score_display = f"{result['breakout_score']}pts (ML:{result['ml_score']:.0f})"
            elif result['breakout_score'] >= 60:
                score_display = f"🔥 {result['breakout_score']} pts"
            elif result['breakout_score'] >= 40:
                score_display = f"📈 {result['breakout_score']} pts"
            
            # Format macro score
            macro_display = ""
            if result.get('news_score') is not None:
                ns = result['news_score']
                if ns >= 60:
                    macro_display = f"🟢 {ns}"
                elif ns >= 40:
                    macro_display = f"⚪ {ns}"
                else:
                    macro_display = f"🔴 {ns}"
            
            self.breakout_tree.insert('', tk.END, values=(
                f"#{i}",
                result['ticker'],
                f"${result['price']:.2f}",
                score_display,
                macro_display,
                signals_str[:50],
                result['risk_level']
            ))
        
        # Configure tags for styling
        self.breakout_tree.tag_configure('ml_header', background='#2d1f3d', foreground='#ff6b6b')
        self.breakout_tree.tag_configure('ml_pick', background='#1a2d1a', foreground='#00ff88')
        self.breakout_tree.tag_configure('separator', background='#2d2d2d', foreground='#666')
        
        count = len(self.breakout_results)
        ml_msg = f" | 🧠 {len(ml_picks)} ML top picks" if ml_picks else ""
        self.status.config(text=f"🔥 Found {count} potential breakouts!{ml_msg}")
        
        # Auto-save scan results for ML learning
        if self.breakout_results:
            self.save_scan_for_ml(self.breakout_results, "breakout")
    
    def show_breakout_details(self, event):
        """Show detailed breakout analysis"""
        sel = self.breakout_tree.selection()
        if not sel:
            return
        
        item = self.breakout_tree.item(sel[0])
        ticker = item['values'][1]
        
        result = next((r for r in self.breakout_results if r['ticker'] == ticker), None)
        if not result:
            return
        
        self.breakout_details.delete('1.0', tk.END)
        
        text = f"{'═' * 50}\n"
        text += f"  🔥 BREAKOUT ANALYSIS: {result['ticker']}\n"
        text += f"  {result.get('name', result['ticker'])}\n"
        text += f"{'═' * 50}\n\n"
        
        text += f"💰 Current Price: ${result['price']:.2f}\n"
        text += f"📊 Breakout Score: {result['breakout_score']} points\n"
        text += f"⚠️ Risk Score: {result['risk_score']} points ({result['risk_level']})\n"
        text += f"🎯 Verdict: {result['verdict']}\n\n"
        
        text += "━━━ BREAKOUT SIGNALS ━━━\n"
        for s in result['signals']:
            text += f"  ✓ {s}\n"
        if not result['signals']:
            text += "  (No strong signals detected)\n"
        
        text += "\n━━━ RISK FACTORS ━━━\n"
        for r in result.get('risks', []):
            text += f"  ⚠ {r}\n"
        if not result.get('risks'):
            text += "  ✅ Low risk profile!\n"
        
        # Catalyst info
        if result.get('analyst_target'):
            upside = (result['analyst_target'] - result['price']) / result['price'] * 100
            text += f"\n🎯 Analyst Target: ${result['analyst_target']:.2f} ({upside:+.0f}%)\n"
        
        if result.get('earnings'):
            text += f"📅 Earnings: {result['earnings']}\n"
        
        if result.get('finviz_short'):
            text += f"🩳 Short Float: {result['finviz_short']}\n"
        
        # News
        if result.get('news'):
            text += "\n📰 LATEST NEWS:\n"
            for headline in result['news'][:3]:
                text += f"  • {headline}\n"
        
        text += "\n💡 Double-click to add to watchlist"
        
        self.breakout_details.insert('1.0', text)
    
    def add_breakout_to_watchlist(self, event):
        """Double-click to add breakout stock to watchlist"""
        sel = self.breakout_tree.selection()
        if not sel:
            return
        
        item = self.breakout_tree.item(sel[0])
        ticker = item['values'][1]
        price = float(item['values'][2].replace('$', ''))
        
        result = next((r for r in self.breakout_results if r['ticker'] == ticker), None)
        name = result['name'] if result else ticker
        
        # Get breakout score and pass source info
        breakout_score = result.get('breakout_score', 0) if result else 0
        verdict = result.get('verdict', 'N/A') if result else 'N/A'
        
        self.add_to_watchlist(ticker, price, name, 
                              source='BREAKOUT', 
                              breakout_score=breakout_score,
                              verdict_override=verdict)
    
    def manual_log_to_tracker(self):
        """Manually log current breakout results to the Prediction Tracker"""
        if not self.breakout_results:
            messagebox.showwarning("No Results", "Run a breakout scan first!")
            return
        
        today = datetime.now().strftime('%Y-%m-%d')
        count = len(self.breakout_results)
        
        # Ask for label (who requested these picks?)
        label = self.ask_for_batch_label(count, "BREAKOUT")
        if label is None:  # User cancelled
            return
        
        # Log them with label
        self.log_predictions_to_tracker(requested_by=label)
        
        label_msg = f" for {label}" if label else ""
        messagebox.showinfo("Logged!", f"✅ {count} predictions logged{label_msg}!\n\n"
                           "Open Prediction Tracker to see them.")
    
    def ask_for_batch_label(self, count, scan_type):
        """Ask user for optional batch label (who requested these picks?)"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Label Batch")
        dialog.geometry("400x250")
        dialog.configure(bg='#1a1a2e')
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center on parent
        dialog.geometry(f"+{self.root.winfo_x() + 200}+{self.root.winfo_y() + 200}")
        
        result = {'value': '', 'cancelled': False}
        
        tk.Label(dialog, text=f"📝 Log {count} {scan_type} predictions",
                font=('Arial', 12, 'bold'), bg='#1a1a2e', fg='#00d4ff').pack(pady=(20, 10))
        
        tk.Label(dialog, text="Label this batch (optional):",
                font=('Arial', 10), bg='#1a1a2e', fg='white').pack(pady=5)
        
        tk.Label(dialog, text="e.g., friend's name, strategy, 'test', etc.",
                font=('Arial', 9), bg='#1a1a2e', fg='#888').pack()
        
        entry = tk.Entry(dialog, font=('Arial', 12), width=25, bg='#2d2d4a', fg='white',
                        insertbackground='white')
        entry.pack(pady=15)
        entry.focus()
        
        btn_frame = tk.Frame(dialog, bg='#1a1a2e')
        btn_frame.pack(pady=10)
        
        def on_confirm():
            result['value'] = entry.get().strip()
            dialog.destroy()
        
        def on_cancel():
            result['cancelled'] = True
            dialog.destroy()
        
        tk.Button(btn_frame, text="✅ Log", command=on_confirm,
                 bg='#00ff88', fg='black', font=('Arial', 10, 'bold'),
                 width=10).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="Cancel", command=on_cancel,
                 bg='#555', fg='white', font=('Arial', 10),
                 width=10).pack(side=tk.LEFT, padx=10)
        
        # Enter key confirms
        entry.bind('<Return>', lambda e: on_confirm())
        dialog.bind('<Escape>', lambda e: on_cancel())
        
        dialog.wait_window()
        
        if result['cancelled']:
            return None
        return result['value']
    
    def open_tracker(self):
        """Open the Prediction Tracker in a new window"""
        import subprocess
        tracker_path = Path(__file__).parent / "prediction_tracker.py"
        if tracker_path.exists():
            subprocess.Popen(["python", str(tracker_path)], 
                           creationflags=subprocess.CREATE_NEW_CONSOLE)
            self.status.config(text="📊 Prediction Tracker opened!")
        else:
            messagebox.showerror("Error", f"Tracker not found:\n{tracker_path}")
    
    def open_backtester(self):
        """Open the Backtester in a new window"""
        import subprocess
        backtester_path = Path(__file__).parent / "backtester.py"
        if backtester_path.exists():
            subprocess.Popen(["python", str(backtester_path)], 
                           creationflags=subprocess.CREATE_NEW_CONSOLE)
            self.status.config(text="🧪 Backtester opened!")
        else:
            messagebox.showerror("Error", f"Backtester not found:\n{backtester_path}")
    
    def open_ml_analyzer(self):
        """Open the ML Analyzer in a new window"""
        import subprocess
        ml_path = Path(__file__).parent / "ml_analyzer.py"
        if ml_path.exists():
            subprocess.Popen(["python", str(ml_path)], 
                           creationflags=subprocess.CREATE_NEW_CONSOLE)
            self.status.config(text="🧠 ML Analyzer opened!")
        else:
            messagebox.showerror("Error", f"ML Analyzer not found:\n{ml_path}")
    
    def log_predictions_to_tracker(self, requested_by=''):
        """Log all breakout predictions to the Prediction Tracker database with batch support"""
        
        # Capture market context for ML training
        market_ctx = MarketContext.get_context()
        
        try:
            db_path = Path(__file__).parent / "predictions.db"
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            
            # Ensure tables exist
            c.execute('''
                CREATE TABLE IF NOT EXISTS batches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_name TEXT,
                    scan_datetime TEXT NOT NULL,
                    scan_date TEXT NOT NULL,
                    stock_count INTEGER DEFAULT 0,
                    avg_breakout_score REAL,
                    avg_risk_score REAL,
                    source_type TEXT DEFAULT 'SCAN',
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            c.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id INTEGER,
                    ticker TEXT NOT NULL,
                    name TEXT,
                    scan_date TEXT NOT NULL,
                    scan_price REAL NOT NULL,
                    verdict TEXT NOT NULL,
                    breakout_score INTEGER,
                    risk_score INTEGER,
                    source TEXT DEFAULT 'BREAKOUT',
                    signals TEXT,
                    price_1w REAL,
                    price_1m REAL,
                    price_3m REAL,
                    current_price REAL,
                    correct_1w INTEGER,
                    correct_1m INTEGER,
                    correct_3m INTEGER,
                    last_updated TEXT,
                    UNIQUE(ticker, scan_date),
                    FOREIGN KEY (batch_id) REFERENCES batches(id)
                )
            ''')
            
            now = datetime.now()
            scan_datetime = now.isoformat()
            scan_date = now.strftime('%Y-%m-%d')
            
            # Calculate averages for batch
            scores = [r.get('breakout_score', 0) for r in self.breakout_results]
            risks = [r.get('risk_score', 0) for r in self.breakout_results]
            avg_score = sum(scores) / len(scores) if scores else 0
            avg_risk = sum(risks) / len(risks) if risks else 0
            
            # Create a new batch for this scan
            batch_name = f"Breakout Scan {now.strftime('%I:%M %p')}"
            c.execute('''
                INSERT INTO batches (batch_name, scan_datetime, scan_date, stock_count, 
                                    avg_breakout_score, avg_risk_score, source_type, notes, requested_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                batch_name,
                scan_datetime,
                scan_date,
                len(self.breakout_results),
                avg_score,
                avg_risk,
                'BREAKOUT_SCAN',
                f"{len(self.breakout_results)} stocks scanned",
                requested_by or None
            ))
            
            batch_id = c.lastrowid
            logged = 0
            
            # Capture macro signals for this scan batch
            scan_id = f"batch_{batch_id}_{scan_datetime}"
            macro_tags_json = None
            try:
                if hasattr(self, 'news_scorer') and self.news_scorer:
                    macro_result = self.news_scorer.capture_macro_signals(
                        scan_id=scan_id, 
                        use_finnhub=False  # Use scraping for now (no API key needed)
                    )
                    active_tags = macro_result.get('active_tags', [])
                    if active_tags:
                        macro_tags_json = json.dumps(active_tags)
                    print(f"📊 Macro captured: {len(active_tags)} tags")
            except Exception as e:
                print(f"⚠️ Macro capture failed: {e}")
            
            # Identify ML top picks (top 10 with ml_score >= 60)
            ml_pick_tickers = set()
            if self.ml_scorer.has_data():
                ml_candidates = [r for r in self.breakout_results if r.get('ml_score') and r['ml_score'] >= 60]
                ml_candidates.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
                ml_pick_tickers = {r['ticker'] for r in ml_candidates[:10]}
            
            # Add technical columns if they don't exist
            for col_sql in [
                'ALTER TABLE predictions ADD COLUMN rsi REAL',
                'ALTER TABLE predictions ADD COLUMN volatility REAL',
                'ALTER TABLE predictions ADD COLUMN volume_ratio REAL',
                'ALTER TABLE predictions ADD COLUMN industry TEXT',
                'ALTER TABLE predictions ADD COLUMN macro_date TEXT',
                'ALTER TABLE predictions ADD COLUMN stock_news_score REAL',
                'ALTER TABLE predictions ADD COLUMN stock_news_sentiment TEXT',
                'ALTER TABLE predictions ADD COLUMN stock_news_count INTEGER',
                'ALTER TABLE predictions ADD COLUMN macro_tags TEXT',
            ]:
                try:
                    c.execute(col_sql)
                except:
                    pass  # Column already exists
            
            # Get today's date for macro snapshot link
            macro_date = datetime.now().strftime('%Y-%m-%d')
            
            for result in self.breakout_results:
                try:
                    # Get stock-specific ML features
                    stock_features = MarketContext.get_stock_ml_features(result['ticker'])
                    
                    # Get stock-specific news data
                    stock_news_score = None
                    stock_news_sentiment = None
                    stock_news_count = None
                    if hasattr(self, 'news_scorer') and self.news_scorer:
                        try:
                            stock_news = self.news_scorer.get_stock_news_score(result['ticker'])
                            if stock_news:
                                stock_news_score = stock_news.get('score')
                                stock_news_sentiment = stock_news.get('recent_sentiment')
                                stock_news_count = stock_news.get('news_count', 0)
                        except:
                            pass
                    
                    # Determine source - ML_PICK or BREAKOUT
                    source = 'ML_PICK' if result['ticker'] in ml_pick_tickers else 'BREAKOUT'
                    
                    # Insert prediction linked to batch
                    # Use INSERT OR IGNORE to skip duplicates (same ticker same day)
                    c.execute('''
                        INSERT OR IGNORE INTO predictions 
                        (batch_id, ticker, name, scan_date, scan_price, verdict, 
                         breakout_score, risk_score, source, signals, ml_score,
                         market_trend, spy_price, spy_change_5d, sector, 
                         days_to_earnings, market_cap, vix_level,
                         rsi, volatility, volume_ratio, industry, macro_date,
                         stock_news_score, stock_news_sentiment, stock_news_count, macro_tags)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        batch_id,
                        result['ticker'],
                        result.get('name', result['ticker']),
                        scan_date,
                        result['price'],
                        result['verdict'],
                        result['breakout_score'],
                        result['risk_score'],
                        source,
                        json.dumps(result.get('signals', [])),
                        result.get('ml_score'),  # Store ML score
                        market_ctx.get('market_trend'),
                        market_ctx.get('spy_price'),
                        market_ctx.get('spy_change_5d'),
                        stock_features.get('sector'),
                        stock_features.get('days_to_earnings'),
                        stock_features.get('market_cap'),
                        market_ctx.get('vix_level'),
                        # NEW: Technical data for ML learning
                        result.get('rsi'),
                        result.get('volatility'),
                        result.get('rel_volume'),
                        stock_features.get('industry'),
                        macro_date,  # Link to macro_snapshots table
                        # Stock-specific news for ML
                        stock_news_score,
                        stock_news_sentiment,
                        stock_news_count,
                        # Macro binary tags for ML
                        macro_tags_json
                    ))
                    if c.rowcount > 0:
                        logged += 1
                except Exception as e:
                    print(f"Error logging {result['ticker']}: {e}")
            
            # Update batch with actual logged count
            c.execute("UPDATE batches SET stock_count = ? WHERE id = ?", (logged, batch_id))
            
            conn.commit()
            conn.close()
            print(f"Created batch #{batch_id} with {logged} predictions")
            
        except Exception as e:
            print(f"Error connecting to tracker database: {e}")
    
    def show_ml_top_picks(self):
        """Show only the highest ML-scored stocks from scan results"""
        if not self.results:
            messagebox.showwarning("No Results", "Run a scan first to get results!")
            return
        
        # Filter stocks with ML scores
        ml_scored = [r for r in self.results if r.get('ml_score') is not None]
        
        if not ml_scored:
            messagebox.showinfo("No ML Data", 
                "No ML scores available yet.\\n\\n"
                "The ML needs historical data to learn from.\\n"
                "Check the ML Analyzer tab for learning status.")
            return
        
        # Sort by ML score
        ml_scored.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
        
        # Get top picks (score >= 60), exclude AVOID/CAUTION - ML should agree with technicals
        excluded_verdicts = {'AVOID', '❌ AVOID', '⚠️ CAUTION', 'CAUTION'}
        top_picks = [r for r in ml_scored if r.get('ml_score', 0) >= 60
                     and not any(v in r.get('verdict', '') for v in excluded_verdicts)]
        
        # Build popup window
        popup = tk.Toplevel(self.root)
        popup.title("🧠 ML Top Picks")
        popup.geometry("800x600")
        popup.configure(bg='#1a1a2e')
        
        # Header
        header = tk.Frame(popup, bg='#16213e', pady=10)
        header.pack(fill=tk.X)
        
        tk.Label(header, text="🧠 ML TOP PICKS", font=('Arial', 18, 'bold'),
                bg='#16213e', fg='#00ff88').pack()
        tk.Label(header, text=f"Stocks with ML Score ≥ 60 where technicals agree (AVOID/CAUTION filtered out)",
                bg='#16213e', fg='#888').pack()
        
        # Stats bar
        stats = tk.Frame(popup, bg='#1a1a2e', pady=5)
        stats.pack(fill=tk.X, padx=10)
        
        avg_score = sum(r.get('ml_score', 0) for r in ml_scored) / len(ml_scored) if ml_scored else 0
        tk.Label(stats, text=f"📊 Scanned: {len(self.results)} | ML Scored: {len(ml_scored)} | "
                f"Top Picks: {len(top_picks)} | Avg ML Score: {avg_score:.1f}",
                bg='#1a1a2e', fg='white', font=('Arial', 11)).pack(anchor=tk.W)
        
        # Results tree
        tree_frame = tk.Frame(popup, bg='#1a1a2e')
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        columns = ('rank', 'ticker', 'ml_score', 'verdict', 'price', 'reasons')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        
        tree.heading('rank', text='#')
        tree.heading('ticker', text='Ticker')
        tree.heading('ml_score', text='ML Score')
        tree.heading('verdict', text='Verdict')
        tree.heading('price', text='Price')
        tree.heading('reasons', text='ML Reasons')
        
        tree.column('rank', width=40)
        tree.column('ticker', width=70)
        tree.column('ml_score', width=70)
        tree.column('verdict', width=100)
        tree.column('price', width=80)
        tree.column('reasons', width=400)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        tree.pack(fill=tk.BOTH, expand=True)
        
        # Insert top picks first, then rest
        rank = 1
        for r in top_picks:
            reasons = "; ".join(r.get('ml_reasons', [])[:3])
            tree.insert('', tk.END, values=(
                f"🔥{rank}",
                r['ticker'],
                f"{r.get('ml_score', 0):.0f}",
                r.get('verdict', ''),
                f"${r['price']:.2f}",
                reasons
            ), tags=('top',))
            rank += 1
        
        # Add the rest (below 60)
        rest = [r for r in ml_scored if r.get('ml_score', 0) < 60]
        for r in rest:
            warnings = "; ".join(r.get('ml_warnings', [])[:2])
            tree.insert('', tk.END, values=(
                rank,
                r['ticker'],
                f"{r.get('ml_score', 0):.0f}",
                r.get('verdict', ''),
                f"${r['price']:.2f}",
                warnings if warnings else "(neutral)"
            ), tags=('rest',))
            rank += 1
        
        # Style the rows
        tree.tag_configure('top', background='#1e3a2f')
        tree.tag_configure('rest', background='#2d2d2d')
        
        # Bottom info
        info = tk.Frame(popup, bg='#1a1a2e', pady=10)
        info.pack(fill=tk.X, padx=10)
        
        tk.Label(info, text="💡 ML Score based on: Signal win rates, sector performance, market cap patterns",
                bg='#1a1a2e', fg='#888', font=('Arial', 10)).pack(anchor=tk.W)
        tk.Label(info, text="🔥 Top picks have signals that historically lead to winning trades",
                bg='#1a1a2e', fg='#00ff88', font=('Arial', 10)).pack(anchor=tk.W)

    def log_scan_to_tracker(self):
        """Log all scan results (from Scan tab) to the Prediction Tracker - logs ALL stocks including filtered"""
        # Use all_scan_results if available (includes filtered stocks), otherwise fall back to results
        results_to_log = getattr(self, 'all_scan_results', None) or self.results
        
        if not results_to_log:
            messagebox.showwarning("No Results", "Run a scan first to get results to log!")
            return
        
        count = len(results_to_log)
        
        # Show what we're logging
        displayed = len(self.results)
        if count > displayed:
            # Some were filtered - show both counts
            confirm = messagebox.askyesno("Log All Stocks?", 
                f"📊 {displayed} stocks shown (filtered)\n"
                f"📋 {count} stocks total scanned\n\n"
                f"Log ALL {count} stocks to tracker?\n"
                f"(This includes filtered stocks for ML learning)")
            if not confirm:
                return
        
        # Ask for label (who requested these picks?)
        label = self.ask_for_batch_label(count, "SCAN")
        if label is None:  # User cancelled
            return
        
        # Capture market context for ML training
        self.status.config(text="📊 Capturing market context for ML...")
        self.root.update()
        market_ctx = MarketContext.get_context()
        
        try:
            db_path = Path(__file__).parent / "predictions.db"
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            
            # Ensure tables exist
            c.execute('''
                CREATE TABLE IF NOT EXISTS batches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_name TEXT,
                    scan_datetime TEXT NOT NULL,
                    scan_date TEXT NOT NULL,
                    stock_count INTEGER DEFAULT 0,
                    avg_breakout_score REAL,
                    avg_risk_score REAL,
                    source_type TEXT DEFAULT 'SCAN',
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            c.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id INTEGER,
                    ticker TEXT NOT NULL,
                    name TEXT,
                    scan_date TEXT NOT NULL,
                    scan_price REAL NOT NULL,
                    verdict TEXT NOT NULL,
                    breakout_score INTEGER,
                    risk_score INTEGER,
                    source TEXT DEFAULT 'BREAKOUT',
                    signals TEXT,
                    price_1w REAL,
                    price_1m REAL,
                    price_3m REAL,
                    current_price REAL,
                    correct_1w INTEGER,
                    correct_1m INTEGER,
                    correct_3m INTEGER,
                    last_updated TEXT,
                    UNIQUE(ticker, scan_date),
                    FOREIGN KEY (batch_id) REFERENCES batches(id)
                )
            ''')
            
            now = datetime.now()
            scan_datetime = now.isoformat()
            scan_date = now.strftime('%Y-%m-%d')
            
            # Calculate averages for batch - use all results
            scores = [r.get('breakout_score', 0) for r in results_to_log]
            risks = [r.get('risk_score', 0) for r in results_to_log]
            avg_score = sum(scores) / len(scores) if scores else 0
            avg_risk = sum(risks) / len(risks) if risks else 0
            
            # Create a new batch for this scan
            batch_name = f"Custom Scan {now.strftime('%I:%M %p')}"
            c.execute('''
                INSERT INTO batches (batch_name, scan_datetime, scan_date, stock_count, 
                                    avg_breakout_score, avg_risk_score, source_type, notes, requested_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                batch_name,
                scan_datetime,
                scan_date,
                len(results_to_log),
                avg_score,
                avg_risk,
                'CUSTOM_SCAN',
                f"Custom scan with {len(results_to_log)} stocks",
                label or None
            ))
            
            batch_id = c.lastrowid
            logged = 0
            
            # Add technical columns if they don't exist
            for col_sql in [
                'ALTER TABLE predictions ADD COLUMN rsi REAL',
                'ALTER TABLE predictions ADD COLUMN volatility REAL',
                'ALTER TABLE predictions ADD COLUMN volume_ratio REAL',
                'ALTER TABLE predictions ADD COLUMN industry TEXT',
                'ALTER TABLE predictions ADD COLUMN stock_news_score REAL',
                'ALTER TABLE predictions ADD COLUMN stock_news_sentiment TEXT',
                'ALTER TABLE predictions ADD COLUMN stock_news_count INTEGER',
            ]:
                try:
                    c.execute(col_sql)
                except:
                    pass  # Column already exists
            
            for result in results_to_log:  # Use all results including filtered
                try:
                    # Get stock-specific ML features
                    stock_features = MarketContext.get_stock_ml_features(result['ticker'])
                    
                    # Get stock-specific news data
                    stock_news_score = None
                    stock_news_sentiment = None
                    stock_news_count = None
                    if hasattr(self, 'news_scorer') and self.news_scorer:
                        try:
                            stock_news = self.news_scorer.get_stock_news_score(result['ticker'])
                            if stock_news:
                                stock_news_score = stock_news.get('score')
                                stock_news_sentiment = stock_news.get('recent_sentiment')
                                stock_news_count = stock_news.get('news_count', 0)
                        except:
                            pass
                    
                    c.execute('''
                        INSERT OR IGNORE INTO predictions 
                        (batch_id, ticker, name, scan_date, scan_price, verdict, 
                         breakout_score, risk_score, source, signals, ml_score,
                         market_trend, spy_price, spy_change_5d, sector, 
                         days_to_earnings, market_cap, vix_level,
                         rsi, volatility, volume_ratio, industry,
                         stock_news_score, stock_news_sentiment, stock_news_count)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        batch_id,
                        result['ticker'],
                        result.get('name', result['ticker']),
                        scan_date,
                        result['price'],
                        result['verdict'],
                        result['breakout_score'],
                        result['risk_score'],
                        'CUSTOM_SCAN',
                        json.dumps(result.get('signals', [])),
                        result.get('ml_score'),
                        market_ctx.get('market_trend'),
                        market_ctx.get('spy_price'),
                        market_ctx.get('spy_change_5d'),
                        stock_features.get('sector'),
                        stock_features.get('days_to_earnings'),
                        stock_features.get('market_cap'),
                        market_ctx.get('vix_level'),
                        # NEW: Technical data for ML learning
                        result.get('rsi'),
                        result.get('volatility'),
                        result.get('rel_volume'),
                        stock_features.get('industry'),
                        # Stock-specific news for ML
                        stock_news_score,
                        stock_news_sentiment,
                        stock_news_count
                    ))
                    if c.rowcount > 0:
                        logged += 1
                except Exception as e:
                    print(f"Error logging {result['ticker']}: {e}")
            
            # Update batch with actual logged count
            c.execute("UPDATE batches SET stock_count = ? WHERE id = ?", (logged, batch_id))
            
            conn.commit()
            conn.close()
            
            label_msg = f" for {label}" if label else ""
            messagebox.showinfo("Logged!", 
                f"✅ Created batch #{batch_id} with {logged} predictions{label_msg}!\n\n"
                "Open Prediction Tracker to see them.")
            self.status.config(text=f"📊 Logged {logged} predictions to tracker!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to log: {e}")

    # ===== STOCK DISCOVERY =====
    
    def load_dynamic_list(self, category, display_name):
        """Load a dynamic rotating list from the stock universe"""
        if not hasattr(self, 'stock_universe') or self.stock_universe is None:
            # Fallback to hardcoded if universe not available
            fallback = {
                'tech': "AAPL,MSFT,GOOGL,NVDA,AMD,CRM,NOW,ADBE,ORCL,INTC",
                'small_cap': "SOFI,HOOD,PLTR,COIN,AFRM,RBLX,PATH,DKNG,UPST,OPEN",
                'biotech': "MRNA,BNTX,NVAX,VRTX,REGN,ALNY,EXAS,ACRS,BMRN,SRPT",
                'meme': "GME,AMC,BB,NOK,SPCE,CLOV,WISH,WKHS,SNDL,TLRY",
                'penny': "SNDL,TLRY,CLOV,WISH,LAZR,VUZI,GSAT,NKLA,WKHS,GOEV",
                'mid_cap': "CRWD,PANW,SNOW,DDOG,NET,ZS,OKTA,MDB,FTNT,TEAM",
            }
            tickers = fallback.get(category, fallback['tech'])
            self.ticker_input.delete('1.0', tk.END)
            self.ticker_input.insert('1.0', tickers)
            self.status.config(text=f"Loaded {display_name} (fallback - fetching full list...)")
            
            # Try to initialize universe in background
            def init_universe():
                try:
                    from stock_universe import StockUniverse
                    self.stock_universe = StockUniverse()
                    self.root.after(0, lambda: self.status.config(
                        text=f"✅ Stock universe loaded: {self.stock_universe.get_stats()['total_stocks']} stocks available!"
                    ))
                except Exception as e:
                    print(f"Could not init universe: {e}")
            
            threading.Thread(target=init_universe, daemon=True).start()
            return
        
        # Get fresh unscanned stocks from the category
        try:
            tickers = self.stock_universe.get_unscanned(category, count=20, days_fresh=3)
            
            if not tickers:
                # If no unscanned, just get random
                tickers = self.stock_universe.get_random(category, count=20)
            
            if tickers:
                ticker_str = ",".join(tickers)
                self.ticker_input.delete('1.0', tk.END)
                self.ticker_input.insert('1.0', ticker_str)
                
                total_in_cat = len(self.stock_universe.categories.get(category, []))
                self.status.config(text=f"🔄 {display_name}: {len(tickers)} stocks (from {total_in_cat} available) - click again for different stocks!")
            else:
                self.status.config(text=f"⚠️ No stocks found in {display_name} category")
        except Exception as e:
            self.status.config(text=f"Error loading {display_name}: {e}")
    
    def discover_stocks(self):
        """Find small-cap stocks from cache with potential"""
        self.status.config(text="🔍 Discovering stocks from cache...")
        self.root.update()
        
        # Check cache folder for all cached stocks
        cache_dir = Path(__file__).parent.parent / 'cache'
        if not cache_dir.exists():
            cache_dir = Path(__file__).parent / 'cache'
        
        discovered = []
        
        if cache_dir.exists():
            # Load cached stocks and filter for small-caps
            json_files = list(cache_dir.glob('*.json'))
            self.status.config(text=f"📂 Found {len(json_files)} cached stocks, filtering...")
            self.root.update()
            
            import random
            random.shuffle(json_files)  # Randomize for variety
            
            for f in json_files[:300]:  # Check first 300 random stocks
                try:
                    with open(f, 'r') as file:
                        data = json.load(file)
                    
                    ticker = f.stem
                    if '.' in ticker:  # Skip foreign stocks like ABX.TO
                        continue
                    
                    market_cap = data.get('market_cap', 0)
                    price = data.get('current_price', 0) or data.get('price', 0)
                    volume = data.get('volume', 0)
                    
                    # Filter: small-cap ($100M - $2B), active, affordable
                    if market_cap and 100_000_000 < market_cap < 2_000_000_000:
                        if price and 1 < price < 50:  # Affordable but not penny stock
                            if volume and volume > 100_000:  # Has liquidity
                                discovered.append(ticker)
                    
                    if len(discovered) >= 50:
                        break
                        
                except:
                    continue
        
        # If cache is small, add some defaults
        if len(discovered) < 20:
            defaults = ["SOFI","HOOD","UPST","OPEN","AFRM","PATH","DKNG","RBLX",
                       "COIN","PLTR","CRSR","VUZI","LAZR","IONQ","SOUN","RDDT",
                       "ACRS","ASTS","STEM","CLSK","RIOT","MARA","KULR","DNA"]
            discovered.extend(defaults)
        
        # Put in input box
        tickers = ','.join(discovered[:50])
        self.ticker_input.delete('1.0', tk.END)
        self.ticker_input.insert('1.0', tickers)
        self.status.config(text=f"✅ Found {len(discovered[:50])} small-cap stocks - click SCAN NOW!")
    
    # ===== SCANNING =====
    
    def run_scan(self):
        tickers = self.ticker_input.get('1.0', tk.END).strip()
        tickers = [t.strip().upper() for t in tickers.replace('\n', ',').split(',') if t.strip()]
        
        if not tickers:
            messagebox.showwarning("No Tickers", "Enter some tickers to scan")
            return
        
        # Capture macro snapshot at scan start
        try:
            macro = MacroSnapshot.capture_snapshot()
            self.current_macro_snapshot = macro
            if macro.get('status') == 'new':
                print(f"📊 New macro snapshot captured: {macro.get('macro_sentiment', 'N/A')} sentiment")
        except Exception as e:
            print(f"Macro snapshot error: {e}")
            self.current_macro_snapshot = None
        
        # Get filter settings
        filter_earnings = self.filter_earnings_var.get() if hasattr(self, 'filter_earnings_var') else False
        filter_ml = self.filter_ml_var.get() if hasattr(self, 'filter_ml_var') else False
        
        self.status.config(text=f"Scanning {len(tickers)} stocks...")
        self.results_tree.delete(*self.results_tree.get_children())
        self.results = []  # Displayed results
        self.all_scan_results = []  # ALL results (for tracker logging)
        filtered_count = 0
        
        def scan():
            nonlocal filtered_count
            for ticker in tickers:
                try:
                    result = self.analyze_stock(ticker)
                    if result:
                        # ALWAYS store in all_scan_results for tracker
                        self.all_scan_results.append(result)
                        
                        # Apply filters for DISPLAY only
                        skip = False
                        
                        # Filter: Skip if earnings within 3 days
                        if filter_earnings:
                            days = result.get('days_to_earnings')
                            if days is not None and days <= 3:
                                skip = True
                                filtered_count += 1
                        
                        # Filter: Skip if ML score too low
                        if filter_ml and not skip:
                            ml = result.get('ml_score')
                            threshold = int(self.ml_threshold_var.get()) if hasattr(self, 'ml_threshold_var') else 50
                            if ml is None or ml < threshold:
                                skip = True
                                filtered_count += 1
                        
                        if not skip:
                            self.results.append(result)
                            self.root.after(0, lambda r=result: self.add_result_row(r))
                except Exception as e:
                    print(f"Error scanning {ticker}: {e}")
            
            # Show completion with filter info
            total = len(self.all_scan_results)
            shown = len(self.results)
            if filtered_count > 0:
                msg = f"Done! {shown} shown, {total} total ({filtered_count} filtered - all logged to tracker)"
            else:
                msg = f"Done! {total} stocks scanned"
            self.root.after(0, lambda: self.status.config(text=msg))
        
        threading.Thread(target=scan, daemon=True).start()
    
    def analyze_stock(self, ticker):
        """Analyze a single stock using MULTIPLE DATA SOURCES - OPTIMIZED"""
        
        # Quick skip for known dead tickers
        if not hasattr(self, '_dead_tickers'):
            self._dead_tickers = set()
        if ticker in self._dead_tickers:
            return None
        
        if hasattr(self, 'status') and self.status:
            try:
                self.status.config(text=f"Analyzing {ticker}...")
            except:
                pass
        
        # === SOURCE 1: YAHOO FINANCE ===
        try:
            stock = yf_limiter.get_ticker(ticker)
            hist = stock.history(period="3mo")
            info = stock.info
        except Exception as e:
            self._dead_tickers.add(ticker)
            return None
        
        if hist.empty or len(hist) < 20:
            self._dead_tickers.add(ticker)
            return None
        
        # Quick check for valid data
        if not info or info.get('regularMarketPrice') is None and info.get('currentPrice') is None:
            self._dead_tickers.add(ticker)
            return None
        
        price = hist['Close'].iloc[-1]
        
        # === BREAKOUT SIGNALS ===
        signals = []
        breakout_score = 0
        risk_score = 0  # Initialize early - risk factors add to this throughout
        criteria_met = []  # Track which criteria qualified this stock for ML learning
        
        # Volume surge
        avg_vol = hist['Volume'].mean()
        recent_vol = hist['Volume'].iloc[-5:].mean()
        if avg_vol > 0 and recent_vol > avg_vol * 1.5:
            signals.append(f"📊 Vol surge {recent_vol/avg_vol:.1f}x")
            breakout_score += 25
            criteria_met.append(f"volume_surge:>1.5x:{recent_vol/avg_vol:.1f}")
        
        # Near 52-week high
        high_52 = info.get('fiftyTwoWeekHigh', 0)
        if high_52 and price >= high_52 * 0.9:
            signals.append("📈 Near 52w high")
            breakout_score += 20
            pct_from_high = (price / high_52) * 100
            criteria_met.append(f"near_52w_high:>90%:{pct_from_high:.1f}")
        
        # Strong recent momentum
        if len(hist) >= 10:
            pct_2w = (price - hist['Close'].iloc[-10]) / hist['Close'].iloc[-10] * 100
            if pct_2w > 10:
                signals.append(f"🔥 +{pct_2w:.0f}% in 2 weeks")
                breakout_score += 25
                criteria_met.append(f"momentum_2w:>10%:{pct_2w:.1f}")
        
        # MA crossover
        if len(hist) >= 50:
            ma20 = hist['Close'].iloc[-20:].mean()
            ma50 = hist['Close'].iloc[-50:].mean()
            if ma20 > ma50:
                signals.append("↗️ Bullish MA cross")
                breakout_score += 15
                criteria_met.append("ma_bullish_cross")
        
        # === FETCH EXTERNAL DATA IN PARALLEL ===
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        insider = {'buys': 0, 'sells': 0, 'signal': None}
        short_data = {'short_percent': 0, 'signal': None}
        finviz_data = {'rating': None, 'target': None, 'news': []}
        
        def fetch_insider():
            return self.insider.get_activity(ticker)
        def fetch_short():
            return self.short.get_short_data(ticker)
        def fetch_finviz():
            return self.finviz.get_data(ticker)
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {
                executor.submit(fetch_insider): 'insider',
                executor.submit(fetch_short): 'short',
                executor.submit(fetch_finviz): 'finviz'
            }
            for future in as_completed(futures, timeout=5):
                try:
                    key = futures[future]
                    if key == 'insider':
                        insider = future.result()
                    elif key == 'short':
                        short_data = future.result()
                    elif key == 'finviz':
                        finviz_data = future.result()
                except:
                    pass  # Use defaults on timeout/error
        
        # === PROCESS INSIDER DATA ===
        insider_signal = insider.get('signal')
        if insider_signal:
            signals.append(insider_signal)
            if 'BUYING' in insider_signal:
                breakout_score += 30  # Big boost for insider buying!
                criteria_met.append(f"insider_buying:{insider.get('buys', 0)}")
        
        # === PROCESS SHORT DATA ===
        short_signal = short_data.get('signal')
        short_pct = short_data.get('short_percent', 0)
        if short_signal:
            signals.append(short_signal)
            if 'SQUEEZE' in short_signal:
                breakout_score += 25  # High short = squeeze potential
                criteria_met.append(f"short_squeeze_potential:{short_pct:.1f}")
        
        # === PROCESS FINVIZ DATA ===
        target_price = finviz_data.get('target')
        rating = finviz_data.get('rating')  # 1=Strong Buy, 5=Strong Sell
        news = finviz_data.get('news', [])
        rsi = finviz_data.get('rsi')
        rel_volume = finviz_data.get('rel_volume')
        earnings = finviz_data.get('earnings')
        inst_trans = finviz_data.get('inst_trans')
        insider_trans = finviz_data.get('insider_trans')
        
        # Analyst target upside
        if target_price and target_price > price * 1.2:
            upside = (target_price - price) / price * 100
            signals.append(f"🎯 Analyst target +{upside:.0f}%")
            breakout_score += 15
            criteria_met.append(f"analyst_upside:>20%:{upside:.1f}")
        
        # Strong analyst rating
        if rating and rating <= 2.0:
            signals.append(f"⭐ Analyst rating: {rating}/5")
            breakout_score += 10
            criteria_met.append(f"analyst_rating:<2:{rating:.1f}")
        
        # RSI oversold = potential bounce
        if rsi and rsi < 30:
            signals.append(f"📉 RSI oversold ({rsi:.0f}) - bounce potential")
            breakout_score += 15
            criteria_met.append(f"rsi_oversold:<30:{rsi:.0f}")
        
        # Unusual volume from Finviz
        if rel_volume and rel_volume > 2.0:
            signals.append(f"🔊 Unusual volume {rel_volume:.1f}x normal")
            breakout_score += 20
            criteria_met.append(f"unusual_volume:>2x:{rel_volume:.1f}")
        
        # Institutional buying
        if inst_trans:
            try:
                inst_pct = float(inst_trans.replace('%', ''))
                if inst_pct > 1:
                    signals.append(f"🏦 Institutions buying +{inst_pct:.1f}%")
                    breakout_score += 20
                    criteria_met.append(f"inst_buying:>1%:{inst_pct:.1f}")
            except: pass
        
        # Insider transactions from Finviz
        if insider_trans:
            try:
                ins_pct = float(insider_trans.replace('%', ''))
                if ins_pct > 0.5:
                    signals.append(f"👔 Insider accumulation +{ins_pct:.1f}%")
                    breakout_score += 25
                    criteria_met.append(f"insider_accumulation:>0.5%:{ins_pct:.1f}")
            except: pass
        
        # Upcoming earnings (catalyst!)
        if earnings and 'AMC' in earnings or 'BMO' in earnings:
            signals.append(f"📅 Earnings soon: {earnings}")
            # Earnings can go either way - just flag it
        
        # === NEW: FUNDAMENTAL DATA SIGNALS ===
        pe = finviz_data.get('pe')
        forward_pe = finviz_data.get('forward_pe')
        peg = finviz_data.get('peg')
        short_float = finviz_data.get('short_float')
        profit_margin = finviz_data.get('profit_margin')
        
        # P/E Ratio signals
        if pe and forward_pe:
            if forward_pe < pe * 0.8:  # Forward P/E is 20%+ lower = earnings growth expected
                signals.append(f"📈 EPS growth expected (P/E {pe:.0f}→{forward_pe:.0f})")
                breakout_score += 10
                criteria_met.append(f"eps_growth_expected:{pe:.0f}->{forward_pe:.0f}")
            elif pe < 15 and forward_pe < 15:
                signals.append(f"💰 Value play (P/E {pe:.0f})")
                breakout_score += 5
                criteria_met.append(f"value_pe:<15:{pe:.0f}")
        elif pe:
            if pe < 10:
                signals.append(f"💰 Deep value (P/E {pe:.0f})")
                breakout_score += 5
                criteria_met.append(f"deep_value_pe:<10:{pe:.0f}")
            elif pe > 50:
                signals.append(f"⚠️ High valuation (P/E {pe:.0f})")
                risk_score += 10
        
        # PEG Ratio - growth at reasonable price
        if peg:
            if peg < 1.0:
                signals.append(f"🎯 Undervalued growth (PEG {peg:.1f})")
                breakout_score += 15
                criteria_met.append(f"undervalued_peg:<1:{peg:.1f}")
            elif peg > 2.5:
                signals.append(f"⚠️ Overvalued vs growth (PEG {peg:.1f})")
                risk_score += 5
        
        # Short Interest signals
        if short_float:
            try:
                short_pct = float(short_float.replace('%', ''))
                if short_pct > 20:
                    signals.append(f"🔥 High short interest {short_pct:.0f}% (squeeze potential)")
                    breakout_score += 15
                    criteria_met.append(f"high_short:>20%:{short_pct:.0f}")
                elif short_pct > 10:
                    signals.append(f"📊 Elevated shorts {short_pct:.0f}%")
                    breakout_score += 5
                    criteria_met.append(f"elevated_short:>10%:{short_pct:.0f}")
            except: pass
        
        # Profit margin signal
        if profit_margin:
            try:
                margin_pct = float(profit_margin.replace('%', ''))
                if margin_pct > 20:
                    signals.append(f"💎 High margin {margin_pct:.0f}%")
                    breakout_score += 5
                    criteria_met.append(f"high_margin:>20%:{margin_pct:.0f}")
                elif margin_pct < 0:
                    signals.append(f"⚠️ Unprofitable (margin {margin_pct:.0f}%)")
                    risk_score += 10
            except: pass
        
        # === SOURCE 5: NEWS SENTIMENT ANALYSIS ===
        # Combine Finviz news + Yahoo news for better coverage
        news_risk_score = 0  # Initialize BEFORE any calls that might fail
        stocktwits_risk = 0  # Initialize BEFORE any calls that might fail
        stocktwits = {}
        news_analysis = {'signal': None, 'score': 0, 'bullish_count': 0, 'bearish_count': 0, 
                         'catalysts': [], 'catalyst_signals': []}
        all_news = news  # Default to just Finviz news
        
        try:
            yahoo_news = self.news_sentiment.get_yahoo_news(ticker)
            all_news = news + yahoo_news
            news_analysis = self.news_sentiment.analyze_headlines(all_news)
            
            # Add catalyst signals FIRST (these are the important ones for ML)
            # Each catalyst becomes its own signal that ML can learn from
            for catalyst_signal in news_analysis.get('catalyst_signals', []):
                signals.append(catalyst_signal)
            
            # Add general sentiment signal
            if news_analysis['signal'] and not news_analysis.get('catalysts'):
                # Only add generic sentiment if no specific catalysts found
                signals.append(news_analysis['signal'])
            
            if news_analysis['score'] > 0:
                breakout_score += min(news_analysis['score'], 50)  # Raised cap for catalysts
            else:
                news_risk_score = min(abs(news_analysis['score']), 50)  # Raised cap
        except:
            pass
        
        # === SOURCE 6: STOCKTWITS SOCIAL SENTIMENT ===
        try:
            stocktwits = self.news_sentiment.get_stocktwits_sentiment(ticker)
            
            # Add ALL social signals (trending, popular, sentiment)
            for social_signal in stocktwits.get('all_signals', []):
                signals.append(social_signal)
                # Score based on signal type
                if '🔥' in social_signal:  # Trending
                    breakout_score += 20
                elif '👀' in social_signal:  # Popular
                    breakout_score += 10
                elif '🐂' in social_signal:  # Bullish
                    breakout_score += 15
                elif '🐻' in social_signal:  # Bearish
                    stocktwits_risk = 15
            
            # Fallback to old signal if no all_signals
            if not stocktwits.get('all_signals') and stocktwits.get('signal'):
                signals.append(stocktwits['signal'])
                if '🐂' in stocktwits['signal']:
                    breakout_score += 15
                elif '🐻' in stocktwits['signal']:
                    stocktwits_risk = 15
        except:
            pass
        
        # === SOURCE 7: REDDIT/WSB MENTIONS (Social Momentum) ===
        try:
            reddit = self.news_sentiment.get_reddit_mentions(ticker)
            if reddit.get('signal'):
                signals.append(reddit['signal'])
                if reddit.get('is_trending'):
                    breakout_score += 25  # Strong signal if trending on WSB
                else:
                    breakout_score += 10  # Mild signal if just mentioned
        except:
            pass
        
        # === RISK FACTORS ===
        risks = []
        risk_score += news_risk_score + stocktwits_risk  # Add news/social risk to existing
        
        # Overextended
        if len(hist) >= 50:
            ma50 = hist['Close'].iloc[-50:].mean()
            extension = (price - ma50) / ma50 * 100
            if extension > 30:
                risks.append(f"⚠️ Overextended {extension:.0f}%")
                risk_score += 30
        
        # High volatility
        daily_ret = hist['Close'].pct_change().dropna()
        volatility = daily_ret.std() * 100
        if volatility > 5:
            risks.append(f"📉 Volatile {volatility:.1f}%/day")
            risk_score += 20
        
        # Declining volume
        if avg_vol > 0 and recent_vol < avg_vol * 0.5:
            risks.append("🔻 Volume drying up")
            risk_score += 15
        
        # Negative fundamentals
        if info.get('revenueGrowth', 0) and info['revenueGrowth'] < -0.1:
            risks.append("📉 Revenue declining")
            risk_score += 20
        
        # Insider selling (from insider data)
        if insider_signal and 'SELLING' in insider_signal:
            risks.append("🔴 Insider selling")
            risk_score += 25
        
        # Insider selling from Finviz
        if insider_trans:
            try:
                ins_pct = float(insider_trans.replace('%', ''))
                if ins_pct < -1:
                    risks.append(f"👔 Insiders dumping {ins_pct:.1f}%")
                    risk_score += 20
            except: pass
        
        # Institutional selling
        if inst_trans:
            try:
                inst_pct = float(inst_trans.replace('%', ''))
                if inst_pct < -2:
                    risks.append(f"🏦 Institutions selling {inst_pct:.1f}%")
                    risk_score += 15
            except: pass
        
        # RSI overbought = potential pullback
        if rsi and rsi > 70:
            risks.append(f"📈 RSI overbought ({rsi:.0f}) - pullback risk")
            risk_score += 15
        
        # Bad analyst rating
        if rating and rating >= 4.0:
            risks.append(f"⭐ Poor analyst rating: {rating}/5")
            risk_score += 15
        
        # Very high short = risky if fundamentals weak
        if short_pct > 30:
            risks.append(f"⚠️ Very high short {short_pct:.0f}%")
            risk_score += 15
        
        # === EARNINGS PROXIMITY CHECK ===
        days_to_earnings = None
        earnings_warning = None
        if earnings:
            try:
                # Parse earnings date from Finviz format (e.g., "Feb 15 AMC" or "Jan 28 BMO")
                import re
                from datetime import datetime, timedelta
                
                # Extract date portion
                match = re.search(r'([A-Za-z]{3})\s+(\d{1,2})', earnings)
                if match:
                    month_str, day_str = match.groups()
                    month_map = {'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
                                 'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12}
                    month = month_map.get(month_str, None)
                    if month:
                        year = datetime.now().year
                        earnings_date = datetime(year, month, int(day_str))
                        # If date is in the past, assume next year
                        if earnings_date < datetime.now():
                            earnings_date = datetime(year + 1, month, int(day_str))
                        days_to_earnings = (earnings_date - datetime.now()).days
                        
                        # Add warning if earnings are very close
                        if days_to_earnings <= 3:
                            earnings_warning = f"⚡ EARNINGS IN {days_to_earnings}D - HIGH RISK"
                            risks.append(earnings_warning)
                            risk_score += 25  # High risk for imminent earnings
                        elif days_to_earnings <= 7:
                            earnings_warning = f"📅 Earnings in {days_to_earnings} days"
                            risks.append(earnings_warning)
                            risk_score += 10
            except:
                pass
        
        # === VERDICT (STRICTER - based on actual win rate data) ===
        # Data showed: net 30-50 has best win rates, very high scores underperform
        net = breakout_score - risk_score
        
        # Base verdict from net score - STRICTER thresholds
        if net >= 55:
            # Very high scores actually underperform - cap at BUY, not STRONG BUY
            base_verdict = "📈 BUY"
            verdict_strength = 3
        elif net >= 35:
            base_verdict = "📈 BUY"
            verdict_strength = 3
        elif net >= 15:
            base_verdict = "👁️ WATCH"
            verdict_strength = 2
        elif net >= 0:
            base_verdict = "⚠️ CAUTION"
            verdict_strength = 1
        else:
            base_verdict = "🛑 AVOID"
            verdict_strength = 0
        
        verdict = base_verdict  # Start with base
        
        # Risk level
        if risk_score >= 50:
            risk_level = "HIGH"
        elif risk_score >= 25:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        # === ML SCORING ===
        ml_result = None
        ml_score = None
        ml_reasons = []
        ml_warnings = []
        news_score = None
        combined_score = None
        macro_env = None
        try:
            # Convert signals to format MLScorer expects
            ml_signals = []
            for s in signals:
                if not s:
                    continue
                s_lower = s.lower()
                # Extract key terms
                if 'vol' in s_lower or 'volume' in s_lower:
                    ml_signals.append('Volume Surge')
                if '52w' in s_lower or '52-week' in s_lower or 'high' in s_lower:
                    ml_signals.append('Near 52-Week High')
                if 'momentum' in s_lower or '2 weeks' in s_lower:
                    ml_signals.append('Strong Momentum')
                if 'ma cross' in s_lower or 'bullish ma' in s_lower or 'above' in s_lower:
                    ml_signals.append('Above Moving Averages')
                if 'rsi oversold' in s_lower:
                    ml_signals.append('RSI Oversold')
                elif 'rsi overbought' in s_lower:
                    ml_signals.append('RSI Overbought')
                elif 'rsi' in s_lower and ('sweet' in s_lower or '40-70' in s_lower or 'healthy' in s_lower or 'neutral' in s_lower or 'balanced' in s_lower):
                    ml_signals.append('RSI in Sweet Spot')
                if 'breakout' in s_lower or 'breaking' in s_lower or 'resistance' in s_lower:
                    ml_signals.append('Breakout Pattern')
            
            # Check MACD from price data (optimized - single calculation)
            if len(hist) >= 26:
                close = hist['Close']
                ema12 = close.ewm(span=12, adjust=False).mean()
                ema26 = close.ewm(span=26, adjust=False).mean()
                macd_line = ema12 - ema26
                signal_line = macd_line.ewm(span=9, adjust=False).mean()
                if macd_line.iloc[-1] > signal_line.iloc[-1]:
                    ml_signals.append('MACD Bullish')
                else:
                    ml_signals.append('MACD Bearish')
            
            # Get sector/market cap
            sector = info.get('sector', '')
            market_cap = info.get('marketCap', 0)
            cap_size = 'LARGE' if market_cap > 10e9 else ('MID' if market_cap > 2e9 else 'SMALL')
            
            # Extract technical factors for ML
            rsi_val = rsi  # Already extracted from finviz_data above
            vol_ratio = rel_volume  # Already extracted from finviz_data above
            
            # Calculate volatility from hist if available
            volatility_val = None
            if len(hist) >= 20:
                daily_returns = hist['Close'].pct_change().dropna()
                volatility_val = daily_returns.std() * 100 * (252 ** 0.5)  # Annualized %
            
            ml_result = self.ml_scorer.score_stock(
                ticker, ml_signals, 
                sector=sector, 
                market_cap=cap_size,
                rsi=rsi_val,
                volatility=volatility_val,
                volume_ratio=vol_ratio,
                industry=info.get('industry')
            )
            if ml_result:
                ml_score = ml_result.get('ml_score')
                ml_reasons = ml_result.get('reasons', [])
                ml_warnings = ml_result.get('warnings', [])
                news_score = ml_result.get('news_score')
                combined_score = ml_result.get('combined_score')
                macro_env = ml_result.get('macro_environment')
        except Exception as e:
            print(f"ML scoring error for {ticker}: {e}")
        
        # === SMART VERDICT (ML + Earnings Adjusted) ===
        # Data shows: ML 50-59 has best win rate (55%), ML >= 70 underperforms (24%)
        if ml_score is not None:
            # Downgrade if ML score indicates poor signal history
            if ml_score < 35 and verdict_strength >= 3:  # BUY
                verdict = "👁️ WATCH"  # Downgrade: ML says bad signals
                ml_warnings.append("⚠️ Downgraded: ML detected poor signal history")
            elif ml_score < 25 and verdict_strength >= 2:  # Even WATCH
                verdict = "⚠️ CAUTION"
                ml_warnings.append("⚠️ Downgraded: Very poor ML score")
            
            # UPGRADE to STRONG BUY only if ML is in the "sweet spot" (50-65)
            if 50 <= ml_score <= 65 and verdict_strength >= 3:  # BUY with good ML
                verdict = "🚀 STRONG BUY"
                verdict_strength = 4
                ml_reasons.append("✨ Upgraded: ML sweet spot (50-65 = highest win rate)")
            
            # WARN if ML is very high (counterintuitively bad)
            if ml_score >= 70:
                ml_warnings.append("⚠️ Note: Very high ML scores have historically underperformed")
        
        # Override to CAUTION if earnings are imminent (within 3 days)
        if days_to_earnings is not None and days_to_earnings <= 3:
            if verdict_strength >= 3:  # Was BUY or STRONG BUY
                verdict = "⚡ EARNINGS SOON"  # Special verdict
        
        return {
            'ticker': ticker,
            'price': price,
            'signals': signals,
            'risks': risks,
            'ml_score': ml_score,
            'ml_reasons': ml_reasons,
            'ml_warnings': ml_warnings,
            'ml_confidence': ml_result.get('confidence') if ml_result else None,
            'ml_timing': ml_result.get('timing') if ml_result else None,
            'news_score': news_score,
            'combined_score': combined_score,
            'macro_env': macro_env,
            'breakout_score': breakout_score,
            'risk_score': risk_score,
            'risk_level': risk_level,
            'verdict': verdict,
            'name': info.get('longName', ticker),
            'criteria_met': criteria_met,  # List of criteria that qualified this stock
            # Extra data from multiple sources
            'insider_buys': insider.get('buys', 0),
            'insider_sells': insider.get('sells', 0),
            'short_percent': short_pct,
            'analyst_target': target_price,
            'analyst_rating': rating,
            'news': all_news,  # Combined Finviz + Yahoo news
            # New Finviz data
            'rsi': rsi,
            'rel_volume': rel_volume,
            'earnings': earnings,
            'days_to_earnings': days_to_earnings,  # NEW: Days until earnings
            'inst_trans': inst_trans,
            'insider_trans': insider_trans,
            'finviz_short': finviz_data.get('short_float'),
            # NEW: Fundamental data for ML learning
            'pe_ratio': finviz_data.get('pe'),
            'forward_pe': finviz_data.get('forward_pe'),
            'peg_ratio': finviz_data.get('peg'),
            'profit_margin': finviz_data.get('profit_margin'),
            # News sentiment analysis
            'news_sentiment': news_analysis,
            'stocktwits': stocktwits
        }
    
    def add_result_row(self, result):
        """Add a result to the tree - now with catalyst and earnings display"""
        ml_score = result.get('ml_score', '-')
        ml_display = f"{ml_score:.0f}" if isinstance(ml_score, (int, float)) else '-'
        
        # Extract catalyst from signals (🎯 signals)
        catalyst_display = ""
        for sig in result.get('signals', []):
            if '🎯' in sig or 'Catalyst:' in sig:
                # Clean up the catalyst name for display
                catalyst_display = sig.replace('🎯 Catalyst: ', '').replace('🎯 ', '')[:18]
                break
        
        # Also check for social/trending signals as secondary catalyst
        if not catalyst_display:
            for sig in result.get('signals', []):
                if '🦍' in sig or '🔥' in sig or 'WSB' in sig or 'Trending' in sig:
                    catalyst_display = sig[:18]
                    break
        
        # Format earnings display
        days_to_earnings = result.get('days_to_earnings')
        earnings_raw = result.get('earnings', '')
        if days_to_earnings is not None:
            if days_to_earnings <= 3:
                earnings_display = f"⚡{days_to_earnings}d"
            elif days_to_earnings <= 7:
                earnings_display = f"📅{days_to_earnings}d"
            elif days_to_earnings <= 14:
                earnings_display = f"{days_to_earnings}d"
            else:
                earnings_display = earnings_raw[:10] if earnings_raw else "-"
        else:
            earnings_display = earnings_raw[:10] if earnings_raw else "-"
        
        self.results_tree.insert('', tk.END, values=(
            result['ticker'],
            f"${result['price']:.2f}",
            catalyst_display or "-",
            earnings_display,
            ml_display,
            result['risk_level'],
            result['verdict']
        ))
        
        # Bind selection
        self.results_tree.bind('<<TreeviewSelect>>', self.show_details)
    
    def show_details(self, event):
        """Show details for selected stock"""
        sel = self.results_tree.selection()
        if not sel:
            return
        
        item = self.results_tree.item(sel[0])
        ticker = item['values'][0]
        
        result = next((r for r in self.results if r['ticker'] == ticker), None)
        if not result:
            return
        
        self.details.delete('1.0', tk.END)
        
        text = f"═══ {result['ticker']} - {result['name']} ═══\n\n"
        text += f"Price: ${result['price']:.2f}  |  Verdict: {result['verdict']}\n"
        text += f"Scores: Breakout {result['breakout_score']} | Risk {result['risk_score']}"
        ml_score = result.get('ml_score')
        if ml_score:
            text += f" | ML: {ml_score:.0f}"
        text += "\n\n"
        
        # ========== CATALYST SECTION (NEW - PROMINENT) ==========
        catalysts = []
        social_signals = []
        for sig in result.get('signals', []):
            if '🎯' in sig or 'Catalyst:' in sig:
                catalysts.append(sig)
            elif '🦍' in sig or '🔥' in sig or '🐂' in sig or '🐻' in sig or 'WSB' in sig or 'StockTwits' in sig:
                social_signals.append(sig)
        
        if catalysts:
            text += "🎯 CATALYSTS DETECTED:\n"
            for cat in catalysts:
                text += f"   ★ {cat}\n"
            text += "\n"
        
        if social_signals:
            text += "📱 SOCIAL MOMENTUM:\n"
            for soc in social_signals:
                text += f"   → {soc}\n"
            text += "\n"
        
        # ML INSIGHTS section
        if ml_score:
            text += "🧠 ML INSIGHTS:\n"
            text += f"   ML Score: {ml_score:.0f}/100"
            
            # Show confidence if available
            ml_conf = result.get('ml_confidence')
            if ml_conf and isinstance(ml_conf, dict):
                conf_emoji = ml_conf.get('emoji', '')
                conf_level = ml_conf.get('level', '')
                conf_pct = ml_conf.get('pct', 0)
                avg_samples = ml_conf.get('avg_samples', 0)
                factors = ml_conf.get('factors_matched', 0)
                text += f"  |  {conf_emoji} {conf_level} Confidence ({conf_pct}%)\n"
                text += f"   Data: {avg_samples} avg samples, {factors} factors matched\n"
            else:
                text += "\n"
            
            for r in result.get('ml_reasons', []):
                text += f"   {r}\n"
            for w in result.get('ml_warnings', []):
                text += f"   {w}\n"
            
            # Show timing prediction if available
            ml_timing = result.get('ml_timing')
            if ml_timing and ml_timing.get('expected_days_to_5pct'):
                text += "\n   ⏱️ EXPECTED TIMING:\n"
                speed = ml_timing.get('speed_rating', '')
                if speed:
                    text += f"   {speed}\n"
                
                days_5 = ml_timing.get('expected_days_to_5pct')
                days_10 = ml_timing.get('expected_days_to_10pct')
                days_peak = ml_timing.get('expected_days_to_peak')
                
                if days_5:
                    text += f"   → +5% target: ~{days_5:.0f} days"
                    chance_7d = ml_timing.get('chance_5pct_in_7d')
                    if chance_7d:
                        text += f" ({chance_7d:.0f}% chance in 7 days)"
                    text += "\n"
                
                if days_10:
                    text += f"   → +10% target: ~{days_10:.0f} days\n"
                
                if days_peak:
                    peak_ret = ml_timing.get('expected_peak_return')
                    text += f"   → Peak: ~{days_peak:.0f} days"
                    if peak_ret:
                        text += f" (+{peak_ret:.1f}%)"
                    text += "\n"
                
                max_dd = ml_timing.get('expected_max_drawdown')
                if max_dd:
                    text += f"   ⚠️ Typical drawdown: {max_dd:.1f}%\n"
                
                timing_range = ml_timing.get('typical_range')
                if timing_range:
                    text += f"   📊 Range: {timing_range}\n"
            
            text += "\n"
        
        text += "📊 BREAKOUT SIGNALS:\n"
        # Show non-catalyst signals here
        other_signals = [s for s in result['signals'] if s not in catalysts and s not in social_signals]
        for s in other_signals:
            text += f"  ✓ {s}\n"
        if not other_signals:
            text += "  (see catalysts above)\n"
        
        text += "\n⚠️ RISK FACTORS:\n"
        for r in result.get('risks', []):
            text += f"  • {r}\n"
        if not result.get('risks'):
            text += "  (none - low risk)\n"
        
        # Show multi-source data
        text += "\n━━━ DATA SOURCES ━━━\n"
        text += "[Yahoo] Price, Volume, Fundamentals\n"
        text += "[OpenInsider] Insider Trades\n"
        text += "[Finviz] Analyst, RSI, Short, News\n"
        
        text += "\n━━━ KEY METRICS ━━━\n"
        text += f"👔 Insider (OpenInsider): {result.get('insider_buys', 0)} buys / {result.get('insider_sells', 0)} sells\n"
        
        # Finviz insider trans
        ins_trans = result.get('insider_trans')
        if ins_trans:
            text += f"👔 Insider Trans (Finviz): {ins_trans}\n"
        
        # Institutional
        inst_trans = result.get('inst_trans')
        if inst_trans:
            text += f"🏦 Institutional Trans: {inst_trans}\n"
        
        # Short interest
        finviz_short = result.get('finviz_short')
        if finviz_short:
            text += f"🩳 Short Float: {finviz_short}\n"
        
        # RSI
        rsi = result.get('rsi')
        if rsi:
            text += f"📊 RSI(14): {rsi:.0f}"
            if rsi < 30: text += " (OVERSOLD)"
            elif rsi > 70: text += " (OVERBOUGHT)"
            text += "\n"
        
        # Relative volume
        rel_vol = result.get('rel_volume')
        if rel_vol:
            text += f"🔊 Relative Volume: {rel_vol:.2f}x\n"
        
        # Earnings
        earnings = result.get('earnings')
        if earnings:
            text += f"📅 Earnings: {earnings}\n"
        
        # Analyst
        target = result.get('analyst_target')
        if target:
            upside = (target - result['price']) / result['price'] * 100
            text += f"🎯 Analyst Target: ${target:.2f} ({upside:+.0f}%)\n"
        
        rating = result.get('analyst_rating')
        if rating:
            rating_text = {1: "Strong Buy", 2: "Buy", 3: "Hold", 4: "Sell", 5: "Strong Sell"}
            text += f"⭐ Analyst Rating: {rating:.1f}/5 ({rating_text.get(int(rating), '')})\n"
        
        # StockTwits sentiment
        stocktwits = result.get('stocktwits', {})
        if stocktwits.get('bullish', 0) + stocktwits.get('bearish', 0) > 0:
            text += f"\n🐦 STOCKTWITS SENTIMENT:\n"
            text += f"  Bullish: {stocktwits.get('bullish', 0)} | Bearish: {stocktwits.get('bearish', 0)}\n"
            if stocktwits.get('watchlist_count'):
                text += f"  Watchlist: {stocktwits['watchlist_count']:,} users\n"
        
        # News sentiment summary
        news_sentiment = result.get('news_sentiment', {})
        if news_sentiment.get('bullish_count', 0) + news_sentiment.get('bearish_count', 0) > 0:
            text += f"\n📊 NEWS SENTIMENT:\n"
            text += f"  Bullish headlines: {news_sentiment.get('bullish_count', 0)}\n"
            text += f"  Bearish headlines: {news_sentiment.get('bearish_count', 0)}\n"
            text += f"  Score: {news_sentiment.get('score', 0):+d}\n"
        
        # Recent news
        news = result.get('news', [])
        if news:
            text += "\n📰 LATEST NEWS:\n"
            for headline in news[:5]:  # Show more headlines
                text += f"  • {headline}\n"
        
        text += "\n💡 Double-click to add to watchlist"
        
        self.details.insert('1.0', text)
    
    def add_result_to_watchlist(self, event):
        """Double-click to add to watchlist"""
        sel = self.results_tree.selection()
        if not sel:
            return
        
        item = self.results_tree.item(sel[0])
        ticker = item['values'][0]
        price = float(item['values'][1].replace('$', ''))
        
        result = next((r for r in self.results if r['ticker'] == ticker), None)
        name = result['name'] if result else ticker
        
        self.add_to_watchlist(ticker, price, name)
    
    # ===== WATCHLIST =====
    
    def add_to_watchlist(self, ticker, price, name="", source="SCAN", breakout_score=0, verdict_override=None):
        """Add stock to watchlist with source tracking"""
        if any(w['ticker'] == ticker for w in self.watchlist):
            messagebox.showinfo("Info", f"{ticker} already in watchlist")
            return
        
        # Create watchlist entry with price history timeline
        now = datetime.now().isoformat()
        verdict = verdict_override if verdict_override else self._get_verdict_for_ticker(ticker)
        
        self.watchlist.append({
            'ticker': ticker,
            'name': name,
            'added_price': price,
            'current_price': price,
            'added_date': now,
            'verdict': verdict,  # Save the original verdict
            'source': source,  # Track where it came from (SCAN, BREAKOUT, MANUAL)
            'breakout_score': breakout_score,  # Track breakout score if from breakouts
            'notes': '',  # User notes for this stock
            'price_history': [
                {'date': now, 'price': price}  # First entry in timeline
            ]
        })
        
        self.save_json("watchlist.json", self.watchlist)
        self.refresh_watchlist()
        
        # Show source in status message
        source_text = f"[{source}]" if source != "SCAN" else ""
        score_text = f" (Score: {breakout_score})" if breakout_score else ""
        self.status.config(text=f"Added {ticker} @ ${price:.2f} {source_text}{score_text} - tracking started!")
    
    def _get_verdict_for_ticker(self, ticker):
        """Get the verdict we gave when adding to watchlist"""
        result = next((r for r in self.results if r['ticker'] == ticker), None)
        if result:
            return result.get('verdict', 'N/A')
        return 'Manual Add'
    
    def add_manual_ticker(self):
        """Add ticker manually"""
        ticker = self.add_entry.get().upper().strip()
        if not ticker:
            return
        
        self.status.config(text=f"Adding {ticker}...")
        
        def fetch():
            try:
                stock = yf_limiter.get_ticker(ticker)
                info = stock.info
                price = info.get('currentPrice') or info.get('regularMarketPrice', 0)
                name = info.get('longName', ticker)
                
                self.root.after(0, lambda: self.add_to_watchlist(ticker, price, name, source='MANUAL'))
                self.root.after(0, lambda: self.add_entry.delete(0, tk.END))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        
        threading.Thread(target=fetch, daemon=True).start()
    
    def remove_from_watchlist(self, event):
        """Right-click to remove"""
        sel = self.watch_tree.selection()
        if not sel:
            return
        
        item = self.watch_tree.item(sel[0])
        ticker = item['values'][0]
        
        if messagebox.askyesno("Remove", f"Remove {ticker} from watchlist?"):
            self.watchlist = [w for w in self.watchlist if w['ticker'] != ticker]
            self.save_json("watchlist.json", self.watchlist)
            self.refresh_watchlist()
    
    def update_watchlist(self):
        """Update all prices and record to history timeline"""
        self.status.config(text="Updating prices and recording timeline...")
        
        def update():
            now = datetime.now().isoformat()
            
            for item in self.watchlist:
                try:
                    stock = yf_limiter.get_ticker(item['ticker'])
                    info = stock.info
                    new_price = info.get('currentPrice') or info.get('regularMarketPrice', item['added_price'])
                    item['current_price'] = new_price
                    
                    # Initialize price_history if missing (for old watchlist entries)
                    if 'price_history' not in item:
                        item['price_history'] = [
                            {'date': item.get('added_date', now), 'price': item['added_price']}
                        ]
                    
                    # Add new price point to timeline
                    item['price_history'].append({
                        'date': now,
                        'price': new_price
                    })
                    
                    # Keep last 100 entries to prevent file bloat
                    if len(item['price_history']) > 100:
                        item['price_history'] = item['price_history'][-100:]
                        
                except Exception as e:
                    print(f"Error updating {item['ticker']}: {e}")
            
            self.save_json("watchlist.json", self.watchlist)
            self.root.after(0, self.refresh_watchlist)
            self.root.after(0, lambda: self.status.config(text=f"Prices updated! Timeline recorded."))
        
        threading.Thread(target=update, daemon=True).start()
    
    def refresh_watchlist(self):
        """Refresh the watchlist display with accuracy tracking"""
        self.watch_tree.delete(*self.watch_tree.get_children())
        
        correct_calls = 0
        total_calls = 0
        
        for w in self.watchlist:
            added = w['added_price']
            current = w.get('current_price', added)
            change = current - added
            pct = (change / added * 100) if added > 0 else 0
            
            # Calculate days since added
            try:
                added_date = datetime.fromisoformat(w.get('added_date', datetime.now().isoformat()))
                days = (datetime.now() - added_date).days
            except:
                days = 0
            
            # Get original verdict
            verdict = w.get('verdict', 'N/A')
            
            # Get source and breakout score
            source = w.get('source', 'SCAN')
            breakout_score = w.get('breakout_score', 0)
            
            # Format source display with score if from breakouts
            if source == 'BREAKOUT' and breakout_score:
                source_display = f"🎯 B:{breakout_score}"
            elif source == 'BREAKOUT':
                source_display = "🎯 BREAKOUT"
            elif source == 'MANUAL':
                source_display = "✍️ MANUAL"
            else:
                source_display = "🔍 SCAN"
            
            # Determine if our call was accurate
            accuracy = ""
            if days >= 1:  # Only judge after at least 1 day
                total_calls += 1
                is_buy_call = any(x in verdict for x in ['BUY', '🚀', '📈'])
                is_sell_call = any(x in verdict for x in ['AVOID', 'CAUTION', '🛑', '⚠️'])
                
                if is_buy_call and pct > 2:  # Buy call and up >2%
                    accuracy = "✅ CORRECT"
                    correct_calls += 1
                elif is_sell_call and pct < -2:  # Avoid call and down >2%
                    accuracy = "✅ CORRECT"
                    correct_calls += 1
                elif is_buy_call and pct < -5:  # Buy call but down >5%
                    accuracy = "❌ WRONG"
                elif is_sell_call and pct > 5:  # Avoid call but up >5%
                    accuracy = "❌ WRONG"
                else:
                    accuracy = "⏳ PENDING"
                    total_calls -= 1  # Don't count pending
            
            # Determine color tag based on gain/loss
            if pct > 0.5:
                tag = 'positive'
            elif pct < -0.5:
                tag = 'negative'
            else:
                tag = 'neutral'
            
            self.watch_tree.insert('', tk.END, values=(
                w['ticker'],
                source_display,
                verdict[:12],  # Truncate verdict
                f"${added:.2f}",
                f"${current:.2f}",
                f"${change:+.2f}",
                f"{pct:+.1f}%",
                f"{days}d",
                accuracy
            ), tags=(tag,))
        
        # Update accuracy summary
        if total_calls > 0:
            acc_pct = (correct_calls / total_calls) * 100
            self.accuracy_label.config(
                text=f"📊 PREDICTION ACCURACY: {correct_calls}/{total_calls} ({acc_pct:.0f}%) correct calls",
                fg='#00ff88' if acc_pct >= 60 else '#ff6666'
            )
        else:
            self.accuracy_label.config(text="📊 Add stocks and update prices to track accuracy")
    
    def show_timeline(self, event):
        """Show price timeline for selected watchlist stock"""
        sel = self.watch_tree.selection()
        if not sel:
            return
        
        item = self.watch_tree.item(sel[0])
        ticker = item['values'][0]
        
        # Find the watchlist entry
        entry = next((w for w in self.watchlist if w['ticker'] == ticker), None)
        if not entry:
            return
        
        self.timeline_text.delete('1.0', tk.END)
        
        history = entry.get('price_history', [])
        added_price = entry['added_price']
        verdict = entry.get('verdict', 'N/A')
        
        text = f"═══ {ticker} PRICE TIMELINE ═══\n"
        text += f"Original Call: {verdict}\n"
        text += f"Starting Price: ${added_price:.2f}\n\n"
        
        if history:
            text += "DATE                    PRICE      CHANGE\n"
            text += "─" * 45 + "\n"
            
            for h in history[-20:]:  # Show last 20 entries
                try:
                    dt = datetime.fromisoformat(h['date'])
                    date_str = dt.strftime("%Y-%m-%d %H:%M")
                except:
                    date_str = h['date'][:16]
                
                price = h['price']
                change = ((price - added_price) / added_price) * 100
                
                if change > 0:
                    arrow = "📈"
                elif change < 0:
                    arrow = "📉"
                else:
                    arrow = "➡️"
                
                text += f"{date_str}   ${price:>8.2f}   {arrow} {change:+.1f}%\n"
            
            # Summary
            if len(history) >= 2:
                first_price = history[0]['price']
                last_price = history[-1]['price']
                total_change = ((last_price - first_price) / first_price) * 100
                
                text += "\n─" * 45 + "\n"
                text += f"TOTAL CHANGE: {total_change:+.1f}%  "
                
                # Use thresholds: WIN > +3%, LOSS < -3%, EVEN = between
                if 'BUY' in verdict or '🚀' in verdict:
                    if total_change > 3.0:
                        text += "✅ Our BUY call is WINNING!"
                    elif total_change < -3.0:
                        text += "❌ Our BUY call is LOSING"
                    else:
                        text += "➖ EVEN (within ±3%)"
                elif 'AVOID' in verdict or '🛑' in verdict:
                    if total_change < -3.0:
                        text += "✅ Smart to AVOID - it dropped!"
                    elif total_change > 3.0:
                        text += "❌ Missed opportunity"
                    else:
                        text += "➖ EVEN (within ±3%)"
        else:
            text += "No price history yet.\nClick 'Update Prices' to start tracking!"
        
        self.timeline_text.insert('1.0', text)
    
    def edit_watchlist_notes(self):
        """Edit notes for selected watchlist stock"""
        sel = self.watch_tree.selection()
        if not sel:
            messagebox.showinfo("Select Stock", "Select a stock from the watchlist first!")
            return
        
        ticker = self.watch_tree.item(sel[0])['values'][0]
        
        # Find the watchlist item
        item = next((w for w in self.watchlist if w['ticker'] == ticker), None)
        if not item:
            return
        
        current_notes = item.get('notes', '')
        
        # Create dialog
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Notes for {ticker}")
        dialog.geometry("400x250")
        dialog.configure(bg='#1a1a2e')
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text=f"📝 Notes for {ticker}",
                font=('Arial', 14, 'bold'), bg='#1a1a2e', fg='#00d4ff').pack(pady=(15, 10))
        
        tk.Label(dialog, text="Add your thoughts, strategy, or reminders:",
                font=('Arial', 10), bg='#1a1a2e', fg='#888').pack()
        
        text_frame = tk.Frame(dialog, bg='#1a1a2e')
        text_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        notes_text = tk.Text(text_frame, font=('Arial', 11), bg='#2d2d4a', fg='white',
                            insertbackground='white', height=6, wrap=tk.WORD)
        notes_text.pack(fill=tk.BOTH, expand=True)
        notes_text.insert('1.0', current_notes)
        notes_text.focus()
        
        btn_frame = tk.Frame(dialog, bg='#1a1a2e')
        btn_frame.pack(pady=10)
        
        def on_save():
            new_notes = notes_text.get('1.0', tk.END).strip()
            item['notes'] = new_notes
            self.save_json("watchlist.json", self.watchlist)
            dialog.destroy()
            self.status.config(text=f"💾 Notes saved for {ticker}")
        
        def on_cancel():
            dialog.destroy()
        
        tk.Button(btn_frame, text="💾 Save", command=on_save,
                 bg='#00ff88', fg='black', font=('Arial', 10, 'bold'),
                 width=10).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="Cancel", command=on_cancel,
                 bg='#555', fg='white', font=('Arial', 10),
                 width=10).pack(side=tk.LEFT, padx=10)
    
    def build_portfolio_tab(self):
        """Portfolio tab for tracking actual positions"""
        # Load portfolio
        self.portfolio = self.load_json("portfolio.json", [])
        
        # Top controls
        top = tk.Frame(self.portfolio_tab, bg='#2d2d2d')
        top.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(top, text="💰 MY PORTFOLIO", font=('Arial', 14, 'bold'),
                bg='#2d2d2d', fg='white').pack(side=tk.LEFT)
        
        tk.Button(top, text="🔄 Update Prices", command=self.update_portfolio_prices,
                 bg='#00d4ff', fg='black').pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="➕ Add Position", command=self.add_portfolio_position,
                 bg='#00ff88', fg='black').pack(side=tk.RIGHT, padx=5)
        
        # Portfolio table
        columns = ('ticker', 'shares', 'buy_price', 'current', 'value', 'gain_loss', 'pct', 'notes')
        self.portfolio_tree = ttk.Treeview(self.portfolio_tab, columns=columns, show='headings', height=10)
        
        self.portfolio_tree.heading('ticker', text='Ticker')
        self.portfolio_tree.heading('shares', text='Shares')
        self.portfolio_tree.heading('buy_price', text='Avg Cost')
        self.portfolio_tree.heading('current', text='Current')
        self.portfolio_tree.heading('value', text='Value')
        self.portfolio_tree.heading('gain_loss', text='Gain/Loss')
        self.portfolio_tree.heading('pct', text='%')
        self.portfolio_tree.heading('notes', text='Notes')
        
        self.portfolio_tree.column('ticker', width=70)
        self.portfolio_tree.column('shares', width=60)
        self.portfolio_tree.column('buy_price', width=80)
        self.portfolio_tree.column('current', width=80)
        self.portfolio_tree.column('value', width=90)
        self.portfolio_tree.column('gain_loss', width=90)
        self.portfolio_tree.column('pct', width=60)
        self.portfolio_tree.column('notes', width=150)
        
        self.portfolio_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Color tags
        self.portfolio_tree.tag_configure('positive', background='#1a3d1a', foreground='#00ff88')
        self.portfolio_tree.tag_configure('negative', background='#3d1a1a', foreground='#ff6b6b')
        self.portfolio_tree.tag_configure('neutral', background='#2d2d2d', foreground='#ffffff')
        
        # Right-click to edit/delete
        self.portfolio_tree.bind('<Button-3>', self.portfolio_context_menu)
        self.portfolio_tree.bind('<Double-1>', self.edit_portfolio_position)
        
        # Summary section
        summary_frame = tk.Frame(self.portfolio_tab, bg='#3d3d3d')
        summary_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.portfolio_total_label = tk.Label(summary_frame, text="Total Value: $0.00",
                                              font=('Arial', 12, 'bold'), bg='#3d3d3d', fg='#00d4ff')
        self.portfolio_total_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        self.portfolio_gain_label = tk.Label(summary_frame, text="Total Gain/Loss: $0.00 (0.0%)",
                                             font=('Arial', 12, 'bold'), bg='#3d3d3d', fg='#00ff88')
        self.portfolio_gain_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        # Refresh display
        self.refresh_portfolio()
    
    def add_portfolio_position(self):
        """Add a new position to portfolio"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Position")
        dialog.geometry("350x300")
        dialog.configure(bg='#1a1a2e')
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="➕ ADD POSITION",
                font=('Arial', 14, 'bold'), bg='#1a1a2e', fg='#00d4ff').pack(pady=(15, 10))
        
        form = tk.Frame(dialog, bg='#1a1a2e')
        form.pack(fill=tk.X, padx=30, pady=10)
        
        # Ticker
        tk.Label(form, text="Ticker:", bg='#1a1a2e', fg='white').grid(row=0, column=0, sticky='e', pady=5)
        ticker_entry = tk.Entry(form, font=('Arial', 11), bg='#2d2d4a', fg='white', width=15)
        ticker_entry.grid(row=0, column=1, padx=10, pady=5)
        ticker_entry.focus()
        
        # Shares
        tk.Label(form, text="Shares:", bg='#1a1a2e', fg='white').grid(row=1, column=0, sticky='e', pady=5)
        shares_entry = tk.Entry(form, font=('Arial', 11), bg='#2d2d4a', fg='white', width=15)
        shares_entry.grid(row=1, column=1, padx=10, pady=5)
        
        # Buy Price
        tk.Label(form, text="Avg Cost:", bg='#1a1a2e', fg='white').grid(row=2, column=0, sticky='e', pady=5)
        price_entry = tk.Entry(form, font=('Arial', 11), bg='#2d2d4a', fg='white', width=15)
        price_entry.grid(row=2, column=1, padx=10, pady=5)
        
        # Notes
        tk.Label(form, text="Notes:", bg='#1a1a2e', fg='white').grid(row=3, column=0, sticky='e', pady=5)
        notes_entry = tk.Entry(form, font=('Arial', 11), bg='#2d2d4a', fg='white', width=15)
        notes_entry.grid(row=3, column=1, padx=10, pady=5)
        
        btn_frame = tk.Frame(dialog, bg='#1a1a2e')
        btn_frame.pack(pady=20)
        
        def on_add():
            ticker = ticker_entry.get().upper().strip()
            try:
                shares = float(shares_entry.get())
                buy_price = float(price_entry.get())
            except ValueError:
                messagebox.showerror("Error", "Shares and Price must be numbers")
                return
            
            if not ticker:
                messagebox.showerror("Error", "Enter a ticker")
                return
            
            self.portfolio.append({
                'ticker': ticker,
                'shares': shares,
                'buy_price': buy_price,
                'current_price': buy_price,
                'notes': notes_entry.get().strip(),
                'added_date': datetime.now().isoformat()
            })
            
            self.save_json("portfolio.json", self.portfolio)
            dialog.destroy()
            self.refresh_portfolio()
            self.status.config(text=f"💰 Added {shares} shares of {ticker} @ ${buy_price:.2f}")
        
        tk.Button(btn_frame, text="➕ Add", command=on_add,
                 bg='#00ff88', fg='black', font=('Arial', 10, 'bold'),
                 width=10).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="Cancel", command=dialog.destroy,
                 bg='#555', fg='white', font=('Arial', 10),
                 width=10).pack(side=tk.LEFT, padx=10)
    
    def edit_portfolio_position(self, event=None):
        """Edit a portfolio position (double-click)"""
        sel = self.portfolio_tree.selection()
        if not sel:
            return
        
        ticker = self.portfolio_tree.item(sel[0])['values'][0]
        item = next((p for p in self.portfolio if p['ticker'] == ticker), None)
        if not item:
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Edit {ticker}")
        dialog.geometry("350x300")
        dialog.configure(bg='#1a1a2e')
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text=f"✏️ EDIT {ticker}",
                font=('Arial', 14, 'bold'), bg='#1a1a2e', fg='#00d4ff').pack(pady=(15, 10))
        
        form = tk.Frame(dialog, bg='#1a1a2e')
        form.pack(fill=tk.X, padx=30, pady=10)
        
        # Shares
        tk.Label(form, text="Shares:", bg='#1a1a2e', fg='white').grid(row=0, column=0, sticky='e', pady=5)
        shares_entry = tk.Entry(form, font=('Arial', 11), bg='#2d2d4a', fg='white', width=15)
        shares_entry.grid(row=0, column=1, padx=10, pady=5)
        shares_entry.insert(0, str(item['shares']))
        
        # Buy Price
        tk.Label(form, text="Avg Cost:", bg='#1a1a2e', fg='white').grid(row=1, column=0, sticky='e', pady=5)
        price_entry = tk.Entry(form, font=('Arial', 11), bg='#2d2d4a', fg='white', width=15)
        price_entry.grid(row=1, column=1, padx=10, pady=5)
        price_entry.insert(0, str(item['buy_price']))
        
        # Notes
        tk.Label(form, text="Notes:", bg='#1a1a2e', fg='white').grid(row=2, column=0, sticky='e', pady=5)
        notes_entry = tk.Entry(form, font=('Arial', 11), bg='#2d2d4a', fg='white', width=15)
        notes_entry.grid(row=2, column=1, padx=10, pady=5)
        notes_entry.insert(0, item.get('notes', ''))
        
        btn_frame = tk.Frame(dialog, bg='#1a1a2e')
        btn_frame.pack(pady=20)
        
        def on_save():
            try:
                item['shares'] = float(shares_entry.get())
                item['buy_price'] = float(price_entry.get())
                item['notes'] = notes_entry.get().strip()
            except ValueError:
                messagebox.showerror("Error", "Shares and Price must be numbers")
                return
            
            self.save_json("portfolio.json", self.portfolio)
            dialog.destroy()
            self.refresh_portfolio()
        
        def on_delete():
            if messagebox.askyesno("Confirm", f"Delete {ticker} from portfolio?"):
                self.portfolio = [p for p in self.portfolio if p['ticker'] != ticker]
                self.save_json("portfolio.json", self.portfolio)
                dialog.destroy()
                self.refresh_portfolio()
        
        tk.Button(btn_frame, text="💾 Save", command=on_save,
                 bg='#00ff88', fg='black', font=('Arial', 10, 'bold'),
                 width=8).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="🗑️ Delete", command=on_delete,
                 bg='#ff6b6b', fg='white', font=('Arial', 10, 'bold'),
                 width=8).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="Cancel", command=dialog.destroy,
                 bg='#555', fg='white', font=('Arial', 10),
                 width=8).pack(side=tk.LEFT, padx=5)
    
    def portfolio_context_menu(self, event):
        """Right-click menu for portfolio"""
        sel = self.portfolio_tree.selection()
        if sel:
            self.edit_portfolio_position()
    
    def update_portfolio_prices(self):
        """Update current prices for all portfolio positions"""
        if not self.portfolio:
            messagebox.showinfo("Empty", "No positions in portfolio")
            return
        
        self.status.config(text="💰 Updating portfolio prices...")
        
        def update():
            for item in self.portfolio:
                try:
                    stock = yf_limiter.get_ticker(item['ticker'])
                    info = stock.info
                    price = info.get('currentPrice') or info.get('regularMarketPrice', 0)
                    if price:
                        item['current_price'] = price
                except Exception as e:
                    print(f"Error updating {item['ticker']}: {e}")
            
            self.save_json("portfolio.json", self.portfolio)
            self.root.after(0, self.refresh_portfolio)
            self.root.after(0, lambda: self.status.config(text="💰 Portfolio prices updated!"))
        
        threading.Thread(target=update, daemon=True).start()
    
    def refresh_portfolio(self):
        """Refresh portfolio display"""
        self.portfolio_tree.delete(*self.portfolio_tree.get_children())
        
        total_value = 0
        total_cost = 0
        
        for p in self.portfolio:
            shares = p['shares']
            buy_price = p['buy_price']
            current = p.get('current_price', buy_price)
            value = shares * current
            cost = shares * buy_price
            gain_loss = value - cost
            pct = ((current - buy_price) / buy_price * 100) if buy_price > 0 else 0
            
            total_value += value
            total_cost += cost
            
            # Determine color
            if pct > 0.5:
                tag = 'positive'
            elif pct < -0.5:
                tag = 'negative'
            else:
                tag = 'neutral'
            
            notes = (p.get('notes', '') or '')[:20]
            
            self.portfolio_tree.insert('', tk.END, values=(
                p['ticker'],
                f"{shares:.0f}" if shares == int(shares) else f"{shares:.2f}",
                f"${buy_price:.2f}",
                f"${current:.2f}",
                f"${value:,.2f}",
                f"${gain_loss:+,.2f}",
                f"{pct:+.1f}%",
                notes
            ), tags=(tag,))
        
        # Update summary
        total_gain = total_value - total_cost
        total_pct = ((total_value - total_cost) / total_cost * 100) if total_cost > 0 else 0
        
        self.portfolio_total_label.config(text=f"Total Value: ${total_value:,.2f}")
        
        if total_gain >= 0:
            self.portfolio_gain_label.config(
                text=f"Total Gain: ${total_gain:+,.2f} ({total_pct:+.1f}%)",
                fg='#00ff88'
            )
        else:
            self.portfolio_gain_label.config(
                text=f"Total Loss: ${total_gain:+,.2f} ({total_pct:+.1f}%)",
                fg='#ff6b6b'
            )
    
    def _update_macro_indicator(self):
        """Update the macro environment indicator in the header"""
        try:
            if self.ml_scorer.news_scorer:
                env = self.ml_scorer.news_scorer.get_current_environment()
                if env:
                    sentiment = env.get('sentiment', 'NEUTRAL')
                    if sentiment == 'BULLISH':
                        macro_text = "📰 Macro: 🟢 BULLISH"
                        macro_color = '#00d4aa'
                    elif sentiment == 'BEARISH':
                        macro_text = "📰 Macro: 🔴 BEARISH"
                        macro_color = '#ef4444'
                    else:
                        macro_text = "📰 Macro: ⚪ NEUTRAL"
                        macro_color = '#64748b'
                    
                    self.macro_label.config(text=macro_text, fg=macro_color)
                else:
                    self.macro_label.config(text="📰 Macro: ⚪ NEUTRAL", fg='#64748b')
            else:
                self.macro_label.config(text="📰 Macro: N/A", fg='#64748b')
        except Exception as e:
            self.macro_label.config(text="📰 Macro: Error", fg='#ef4444')
    
    def take_screenshot(self):
        """Take a screenshot of the app window and save/copy to clipboard"""
        from datetime import datetime
        from pathlib import Path
        
        try:
            # Try to use PIL for screenshot
            from PIL import ImageGrab
            import subprocess
            
            # Get window position and size
            self.root.update()
            x = self.root.winfo_rootx()
            y = self.root.winfo_rooty()
            width = self.root.winfo_width()
            height = self.root.winfo_height()
            
            # Capture the window area
            screenshot = ImageGrab.grab(bbox=(x, y, x + width, y + height))
            
            # Create screenshots folder
            screenshots_dir = Path(__file__).parent / "screenshots"
            screenshots_dir.mkdir(exist_ok=True)
            
            # Save with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath = screenshots_dir / f"screenshot_{timestamp}.png"
            screenshot.save(filepath)
            
            # Also copy to clipboard
            import io
            output = io.BytesIO()
            screenshot.convert('RGB').save(output, 'BMP')
            data = output.getvalue()[14:]  # Remove BMP header
            output.close()
            
            import ctypes
            from ctypes import wintypes
            
            CF_DIB = 8
            GHND = 0x0042
            
            kernel32 = ctypes.windll.kernel32
            user32 = ctypes.windll.user32
            
            user32.OpenClipboard(0)
            user32.EmptyClipboard()
            
            hMem = kernel32.GlobalAlloc(GHND, len(data))
            pMem = kernel32.GlobalLock(hMem)
            ctypes.memmove(pMem, data, len(data))
            kernel32.GlobalUnlock(hMem)
            user32.SetClipboardData(CF_DIB, hMem)
            user32.CloseClipboard()
            
            self.status.config(text=f"📷 Screenshot saved & copied! ({filepath.name})")
            
        except ImportError:
            # PIL not installed - try alternative
            self.status.config(text="📷 Install Pillow: pip install Pillow")
        except Exception as e:
            self.status.config(text=f"📷 Screenshot error: {str(e)[:40]}")
    
    def backup_data(self):
        """One-click backup of all user data"""
        from pathlib import Path
        import shutil
        
        backup_dir = Path(__file__).parent / "backups"
        backup_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_folder = backup_dir / f"backup_{timestamp}"
        backup_folder.mkdir(exist_ok=True)
        
        files_to_backup = [
            "predictions.db",
            "watchlist.json",
            "portfolio.json"
        ]
        
        backed_up = []
        for filename in files_to_backup:
            src = Path(__file__).parent / filename
            if src.exists():
                shutil.copy2(src, backup_folder / filename)
                backed_up.append(filename)
        
        if backed_up:
            messagebox.showinfo("Backup Complete", 
                f"✅ Backed up {len(backed_up)} files to:\n\n{backup_folder}\n\n"
                f"Files: {', '.join(backed_up)}")
            self.status.config(text=f"💾 Backup saved to backups/{backup_folder.name}")
        else:
            messagebox.showwarning("Nothing to Backup", "No data files found to backup.")
    
    # ===== HELPERS =====
    
    def load_json(self, filename, default):
        path = Path(filename)
        if path.exists():
            try:
                with open(path) as f:
                    return json.load(f)
            except:
                pass
        return default
    
    def save_json(self, filename, data):
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
    
    def save_scan_for_ml(self, results, scan_type="breakout"):
        """
        Save scan results to batch_results folder for ML learning.
        This ensures recent scans are available for ML analysis.
        """
        if not results:
            return
        
        # Create batch_results directory if needed
        batch_dir = Path(__file__).parent.parent / "batch_results"
        batch_dir.mkdir(exist_ok=True)
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = batch_dir / f"scan_{scan_type}_{timestamp}.json"
        
        # Get macro snapshot for all predictions
        macro_snapshot = None
        if self.ml_scorer and self.ml_scorer.news_scorer:
            try:
                macro_snapshot = self.ml_scorer.news_scorer.get_macro_snapshot()
            except:
                pass
        
        # Format data for ML import
        stocks = []
        for r in results:
            stock_data = {
                'ticker': r.get('ticker'),
                'name': r.get('name', r.get('ticker')),
                'passed_filter': True,
                'current_price': r.get('price'),
                'market_cap': r.get('market_cap_value'),
                'sector': r.get('sector', 'Unknown'),
                'industry': r.get('industry'),
                'total_score': r.get('breakout_score', r.get('setup_score', 0)),
                'fundamental_score': r.get('fundamental_score'),
                'technical_score': r.get('technical_score'),
                'momentum_score': r.get('momentum_score'),
                'volume_score': r.get('volume_score'),
                'rating': r.get('verdict', 'N/A'),
                'potential_return': r.get('potential_return'),
                'confidence': r.get('ml_confidence'),
                'reasons': r.get('signals', []),
                'warnings': r.get('risks', []),
                'criteria_met': r.get('criteria_met', []),  # Explicit criteria tracking for ML
                'signals': [
                    {'type': 'bullish', 'name': s} for s in r.get('signals', []) if isinstance(s, str)
                ],
                # Technical data for ML
                'technical_analysis': {
                    'volatility': r.get('volatility'),
                    'rsi': r.get('rsi'),
                    'volume_ratio': r.get('rel_volume'),
                },
                'key_metrics': {
                    'PE_Ratio': r.get('pe_ratio'),
                    'RSI': r.get('rsi'),
                    'Volume_Ratio': r.get('rel_volume'),
                },
                # Macro snapshot for news learning
                'macro_snapshot': macro_snapshot
            }
            stocks.append(stock_data)
        
        # Save
        data = {
            'batch_name': scan_type,
            'timestamp': timestamp,
            'stats': {
                'total_scanned': len(results),
                'passed_filters': len(results),
                'scan_time': datetime.now().isoformat()
            },
            'macro_snapshot': macro_snapshot,  # Also save at batch level
            'stocks': stocks
        }
        
        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            print(f"📊 Saved {len(results)} results to {filename.name} for ML learning")
        except Exception as e:
            print(f"❌ Failed to save ML data: {e}")


def main():
    root = ttkb.Window(themename="superhero")  # Comic book hero style
    app = StockScout(root)
    root.mainloop()


if __name__ == "__main__":
    main()
