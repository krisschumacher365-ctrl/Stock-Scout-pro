"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                         HEADLESS SCANNER                                       ║
║                    Run scans without GUI for automation                        ║
║                    Auto-logs results to Tracker + captures macro               ║
╚═══════════════════════════════════════════════════════════════════════════════╝

Usage:
    python headless_scanner.py --scan prebreakout
    python headless_scanner.py --scan breakout
    python headless_scanner.py --scan both
"""

import argparse
import json
import random
import sys
import sqlite3
from datetime import datetime
from pathlib import Path
import time

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Import required modules
try:
    import yfinance as yf
    import requests
    from bs4 import BeautifulSoup
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Run: pip install yfinance requests beautifulsoup4")
    sys.exit(1)

# Import macro snapshot and ML scorer
try:
    from scout_simple import MacroSnapshot, MLScorer
    MACRO_AVAILABLE = True
    ML_AVAILABLE = True
except Exception as e:
    MACRO_AVAILABLE = False
    ML_AVAILABLE = False
    print(f"Note: Could not load ML/Macro: {e}")

# Import data services + analysis functions (same as GUI uses)
try:
    from scout_simple import InsiderTrading, ShortInterest, FinvizData, NewsSentiment, yf_limiter
    DATA_SERVICES_AVAILABLE = True
except Exception as e:
    DATA_SERVICES_AVAILABLE = False
    print(f"Note: Could not load data services: {e}")

# Import the actual analysis functions from the GUI app class
FULL_ANALYSIS_AVAILABLE = False
try:
    from scout_simple import StockScout
    FULL_ANALYSIS_AVAILABLE = True
except Exception as e:
    print(f"Note: Could not import StockScout class: {e}")

# Import news scorer for stock-specific news capture
try:
    from news_scorer import MacroNewsScorer
    NEWS_AVAILABLE = True
except Exception as e:
    NEWS_AVAILABLE = False
    print(f"Note: Could not load News Scorer: {e}")


class HeadlessScanner:
    """Run stock scans without GUI."""
    
    def __init__(self):
        self.results_dir = Path(__file__).parent / 'batch_results'
        self.results_dir.mkdir(exist_ok=True)
        self.cache_dir = Path(__file__).parent.parent / 'cache'
        if not self.cache_dir.exists():
            self.cache_dir = Path(__file__).parent / 'cache'
        
        # Database for tracker
        self.db_path = Path(__file__).parent / "predictions.db"
        
        # Rate limiting
        self.request_count = 0
        self.last_request_time = 0
        
        # For headless compatibility with GUI analysis methods
        self._dead_tickers = set()
        self.status = None  # No GUI status bar
        
        # ML Scorer
        self.ml_scorer = None
        if ML_AVAILABLE:
            try:
                self.ml_scorer = MLScorer()
                if self.ml_scorer.has_data():
                    self.log("ML Scorer loaded with learned patterns")
                else:
                    self.ml_scorer = None
            except:
                pass
        
        # Data services (same as GUI uses for deep analysis)
        self.insider = None
        self.short = None
        self.finviz = None
        self.news_sentiment = None
        if DATA_SERVICES_AVAILABLE:
            try:
                self.insider = InsiderTrading()
                self.short = ShortInterest()
                self.finviz = FinvizData()
                self.news_sentiment = NewsSentiment()
                self.log("Data services loaded (Insider, Short, Finviz, News)")
            except Exception as e:
                self.log(f"Data service init error: {e}")
        
        # News Scorer
        self.news_scorer = None
        if NEWS_AVAILABLE:
            try:
                self.news_scorer = MacroNewsScorer()
            except:
                pass
        
        # Macro snapshot
        self.macro_snapshot = None
        
    def log(self, msg):
        """Print with timestamp. Handles encoding for subprocess compatibility."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        # Replace emojis with ASCII for subprocess compatibility
        msg = str(msg).replace('✅', '[OK]').replace('❌', '[ERR]').replace('📊', '[*]').replace('🎯', '[*]')
        try:
            print(f"[{timestamp}] {msg}")
        except UnicodeEncodeError:
            # Fallback for Windows encoding issues
            print(f"[{timestamp}] {msg.encode('ascii', 'replace').decode()}")
    
    def capture_macro(self):
        """Capture macro snapshot at scan start."""
        if MACRO_AVAILABLE:
            try:
                self.macro_snapshot = MacroSnapshot.capture_snapshot()
                sentiment = self.macro_snapshot.get('macro_sentiment', 'N/A')
                self.log(f"Macro snapshot captured: {sentiment} sentiment")
                return self.macro_snapshot
            except Exception as e:
                self.log(f"Macro capture failed: {e}")
        return None
    
    def rate_limit(self):
        """Simple rate limiting to avoid API blocks."""
        self.request_count += 1
        if self.request_count % 10 == 0:
            time.sleep(0.3)  # Brief pause every 10 requests
    
    # ============================================================
    # FULL ANALYSIS - Uses exact same functions as the GUI
    # These call StockScout.analyze_prebreakout_stock / analyze_stock
    # with this headless scanner as 'self', since we have all the
    # same attributes (insider, finviz, short, news_sentiment, ml_scorer)
    # ============================================================
    
    def analyze_prebreakout_full(self, ticker):
        """Run the EXACT same pre-breakout analysis as the GUI.
        Returns dict with 22+ fields or None."""
        if not FULL_ANALYSIS_AVAILABLE:
            return None
        try:
            return StockScout.analyze_prebreakout_stock(self, ticker)
        except Exception as e:
            return None
    
    def analyze_breakout_full(self, ticker):
        """Run the EXACT same breakout analysis as the GUI.
        Returns dict with 37+ fields or None."""
        if not FULL_ANALYSIS_AVAILABLE:
            return None
        try:
            return StockScout.analyze_stock(self, ticker)
        except Exception as e:
            return None
    
    def analyze_full_unified(self, ticker):
        """Run BOTH pre-breakout and breakout analysis using the GUI's exact functions.
        Returns (prebreakout_result, breakout_result) tuple."""
        pb_result = None
        bo_result = None
        
        try:
            # Pre-breakout analysis (uses Finviz, Insider, Short, ML)
            raw_pb = self.analyze_prebreakout_full(ticker)
            if raw_pb and raw_pb.get('setup_score', 0) >= 15:
                raw_pb['scan_type'] = 'prebreakout'
                raw_pb['timestamp'] = datetime.now().isoformat()
                # Ensure required fields exist
                if 'risks' not in raw_pb:
                    raw_pb['risks'] = []
                if 'risk_level' not in raw_pb:
                    raw_pb['risk_level'] = 'LOW'
                if 'name' not in raw_pb:
                    raw_pb['name'] = raw_pb.get('ticker', ticker)
                pb_result = raw_pb
        except Exception as e:
            pass
        
        try:
            # Breakout analysis (uses Finviz, Insider, Short, News, StockTwits, Reddit, ML)
            raw_bo = self.analyze_breakout_full(ticker)
            if raw_bo and raw_bo.get('breakout_score', 0) >= 20:
                raw_bo['scan_type'] = 'breakout'
                raw_bo['timestamp'] = datetime.now().isoformat()
                raw_bo['net_score'] = raw_bo.get('breakout_score', 0) - raw_bo.get('risk_score', 0)
                # Ensure required fields exist
                if 'risks' not in raw_bo:
                    raw_bo['risks'] = []
                if 'risk_level' not in raw_bo:
                    raw_bo['risk_level'] = 'LOW'
                if 'name' not in raw_bo:
                    raw_bo['name'] = raw_bo.get('ticker', ticker)
                if 'news' not in raw_bo:
                    raw_bo['news'] = []
                if 'news_score' not in raw_bo:
                    raw_bo['news_score'] = None
                if 'verdict' not in raw_bo:
                    net = raw_bo['net_score']
                    if net >= 35:
                        raw_bo['verdict'] = 'BUY'
                    elif net >= 15:
                        raw_bo['verdict'] = 'WATCH'
                    elif net >= 0:
                        raw_bo['verdict'] = 'CAUTION'
                    else:
                        raw_bo['verdict'] = 'AVOID'
                bo_result = raw_bo
        except Exception as e:
            pass
        
        return pb_result, bo_result
    
    def analyze_from_cache(self, ticker):
        """
        TURBO MODE: Analyze stock using cached data instead of API calls.
        Returns (prebreakout_result, breakout_result) tuple.
        """
        import pandas as pd
        
        cache_file = self.cache_dir / f"{ticker}.json"
        if not cache_file.exists():
            return None, None
        
        try:
            with open(cache_file, 'r') as f:
                cache_data = json.load(f)
            
            hist_data = cache_data.get('history', {})
            if not hist_data or len(hist_data) < 30:
                return None, None
            
            # Convert to DataFrame
            hist = pd.DataFrame.from_dict(hist_data, orient='index')
            hist.index = pd.to_datetime(hist.index)
            hist = hist.sort_index()
            
            if len(hist) < 30:
                return None, None
            
            price = hist['Close'].iloc[-1]
            sector = cache_data.get('sector', 'Unknown')
            industry = cache_data.get('industry', 'Unknown')
            
            # Calculate metrics
            recent = hist.tail(10)
            range_pct = (recent['High'].max() - recent['Low'].min()) / recent['Low'].min() * 100 if recent['Low'].min() > 0 else 100
            
            avg_vol_20 = hist['Volume'].tail(20).mean()
            recent_vol = hist['Volume'].tail(5).mean()
            today_vol = hist['Volume'].iloc[-1]
            
            high_20d = hist['High'].tail(20).max()
            
            # Use actual 52-week high from cache if available, otherwise estimate from history
            high_52w = cache_data.get('fifty_two_week_high', 0)
            if not high_52w or high_52w <= 0:
                high_52w = hist['High'].max()  # Fallback to history max
            
            ma20 = hist['Close'].tail(20).mean()
            ma50 = hist['Close'].tail(50).mean() if len(hist) >= 50 else ma20
            
            # RSI
            delta = hist['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 0.001)
            rsi = 100 - (100 / (1 + rs.iloc[-1]))
            
            # Gap and momentum
            prev_close = hist['Close'].iloc[-2] if len(hist) >= 2 else price
            open_today = hist['Open'].iloc[-1]
            change_5d = (price - hist['Close'].iloc[-6]) / hist['Close'].iloc[-6] * 100 if len(hist) >= 6 else 0
            change_2w = (price - hist['Close'].iloc[-10]) / hist['Close'].iloc[-10] * 100 if len(hist) >= 10 else 0
            
            # Additional metrics for advanced signals
            range_10d = (hist['High'].iloc[-10:].max() - hist['Low'].iloc[-10:].min()) / price * 100 if len(hist) >= 10 else 100
            range_20d = (hist['High'].iloc[-20:].max() - hist['Low'].iloc[-20:].min()) / price * 100 if len(hist) >= 20 else 100
            
            # Higher lows check
            higher_lows = False
            if len(hist) >= 20:
                low_10d = hist['Low'].iloc[-10:].min()
                low_20d = hist['Low'].iloc[:10].min() if len(hist) >= 20 else low_10d
                higher_lows = low_10d > low_20d * 1.02
            
            # Bollinger Band squeeze
            bb_squeeze = False
            if len(hist) >= 20:
                std20 = hist['Close'].rolling(20).std().iloc[-1]
                bandwidth = (std20 / ma20) * 100 if ma20 > 0 else 100
                bb_squeeze = bandwidth < 3
            
            # ========= PRE-BREAKOUT (synced with scout_simple) =========
            pb_signals = []
            setup_score = 0
            
            # 1. TIGHT RANGE (< 8%)
            if range_10d < 8:
                pb_signals.append(f"📊 Tight range ({range_10d:.1f}%)")
                setup_score += 15
            
            # 2. RANGE CONTRACTING
            if range_10d < range_20d * 0.7:
                pb_signals.append("🔧 Range contracting")
                setup_score += 10
            
            # 3. VOLUME DRYING UP (< 60%)
            vol_ratio = recent_vol / avg_vol_20 if avg_vol_20 > 0 else 1.0
            if avg_vol_20 > 0 and vol_ratio < 0.6:
                pb_signals.append(f"🤫 Quiet volume ({vol_ratio:.1f}x)")
                setup_score += 15
            elif avg_vol_20 > 0 and vol_ratio < 0.8:
                pb_signals.append(f"📉 Low volume ({vol_ratio:.1f}x)")
                setup_score += 8
            
            # 4. NEAR 52-WEEK HIGH (5-15% below)
            if high_52w > 0:
                pct_from_high = (high_52w - price) / high_52w * 100
                if 5 <= pct_from_high <= 15:
                    pb_signals.append(f"📈 {pct_from_high:.0f}% from 52w high")
                    setup_score += 15
            
            # 5. HIGHER LOWS PATTERN
            if higher_lows:
                pb_signals.append("📐 Higher lows forming")
                setup_score += 15
            
            # 6. MA ALIGNED BULLISH
            if price > ma20 > ma50:
                pb_signals.append("↗️ Bullish MA cross")
                setup_score += 15
            
            # 7. RSI NEUTRAL (40-60)
            if 40 <= rsi <= 60:
                pb_signals.append(f"⚖️ RSI neutral ({rsi:.0f})")
                setup_score += 10
            elif 35 <= rsi <= 65:
                pb_signals.append(f"📊 RSI balanced ({rsi:.0f})")
                setup_score += 5
            
            # 8. BOLLINGER BAND SQUEEZE
            if bb_squeeze:
                pb_signals.append("🎯 BB squeeze (low volatility)")
                setup_score += 15
            
            # ========= BREAKOUT (synced with scout_simple) =========
            bo_signals = []
            breakout_score = 0
            risk_score = 0
            
            # 20-day breakout
            if price >= high_20d:
                bo_signals.append("📊 20-day breakout")
                breakout_score += 25
            
            # Near 52w high (> 90%)
            if high_52w > 0 and price >= high_52w * 0.90:
                bo_signals.append("📈 Near 52w high")
                breakout_score += 20
            
            # Volume surge
            vol_surge_ratio = today_vol / avg_vol_20 if avg_vol_20 > 0 else 1.0
            if avg_vol_20 > 0 and vol_surge_ratio > 1.5:
                bo_signals.append(f"📊 Vol surge {vol_surge_ratio:.1f}x")
                breakout_score += 25
            
            # Gap up
            if prev_close > 0 and open_today > prev_close * 1.02:
                bo_signals.append("⬆️ Gap up")
                breakout_score += 15
            
            # 2-week momentum (> 10%)
            if change_2w > 10:
                bo_signals.append(f"🔥 +{change_2w:.0f}% in 2 weeks")
                breakout_score += 25
            elif change_5d > 5:
                bo_signals.append(f"↗️ +{change_5d:.1f}% in 5d")
                breakout_score += 10
            
            # Risk factors
            if change_5d > 30:
                bo_signals.append("⚠️ Extended (+30%)")
                risk_score += 20
            if rsi > 80:
                bo_signals.append(f"⚠️ RSI overbought ({rsi:.0f})")
                risk_score += 15
            
            net_score = breakout_score - risk_score
            
            # Build results
            prebreakout_result = None
            breakout_result = None
            
            if setup_score >= 15:
                pb_risk_level = 'LOW'
                if rsi and rsi > 65:
                    pb_risk_level = 'MEDIUM'
                
                prebreakout_result = {
                    'ticker': ticker,
                    'name': ticker,
                    'price': round(price, 2),
                    'setup_score': setup_score,
                    'signals': pb_signals,
                    'risks': [],
                    'risk_level': pb_risk_level,
                    'scan_type': 'prebreakout',
                    'sector': sector,
                    'industry': industry,
                    'rsi': round(rsi, 1) if rsi and rsi == rsi else None,
                    'volume_ratio': round(vol_ratio, 2) if avg_vol_20 > 0 else 1.0,
                    'high_52': high_52w,
                    'timestamp': datetime.now().isoformat()
                }
                if self.ml_scorer and self.ml_scorer.has_data():
                    try:
                        ml_result = self.ml_scorer.score_stock(
                            ticker=ticker, signals=pb_signals, sector=sector, industry=industry,
                            rsi=rsi if rsi and rsi == rsi else None,
                            volume_ratio=vol_ratio if avg_vol_20 > 0 else None,
                            market_cap=cache_data.get('market_cap')
                        )
                        if ml_result:
                            prebreakout_result['ml_score'] = ml_result.get('ml_score')
                            prebreakout_result['ml_reasons'] = ml_result.get('reasons', [])
                            prebreakout_result['ml_warnings'] = ml_result.get('warnings', [])
                            prebreakout_result['ml_confidence'] = ml_result.get('confidence', {}).get('level', 'LOW')
                    except:
                        pass
            
            if breakout_score >= 20:
                bo_risks = []
                if change_5d > 30:
                    bo_risks.append(f"Extended (+{change_5d:.0f}% in 5d)")
                if rsi > 80:
                    bo_risks.append(f"RSI overbought ({rsi:.0f})")
                
                if risk_score >= 60:
                    bo_risk_level = 'HIGH'
                elif risk_score >= 30:
                    bo_risk_level = 'MEDIUM'
                else:
                    bo_risk_level = 'LOW'
                
                if net_score >= 35:
                    bo_verdict = 'BUY'
                elif net_score >= 15:
                    bo_verdict = 'WATCH'
                elif net_score >= 0:
                    bo_verdict = '⚠️ CAUTION'
                else:
                    bo_verdict = '❌ AVOID'
                
                breakout_result = {
                    'ticker': ticker,
                    'name': ticker,
                    'price': round(price, 2),
                    'breakout_score': breakout_score,
                    'risk_score': risk_score,
                    'net_score': net_score,
                    'risk_level': bo_risk_level,
                    'verdict': bo_verdict,
                    'signals': bo_signals,
                    'risks': bo_risks,
                    'scan_type': 'breakout',
                    'sector': sector,
                    'industry': industry,
                    'rsi': round(rsi, 1) if rsi and rsi == rsi else None,
                    'volume_ratio': round(vol_ratio, 2) if avg_vol_20 > 0 else 1.0,
                    'news': [],
                    'news_score': None,
                    'timestamp': datetime.now().isoformat()
                }
                if self.ml_scorer and self.ml_scorer.has_data():
                    try:
                        ml_result = self.ml_scorer.score_stock(
                            ticker=ticker, signals=bo_signals, sector=sector, industry=industry,
                            rsi=rsi if rsi and rsi == rsi else None,
                            volume_ratio=vol_ratio if avg_vol_20 > 0 else None,
                            market_cap=cache_data.get('market_cap')
                        )
                        if ml_result:
                            breakout_result['ml_score'] = ml_result.get('ml_score')
                            breakout_result['ml_reasons'] = ml_result.get('reasons', [])
                            breakout_result['ml_warnings'] = ml_result.get('warnings', [])
                            breakout_result['ml_confidence'] = ml_result.get('confidence', {}).get('level', 'LOW')
                    except:
                        pass
            
            return prebreakout_result, breakout_result
            
        except Exception as e:
            return None, None
    
    def get_stock_universe(self):
        """Get list of stocks to scan, PRIORITIZED by quality.
        Order: mega_cap > large_cap > mid_cap > small_cap > biotech/tech/etc > cache
        Penny stocks and micro caps are excluded from deep scans (too noisy)."""
        priority_stocks = []  # Ordered list (not set) to preserve priority
        seen = set()
        
        # Load from StockUniverse with PRIORITY ordering
        try:
            from stock_universe import StockUniverse
            universe = StockUniverse()
            
            # Priority order: scan the most important stocks first
            priority_categories = [
                'mega_cap', 'large_cap', 'mid_cap', 'small_cap',
                'biotech', 'tech', 'energy', 'finance',
                'meme', 'consumer', 'healthcare', 'industrial'
            ]
            # Explicitly SKIP penny and micro_cap (too noisy, waste scan time)
            skip_categories = {'penny', 'micro_cap', 'recent_ipo', 'high_volume'}
            
            for category in priority_categories:
                cat_stocks = universe.categories.get(category, [])
                for t in cat_stocks:
                    if t not in seen:
                        seen.add(t)
                        priority_stocks.append(t)
            
            # Add remaining categories (except skipped)
            for category in universe.categories:
                if category not in skip_categories and category not in priority_categories:
                    for t in universe.categories[category]:
                        if t not in seen:
                            seen.add(t)
                            priority_stocks.append(t)
            
            skipped = sum(len(universe.categories.get(c, [])) for c in skip_categories)
            self.log(f"Loaded {len(priority_stocks)} stocks (skipped {skipped} penny/micro)")
        except Exception as e:
            self.log(f"Universe load failed: {e}")
        
        # Add from cache (these had data before, worth re-scanning)
        if self.cache_dir.exists():
            for f in self.cache_dir.glob('*.json'):
                ticker = f.stem
                if '.' not in ticker and len(ticker) <= 5 and ticker not in seen:
                    seen.add(ticker)
                    priority_stocks.append(ticker)
        
        # Fallback to basic list if empty
        if not priority_stocks:
            priority_stocks = [
                'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'AMD', 'TSLA',
                'NFLX', 'UBER', 'ABNB', 'COIN', 'SQ', 'PYPL', 'SHOP', 'SNOW',
                'JPM', 'BAC', 'GS', 'V', 'MA', 'JNJ', 'PFE', 'UNH', 'LLY',
                'XOM', 'CVX', 'COP', 'CAT', 'DE', 'UNP', 'BA', 'GE', 'HON',
            ]
        
        return priority_stocks
    
    def analyze_stock_unified(self, ticker):
        """
        OPTIMIZED: Analyze a stock for BOTH pre-breakout and breakout in one pass.
        Fetches data only once to minimize API calls.
        """
        try:
            self.rate_limit()
            stock = yf.Ticker(ticker)
            hist = stock.history(period="3mo")
            
            if hist.empty or len(hist) < 30:
                return None, None
            
            price = hist['Close'].iloc[-1]
            
            # Get actual 52-week high from stock info (not just 3-month max!)
            try:
                info = stock.info
                high_52w = info.get('fiftyTwoWeekHigh', 0)
                if not high_52w or high_52w <= 0:
                    high_52w = hist['High'].max()  # Fallback
            except:
                high_52w = hist['High'].max()  # Fallback
            
            # Calculate all metrics once
            recent = hist.tail(10)
            range_pct = (recent['High'].max() - recent['Low'].min()) / recent['Low'].min() * 100 if recent['Low'].min() > 0 else 100
            
            avg_vol_20 = hist['Volume'].tail(20).mean()
            recent_vol = hist['Volume'].tail(5).mean()
            today_vol = hist['Volume'].iloc[-1]
            
            high_20d = hist['High'].tail(20).max()
            
            ma20 = hist['Close'].tail(20).mean()
            ma50 = hist['Close'].tail(50).mean() if len(hist) >= 50 else ma20
            
            # RSI calculation
            delta = hist['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 0.001)
            rsi = 100 - (100 / (1 + rs.iloc[-1]))
            
            # Gap and momentum
            prev_close = hist['Close'].iloc[-2] if len(hist) >= 2 else price
            open_today = hist['Open'].iloc[-1]
            change_5d = (price - hist['Close'].iloc[-6]) / hist['Close'].iloc[-6] * 100 if len(hist) >= 6 else 0
            change_2w = (price - hist['Close'].iloc[-10]) / hist['Close'].iloc[-10] * 100 if len(hist) >= 10 else 0
            
            # Additional metrics for advanced signals
            range_10d = (hist['High'].iloc[-10:].max() - hist['Low'].iloc[-10:].min()) / price * 100 if len(hist) >= 10 else 100
            range_20d = (hist['High'].iloc[-20:].max() - hist['Low'].iloc[-20:].min()) / price * 100 if len(hist) >= 20 else 100
            
            # Higher lows check
            higher_lows = False
            if len(hist) >= 20:
                low_10d = hist['Low'].iloc[-10:].min()
                low_20d = hist['Low'].iloc[:10].min() if len(hist) >= 20 else low_10d
                higher_lows = low_10d > low_20d * 1.02
            
            # Bollinger Band squeeze
            bb_squeeze = False
            if len(hist) >= 20:
                std20 = hist['Close'].rolling(20).std().iloc[-1]
                bandwidth = (std20 / ma20) * 100 if ma20 > 0 else 100
                bb_squeeze = bandwidth < 3  # Less than 3% = tight squeeze
            
            # ============ PRE-BREAKOUT ANALYSIS (synced with scout_simple) ============
            pb_signals = []
            setup_score = 0
            
            # 1. TIGHT RANGE (matches scout_simple < 8%)
            if range_10d < 8:
                pb_signals.append(f"📊 Tight range ({range_10d:.1f}%)")
                setup_score += 15
            
            # 2. RANGE CONTRACTING (new - from scout_simple)
            if range_10d < range_20d * 0.7:
                pb_signals.append("🔧 Range contracting")
                setup_score += 10
            
            # 3. VOLUME DRYING UP (matches scout_simple < 60%)
            vol_ratio = recent_vol / avg_vol_20 if avg_vol_20 > 0 else 1.0
            if avg_vol_20 > 0 and vol_ratio < 0.6:
                pb_signals.append(f"🤫 Quiet volume ({vol_ratio:.1f}x)")
                setup_score += 15
            elif avg_vol_20 > 0 and vol_ratio < 0.8:
                pb_signals.append(f"📉 Low volume ({vol_ratio:.1f}x)")
                setup_score += 8
            
            # 4. NEAR 52-WEEK HIGH (matches scout_simple 5-15% below)
            if high_52w > 0:
                pct_from_high = (high_52w - price) / high_52w * 100
                if 5 <= pct_from_high <= 15:
                    pb_signals.append(f"📈 {pct_from_high:.0f}% from 52w high")
                    setup_score += 15
            
            # 5. HIGHER LOWS PATTERN (new - from scout_simple)
            if higher_lows:
                pb_signals.append("📐 Higher lows forming")
                setup_score += 15
            
            # 6. MA ALIGNED BULLISH
            if price > ma20 > ma50:
                pb_signals.append("↗️ Bullish MA cross")
                setup_score += 15
            
            # 7. RSI NEUTRAL (matches scout_simple 40-60)
            if 40 <= rsi <= 60:
                pb_signals.append(f"⚖️ RSI neutral ({rsi:.0f})")
                setup_score += 10
            elif 35 <= rsi <= 65:
                pb_signals.append(f"📊 RSI balanced ({rsi:.0f})")
                setup_score += 5
            
            # 8. BOLLINGER BAND SQUEEZE (new - from scout_simple)
            if bb_squeeze:
                pb_signals.append("🎯 BB squeeze (low volatility)")
                setup_score += 15
            
            # ============ BREAKOUT ANALYSIS (synced with scout_simple) ============
            bo_signals = []
            breakout_score = 0
            risk_score = 0
            
            # 20-day breakout
            if price >= high_20d:
                bo_signals.append("📊 20-day breakout")
                breakout_score += 25
            
            # Near 52w high (matches scout_simple > 90%)
            if high_52w > 0 and price >= high_52w * 0.90:
                bo_signals.append("📈 Near 52w high")
                breakout_score += 20
            
            # Volume surge
            vol_surge_ratio = today_vol / avg_vol_20 if avg_vol_20 > 0 else 1.0
            if avg_vol_20 > 0 and vol_surge_ratio > 1.5:
                bo_signals.append(f"📊 Vol surge {vol_surge_ratio:.1f}x")
                breakout_score += 25
            
            # Gap up
            if prev_close > 0 and open_today > prev_close * 1.02:
                bo_signals.append("⬆️ Gap up")
                breakout_score += 15
            
            # 2-week momentum (matches scout_simple > 10%)
            if change_2w > 10:
                bo_signals.append(f"🔥 +{change_2w:.0f}% in 2 weeks")
                breakout_score += 25
            elif change_5d > 5:
                bo_signals.append(f"↗️ +{change_5d:.1f}% in 5d")
                breakout_score += 10
            
            # Risk factors
            if change_5d > 30:
                bo_signals.append("⚠️ Extended (+30%)")
                risk_score += 20
            if rsi > 80:
                bo_signals.append(f"⚠️ RSI overbought ({rsi:.0f})")
                risk_score += 15
            
            net_score = breakout_score - risk_score
            
            # Determine which results to return
            prebreakout_result = None
            breakout_result = None
            
            # Only fetch sector/info if we have a candidate (LAZY LOADING)
            sector = 'Unknown'
            industry = 'Unknown'
            needs_info = setup_score >= 15 or breakout_score >= 20
            
            # Calculate volume ratio for ML
            vol_ratio = today_vol / avg_vol_20 if avg_vol_20 > 0 else 1.0
            
            # Market cap category
            market_cap = None
            market_cap_value = 0
            
            if needs_info:
                try:
                    info = stock.info
                    sector = info.get('sector', 'Unknown')
                    industry = info.get('industry', 'Unknown')
                    market_cap_value = info.get('marketCap', 0)
                    if market_cap_value:
                        if market_cap_value >= 200_000_000_000:
                            market_cap = 'MEGA'
                        elif market_cap_value >= 10_000_000_000:
                            market_cap = 'LARGE'
                        elif market_cap_value >= 2_000_000_000:
                            market_cap = 'MID'
                        elif market_cap_value >= 300_000_000:
                            market_cap = 'SMALL'
                        else:
                            market_cap = 'MICRO'
                    
                    # Save to cache for future turbo scans
                    try:
                        cache_data = {
                            'ticker': ticker,
                            'sector': sector,
                            'industry': industry,
                            'market_cap': market_cap_value,
                            'price': round(price, 2),
                            'volume': int(today_vol) if today_vol else 0,
                            'avg_volume': int(avg_vol_20) if avg_vol_20 else 0,
                            'fifty_two_week_high': info.get('fiftyTwoWeekHigh'),
                            'fifty_two_week_low': info.get('fiftyTwoWeekLow'),
                            'pe_ratio': info.get('trailingPE'),
                            'forward_pe': info.get('forwardPE'),
                            'dividend_yield': info.get('dividendYield', 0),
                            'history': {str(k): v for k, v in hist.tail(60).to_dict('index').items()},
                            'data_sources': ['yahoo'],
                            'fetch_time': datetime.now().isoformat(),
                            'confidence': {'overall_confidence': 60, 'grade': 'C', 'is_reliable': True},
                            'insider_activity': {'score': 50, 'signal': 'NEUTRAL'},
                            'short_interest': {'short_percent': 0, 'squeeze_score': 0, 'squeeze_signal': 'UNKNOWN'}
                        }
                        cache_file = self.cache_dir / f"{ticker}.json"
                        with open(cache_file, 'w') as f:
                            json.dump(cache_data, f, indent=2, default=str)
                    except:
                        pass
                except:
                    pass
            
            if setup_score >= 15:
                # Risk level for pre-breakout
                pb_risk_level = 'LOW'  # Pre-breakouts are by nature lower risk setups
                if rsi and rsi > 65:
                    pb_risk_level = 'MEDIUM'
                
                prebreakout_result = {
                    'ticker': ticker,
                    'name': ticker,
                    'price': round(price, 2),
                    'setup_score': setup_score,
                    'signals': pb_signals,
                    'risks': [],
                    'risk_level': pb_risk_level,
                    'scan_type': 'prebreakout',
                    'sector': sector,
                    'industry': industry,
                    'rsi': round(rsi, 1) if rsi and rsi == rsi else None,
                    'volume_ratio': round(vol_ratio, 2),
                    'market_cap': market_cap,
                    'high_52': high_52w,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Add ML score
                if self.ml_scorer and self.ml_scorer.has_data():
                    try:
                        ml_result = self.ml_scorer.score_stock(
                            ticker=ticker,
                            signals=pb_signals,
                            sector=sector,
                            industry=industry,
                            rsi=rsi if rsi and rsi == rsi else None,
                            volume_ratio=vol_ratio,
                            market_cap=market_cap
                        )
                        if ml_result:
                            prebreakout_result['ml_score'] = ml_result.get('ml_score')
                            prebreakout_result['ml_reasons'] = ml_result.get('reasons', [])
                            prebreakout_result['ml_warnings'] = ml_result.get('warnings', [])
                            prebreakout_result['ml_confidence'] = ml_result.get('confidence', {}).get('level', 'LOW')
                    except:
                        pass
            
            if breakout_score >= 20:
                # Build risk details list
                bo_risks = []
                if change_5d > 30:
                    bo_risks.append(f"Extended (+{change_5d:.0f}% in 5d)")
                if rsi > 80:
                    bo_risks.append(f"RSI overbought ({rsi:.0f})")
                
                # Risk level
                if risk_score >= 60:
                    bo_risk_level = 'HIGH'
                elif risk_score >= 30:
                    bo_risk_level = 'MEDIUM'
                else:
                    bo_risk_level = 'LOW'
                
                # Verdict
                if net_score >= 35:
                    bo_verdict = 'BUY'
                elif net_score >= 15:
                    bo_verdict = 'WATCH'
                elif net_score >= 0:
                    bo_verdict = '⚠️ CAUTION'
                else:
                    bo_verdict = '❌ AVOID'
                
                breakout_result = {
                    'ticker': ticker,
                    'name': ticker,
                    'price': round(price, 2),
                    'breakout_score': breakout_score,
                    'risk_score': risk_score,
                    'net_score': net_score,
                    'risk_level': bo_risk_level,
                    'verdict': bo_verdict,
                    'signals': bo_signals,
                    'risks': bo_risks,
                    'scan_type': 'breakout',
                    'sector': sector,
                    'industry': industry,
                    'rsi': round(rsi, 1) if rsi and rsi == rsi else None,
                    'volume_ratio': round(vol_ratio, 2),
                    'market_cap': market_cap,
                    'news': [],
                    'news_score': None,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Add ML score
                if self.ml_scorer and self.ml_scorer.has_data():
                    try:
                        ml_result = self.ml_scorer.score_stock(
                            ticker=ticker,
                            signals=bo_signals,
                            sector=sector,
                            industry=industry,
                            rsi=rsi if rsi and rsi == rsi else None,
                            volume_ratio=vol_ratio,
                            market_cap=market_cap
                        )
                        if ml_result:
                            breakout_result['ml_score'] = ml_result.get('ml_score')
                            breakout_result['ml_reasons'] = ml_result.get('reasons', [])
                            breakout_result['ml_warnings'] = ml_result.get('warnings', [])
                            breakout_result['ml_confidence'] = ml_result.get('confidence', {}).get('level', 'LOW')
                    except:
                        pass
            
            return prebreakout_result, breakout_result
            
        except Exception as e:
            pass
        
        return None, None
    
    def analyze_prebreakout(self, ticker):
        """Analyze a stock for pre-breakout signals."""
        try:
            self.rate_limit()
            stock = yf.Ticker(ticker)
            hist = stock.history(period="3mo")
            
            if hist.empty or len(hist) < 30:
                return None
            
            price = hist['Close'].iloc[-1]
            
            # Get sector/industry for ML learning
            try:
                info = stock.info
                sector = info.get('sector', 'Unknown')
                industry = info.get('industry', 'Unknown')
            except:
                sector = 'Unknown'
                industry = 'Unknown'
            
            # Pre-breakout signals
            signals = []
            setup_score = 0
            
            # 1. Tight range (consolidation)
            recent = hist.tail(10)
            range_pct = (recent['High'].max() - recent['Low'].min()) / recent['Low'].min() * 100
            if range_pct < 10:
                signals.append("Tight consolidation")
                setup_score += 25
            
            # 2. Volume drying up (quiet before storm)
            avg_vol_20 = hist['Volume'].tail(20).mean()
            recent_vol = hist['Volume'].tail(5).mean()
            if avg_vol_20 > 0 and recent_vol < avg_vol_20 * 0.7:
                signals.append("Volume contraction")
                setup_score += 20
            
            # 3. Near resistance (within 5%)
            high_52w = hist['High'].max()
            if high_52w > 0 and price > high_52w * 0.95:
                signals.append("Near 52w high")
                setup_score += 20
            
            # 4. Moving average support
            ma20 = hist['Close'].tail(20).mean()
            ma50 = hist['Close'].tail(50).mean() if len(hist) >= 50 else ma20
            if price > ma20 > ma50:
                signals.append("MA aligned bullish")
                setup_score += 15
            
            # 5. RSI in neutral zone (not overbought)
            delta = hist['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 0.001)
            rsi = 100 - (100 / (1 + rs.iloc[-1]))
            if 40 <= rsi <= 60:
                signals.append("RSI neutral")
                setup_score += 10
            
            if setup_score >= 25:
                result = {
                    'ticker': ticker,
                    'price': round(price, 2),
                    'setup_score': setup_score,
                    'signals': signals,
                    'scan_type': 'prebreakout',
                    'sector': sector,
                    'industry': industry,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Add ML score if available
                if self.ml_scorer and self.ml_scorer.has_data():
                    try:
                        ml_result = self.ml_scorer.score_stock(
                            ticker=ticker,
                            signals=signals,
                            sector=sector,
                            industry=industry
                        )
                        if ml_result:
                            result['ml_score'] = ml_result.get('ml_score')
                    except Exception as e:
                        pass
                
                return result
            
        except Exception as e:
            pass
        
        return None
    
    def analyze_breakout(self, ticker):
        """Analyze a stock for active breakout signals."""
        try:
            self.rate_limit()
            stock = yf.Ticker(ticker)
            hist = stock.history(period="3mo")
            
            if hist.empty or len(hist) < 30:
                return None
            
            price = hist['Close'].iloc[-1]
            
            # Get sector/industry for ML learning
            try:
                info = stock.info
                sector = info.get('sector', 'Unknown')
                industry = info.get('industry', 'Unknown')
            except:
                sector = 'Unknown'
                industry = 'Unknown'
            
            # Breakout signals
            signals = []
            breakout_score = 0
            risk_score = 0
            
            # 1. Price breakout - new highs
            high_20d = hist['High'].tail(20).max()
            high_52w = hist['High'].max()
            
            if price >= high_20d:
                signals.append("20-day breakout")
                breakout_score += 25
            if price >= high_52w * 0.98:
                signals.append("Near 52w high")
                breakout_score += 20
            
            # 2. Volume surge
            avg_vol = hist['Volume'].tail(20).mean()
            today_vol = hist['Volume'].iloc[-1]
            if avg_vol > 0 and today_vol > avg_vol * 1.5:
                signals.append("Volume surge")
                breakout_score += 25
            
            # 3. Gap up
            prev_close = hist['Close'].iloc[-2] if len(hist) >= 2 else price
            open_today = hist['Open'].iloc[-1]
            if prev_close > 0 and open_today > prev_close * 1.02:
                signals.append("Gap up")
                breakout_score += 15
            
            # 4. Strong momentum
            change_5d = (price - hist['Close'].iloc[-6]) / hist['Close'].iloc[-6] * 100 if len(hist) >= 6 else 0
            if change_5d > 10:
                signals.append(f"+{change_5d:.1f}% in 5d")
                breakout_score += 15
            
            # Risk factors
            if change_5d > 30:
                risk_score += 20  # Extended
            
            delta = hist['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss.replace(0, 0.001)
            rsi = 100 - (100 / (1 + rs.iloc[-1]))
            if rsi > 80:
                risk_score += 15  # Overbought
            
            net_score = breakout_score - risk_score
            
            if breakout_score >= 30:
                result = {
                    'ticker': ticker,
                    'price': round(price, 2),
                    'breakout_score': breakout_score,
                    'risk_score': risk_score,
                    'net_score': net_score,
                    'signals': signals,
                    'scan_type': 'breakout',
                    'sector': sector,
                    'industry': industry,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Add ML score if available
                if self.ml_scorer and self.ml_scorer.has_data():
                    try:
                        ml_result = self.ml_scorer.score_stock(
                            ticker=ticker,
                            signals=signals,
                            sector=sector,
                            industry=industry
                        )
                        if ml_result:
                            result['ml_score'] = ml_result.get('ml_score')
                    except Exception as e:
                        pass
                
                return result
            
        except Exception as e:
            pass
        
        return None
    
    def run_scan(self, scan_type='both', max_stocks=2000, turbo=False):
        """
        Run the specified scan type.
        
        Args:
            scan_type: 'both', 'prebreakout', or 'breakout'
            max_stocks: Maximum number of stocks to scan
            turbo: If True, use cached data for ~10x faster scanning
        """
        mode = "TURBO" if turbo else ("FULL (deep)" if FULL_ANALYSIS_AVAILABLE and DATA_SERVICES_AVAILABLE else "standard")
        self.log(f"Starting {scan_type} scan ({mode} mode)...")
        
        # Capture macro snapshot at start
        self.capture_macro()
        
        # Get stocks to scan
        all_stocks = self.get_stock_universe()
        
        # For turbo mode, only scan stocks with cache files
        if turbo:
            cached_stocks = [t for t in all_stocks if (self.cache_dir / f"{t}.json").exists()]
            self.log(f"Turbo mode: {len(cached_stocks)} stocks have cache data")
            all_stocks = cached_stocks
            random.shuffle(all_stocks)  # Shuffle turbo (all cached, order doesn't matter)
        # Standard/Full mode: keep priority order (mega > large > mid > small)
        # Don't shuffle - the universe is already priority-sorted
        
        stocks_to_scan = all_stocks[:max_stocks]
        
        self.log(f"Scanning {len(stocks_to_scan)} stocks...")
        
        results = {
            'prebreakout': [],
            'breakout': []
        }
        
        for i, ticker in enumerate(stocks_to_scan):
            try:
                # TURBO MODE: Use cached data (no API calls)
                if turbo:
                    pb_result, bo_result = self.analyze_from_cache(ticker)
                    if scan_type in ['prebreakout', 'both'] and pb_result:
                        results['prebreakout'].append(pb_result)
                    if scan_type in ['breakout', 'both'] and bo_result:
                        results['breakout'].append(bo_result)
                # STANDARD MODE: Use FULL GUI analysis (same as manual scans)
                # Only run the analysis type(s) actually requested to avoid wasting API calls
                elif FULL_ANALYSIS_AVAILABLE and DATA_SERVICES_AVAILABLE:
                    if scan_type == 'both':
                        pb_result, bo_result = self.analyze_full_unified(ticker)
                        if pb_result:
                            results['prebreakout'].append(pb_result)
                        if bo_result:
                            results['breakout'].append(bo_result)
                    elif scan_type == 'prebreakout':
                        raw = self.analyze_prebreakout_full(ticker)
                        if raw and raw.get('setup_score', 0) >= 15:
                            raw['scan_type'] = 'prebreakout'
                            raw['timestamp'] = datetime.now().isoformat()
                            if 'risks' not in raw: raw['risks'] = []
                            if 'risk_level' not in raw: raw['risk_level'] = 'LOW'
                            if 'name' not in raw: raw['name'] = raw.get('ticker', ticker)
                            results['prebreakout'].append(raw)
                    elif scan_type == 'breakout':
                        raw = self.analyze_breakout_full(ticker)
                        if raw and raw.get('breakout_score', 0) >= 20:
                            raw['scan_type'] = 'breakout'
                            raw['timestamp'] = datetime.now().isoformat()
                            raw['net_score'] = raw.get('breakout_score', 0) - raw.get('risk_score', 0)
                            if 'risks' not in raw: raw['risks'] = []
                            if 'risk_level' not in raw: raw['risk_level'] = 'LOW'
                            if 'name' not in raw: raw['name'] = raw.get('ticker', ticker)
                            if 'news' not in raw: raw['news'] = []
                            if 'verdict' not in raw:
                                net = raw['net_score']
                                raw['verdict'] = 'BUY' if net >= 35 else 'WATCH' if net >= 15 else 'CAUTION' if net >= 0 else 'AVOID'
                            results['breakout'].append(raw)
                # FALLBACK: Use lightweight analysis if GUI imports failed
                elif scan_type == 'both':
                    pb_result, bo_result = self.analyze_stock_unified(ticker)
                    if pb_result:
                        results['prebreakout'].append(pb_result)
                    if bo_result:
                        results['breakout'].append(bo_result)
                else:
                    if scan_type == 'prebreakout':
                        result = self.analyze_prebreakout(ticker)
                        if result:
                            results['prebreakout'].append(result)
                    elif scan_type == 'breakout':
                        result = self.analyze_breakout(ticker)
                        if result:
                            results['breakout'].append(result)
                
                if (i + 1) % 20 == 0:
                    pb_count = len(results['prebreakout'])
                    bo_count = len(results['breakout'])
                    self.log(f"Progress: {i+1}/{len(stocks_to_scan)} - Found {pb_count} pre-breakouts, {bo_count} breakouts")
                    
            except Exception as e:
                pass
        
        # Sort results
        results['prebreakout'].sort(key=lambda x: x['setup_score'], reverse=True)
        results['breakout'].sort(key=lambda x: x.get('net_score', 0), reverse=True)
        
        # Save results WITH MACRO SNAPSHOT for ML learning
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        
        if scan_type in ['prebreakout', 'both'] and results['prebreakout']:
            # Add macro snapshot to each result for ML
            save_data = []
            for r in results['prebreakout']:
                r_copy = r.copy()
                r_copy['macro_snapshot'] = self.macro_snapshot
                save_data.append(r_copy)
            
            filename = self.results_dir / f"scan_prebreakout_{timestamp}.json"
            with open(filename, 'w') as f:
                json.dump(save_data, f, indent=2, default=str)
            self.log(f"Saved {len(results['prebreakout'])} pre-breakout results to {filename.name}")
        
        if scan_type in ['breakout', 'both'] and results['breakout']:
            # Add macro snapshot to each result for ML
            save_data = []
            for r in results['breakout']:
                r_copy = r.copy()
                r_copy['macro_snapshot'] = self.macro_snapshot
                save_data.append(r_copy)
            
            filename = self.results_dir / f"scan_breakout_{timestamp}.json"
            with open(filename, 'w') as f:
                json.dump(save_data, f, indent=2, default=str)
            self.log(f"Saved {len(results['breakout'])} breakout results to {filename.name}")
        
        # Summary
        self.log("=" * 50)
        self.log("SCAN COMPLETE")
        self.log(f"Pre-breakout setups found: {len(results['prebreakout'])}")
        self.log(f"Breakout candidates found: {len(results['breakout'])}")
        self.log("=" * 50)
        
        # Print top 5 of each
        if results['prebreakout']:
            self.log("\nTop 5 Pre-Breakout Setups:")
            for r in results['prebreakout'][:5]:
                self.log(f"  {r['ticker']}: ${r['price']} - Score: {r['setup_score']} - {', '.join(r['signals'][:2])}")
        
        if results['breakout']:
            self.log("\nTop 5 Breakout Candidates:")
            for r in results['breakout'][:5]:
                self.log(f"  {r['ticker']}: ${r['price']} - Net: {r['net_score']} - {', '.join(r['signals'][:2])}")
        
        # AUTO-LOG TO TRACKER DATABASE
        if results['prebreakout']:
            self.log_to_tracker(results['prebreakout'], 'PRE-BREAKOUT')
        if results['breakout']:
            self.log_to_tracker(results['breakout'], 'BREAKOUT')
        
        return results
    
    def log_to_tracker(self, results, scan_type):
        """Automatically log scan results to the Prediction Tracker database."""
        if not results:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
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
                    requested_by TEXT,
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
                    ml_score INTEGER,
                    ml_pick INTEGER DEFAULT 0,
                    macro_date TEXT,
                    FOREIGN KEY (batch_id) REFERENCES batches(id)
                )
            ''')
            
            # Add columns if missing
            for col_sql in [
                'ALTER TABLE predictions ADD COLUMN ml_score INTEGER',
                'ALTER TABLE predictions ADD COLUMN ml_pick INTEGER DEFAULT 0',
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
            
            # Calculate averages
            if scan_type == 'PRE-BREAKOUT':
                scores = [r.get('setup_score', 0) for r in results]
            else:
                scores = [r.get('breakout_score', 0) for r in results]
            risks = [r.get('risk_score', 0) for r in results]
            avg_score = sum(scores) / len(scores) if scores else 0
            avg_risk = sum(risks) / len(risks) if risks else 0
            
            # Create batch
            batch_name = f"Auto {scan_type} {now.strftime('%I:%M %p')}"
            macro_info = ""
            if self.macro_snapshot:
                sentiment = self.macro_snapshot.get('macro_sentiment', 'N/A')
                macro_info = f" | Macro: {sentiment}"
            
            c.execute('''
                INSERT INTO batches (batch_name, scan_datetime, scan_date, stock_count, 
                                    avg_breakout_score, avg_risk_score, source_type, notes, requested_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                batch_name,
                scan_datetime,
                scan_date,
                len(results),
                avg_score,
                avg_risk,
                scan_type,
                f"Automated scan{macro_info}",
                "AUTO"
            ))
            
            batch_id = c.lastrowid
            
            # Capture macro signals for this scan batch
            scan_id = f"headless_{batch_id}_{scan_datetime}"
            macro_tags_json = None
            try:
                if self.news_scorer:
                    macro_result = self.news_scorer.capture_macro_signals(
                        scan_id=scan_id, 
                        use_finnhub=False  # Use scraping for now
                    )
                    active_tags = macro_result.get('active_tags', [])
                    if active_tags:
                        macro_tags_json = json.dumps(active_tags)
                    print(f"📊 Macro captured: {len(active_tags)} tags")
            except Exception as e:
                print(f"⚠️ Macro capture failed: {e}")
            
            # Find ML top picks
            ml_pick_tickers = set()
            if self.ml_scorer:
                ml_candidates = [r for r in results if r.get('ml_score') and r['ml_score'] >= 50]
                ml_candidates.sort(key=lambda x: x.get('ml_score', 0), reverse=True)
                ml_pick_tickers = {r['ticker'] for r in ml_candidates[:10]}
            
            # Insert predictions
            logged = 0
            news_captured = 0
            for result in results:
                try:
                    ticker = result['ticker']
                    signals_str = " | ".join(result.get('signals', [])[:5])
                    
                    # Get score based on scan type
                    if scan_type == 'PRE-BREAKOUT':
                        score = result.get('setup_score', 0)
                        verdict = "PRE-BREAKOUT SETUP"
                    else:
                        score = result.get('breakout_score', 0)
                        net = result.get('net_score', 0)
                        # Stricter thresholds based on actual win rate data
                        if net >= 35:
                            verdict = "💹 BUY"
                        elif net >= 15:
                            verdict = "👁️ WATCH"
                        elif net >= 0:
                            verdict = "⚠️ CAUTION"
                        else:
                            verdict = "❌ AVOID"
                    
                    ml_score = result.get('ml_score')
                    is_ml_pick = 1 if ticker in ml_pick_tickers else 0
                    
                    # Capture stock-specific news
                    if self.news_scorer:
                        try:
                            news_result = self.news_scorer.capture_stock_news(
                                ticker, 
                                current_price=result.get('price')
                            )
                            if news_result.get('new_captured', 0) > 0:
                                news_captured += news_result['new_captured']
                        except:
                            pass
                    
                    # Prepare macro snapshot JSON to store with prediction
                    macro_json = None
                    vix_level = None
                    if self.macro_snapshot:
                        import json
                        try:
                            macro_json = json.dumps(self.macro_snapshot)
                            vix_level = self.macro_snapshot.get('vix')
                        except:
                            pass
                    
                    # Get news sentiment for this ticker
                    stock_news_score = None
                    stock_news_sentiment = None
                    stock_news_count = None
                    if self.news_scorer:
                        try:
                            stock_news = self.news_scorer.get_stock_news_score(ticker)
                            if stock_news:
                                stock_news_score = stock_news.get('score')
                                stock_news_sentiment = stock_news.get('recent_sentiment')
                                stock_news_count = stock_news.get('news_count', 0)
                        except:
                            pass
                    
                    c.execute('''
                        INSERT INTO predictions (batch_id, ticker, name, scan_date, scan_price, 
                                               verdict, breakout_score, risk_score, source, signals,
                                               ml_score, ml_pick, macro_date, macro_snapshot,
                                               sector, rsi, volume_ratio, market_cap, vix_level, industry,
                                               stock_news_score, stock_news_sentiment, stock_news_count, macro_tags)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        batch_id,
                        ticker,
                        result.get('name', ticker),
                        scan_date,
                        result.get('price', 0),
                        verdict,
                        score,
                        result.get('risk_score', 0),
                        scan_type,
                        signals_str,
                        ml_score,
                        is_ml_pick,
                        scan_date,
                        macro_json,
                        result.get('sector'),
                        result.get('rsi'),
                        result.get('volume_ratio'),
                        result.get('market_cap'),
                        vix_level,
                        result.get('industry'),
                        stock_news_score,
                        stock_news_sentiment,
                        stock_news_count,
                        macro_tags_json
                    ))
                    logged += 1
                except Exception as e:
                    pass
            
            conn.commit()
            conn.close()
            
            self.log(f"✅ Logged {logged} {scan_type} results to Tracker (Batch #{batch_id})")
            if news_captured > 0:
                self.log(f"📰 Captured {news_captured} news items for tracked stocks")
            
        except Exception as e:
            self.log("[ERR] Failed to log to tracker: " + str(e))


def main():
    # Fix Windows encoding for subprocess compatibility
    import io
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    
    parser = argparse.ArgumentParser(description="Headless Stock Scanner for Automation")
    parser.add_argument('--scan', choices=['prebreakout', 'breakout', 'both'], 
                       default='both', help='Type of scan to run')
    parser.add_argument('--max', type=int, default=500, 
                       help='Maximum number of stocks to scan (default: 500)')
    parser.add_argument('--auto', action='store_true',
                       help='Auto mode - suppress interactive prompts')
    parser.add_argument('--turbo', action='store_true',
                       help='Turbo mode - use cached data for ~10x faster scanning')
    
    args = parser.parse_args()
    
    print()
    print("=" * 60)
    print("           HEADLESS STOCK SCANNER")
    print(f"           Scan Type: {args.scan.upper()}")
    if args.turbo:
        print("           Mode: TURBO (using cached data)")
    elif FULL_ANALYSIS_AVAILABLE and DATA_SERVICES_AVAILABLE:
        print("           Mode: FULL DEEP ANALYSIS (identical to GUI)")
    else:
        print("           Mode: STANDARD (lightweight)")
    print(f"           Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print()
    
    scanner = HeadlessScanner()
    results = scanner.run_scan(scan_type=args.scan, max_stocks=args.max, turbo=args.turbo)
    
    # Return code based on results
    if args.scan == 'prebreakout':
        sys.exit(0 if results['prebreakout'] else 1)
    elif args.scan == 'breakout':
        sys.exit(0 if results['breakout'] else 1)
    else:
        sys.exit(0 if results['prebreakout'] or results['breakout'] else 1)


if __name__ == "__main__":
    main()
