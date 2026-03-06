"""
Breakout Hunter - Find Obscure Stocks with Breakout Potential
Analyzes catalysts, trends, news sentiment, and decline risk
Focuses on small-cap, unknown, and newly listed stocks
"""

import json
import os
import re
import time
from pathlib import Path
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, List, Dict
import requests
import yfinance as yf

import config


class BreakoutHunter:
    """
    Find obscure stocks with breakout potential
    Analyzes catalysts, trends, and decline risk
    """
    
    def __init__(self):
        self.cache_dir = Path("cache")
        self.results_dir = Path("breakout_alerts")
        self.results_dir.mkdir(exist_ok=True)
        
        # API keys for news
        self.news_api_key = os.getenv("NEWS_API_KEY")  # newsapi.org
        self.finnhub_key = os.getenv("FINNHUB_API_KEY")  # finnhub.io (free)
        
    # ================================================================
    # STOCK DISCOVERY - Find Obscure/Unknown Stocks
    # ================================================================
    
    def discover_small_caps(self, min_price=0.50, max_price=20, max_market_cap=2e9):
        """
        Find small-cap and micro-cap stocks that fly under the radar
        """
        print("\n🔍 DISCOVERING OBSCURE SMALL-CAP STOCKS...")
        
        discovered = []
        
        # Method 1: Scan existing cache for small-caps
        print("  Scanning cached stocks...")
        for cache_file in self.cache_dir.glob("*.json"):
            try:
                with open(cache_file) as f:
                    data = json.load(f)
                    price = data.get('current_price', 0)
                    mcap = data.get('market_cap', 0) or 0
                    
                    if min_price <= price <= max_price and 0 < mcap < max_market_cap:
                        discovered.append({
                            'ticker': data['ticker'],
                            'name': data.get('name', ''),
                            'price': price,
                            'market_cap': mcap,
                            'sector': data.get('sector', 'Unknown'),
                            'source': 'cache'
                        })
            except:
                continue
        
        print(f"  Found {len(discovered)} small-caps in cache")
        
        # Method 2: Finviz screener for small-caps
        finviz_stocks = self._scrape_finviz_screener(max_price, max_market_cap)
        discovered.extend(finviz_stocks)
        
        # Method 3: Recent IPOs (potential breakouts)
        ipos = self._get_recent_ipos()
        discovered.extend(ipos)
        
        # Remove duplicates
        seen = set()
        unique = []
        for stock in discovered:
            if stock['ticker'] not in seen:
                seen.add(stock['ticker'])
                unique.append(stock)
        
        print(f"\n  ✓ Total unique discoveries: {len(unique)}")
        return unique
    
    def _scrape_finviz_screener(self, max_price=20, max_market_cap=2e9):
        """Scrape Finviz for small-cap stocks with momentum"""
        try:
            from bs4 import BeautifulSoup
            
            # Finviz screener URL for small-caps with momentum
            url = f"https://finviz.com/screener.ashx?v=111&f=cap_smallunder,sh_avgvol_o100,sh_price_u{int(max_price)},ta_perf_1wup&ft=4"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=15)
            if response.status_code != 200:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            stocks = []
            
            # Find the screener table
            table = soup.find('table', {'class': 'styled-table-new'})
            if table:
                rows = table.find_all('tr')[1:]  # Skip header
                for row in rows[:50]:  # Limit to 50
                    cells = row.find_all('td')
                    if len(cells) >= 10:
                        ticker = cells[1].text.strip()
                        stocks.append({
                            'ticker': ticker,
                            'name': cells[2].text.strip() if len(cells) > 2 else '',
                            'sector': cells[3].text.strip() if len(cells) > 3 else 'Unknown',
                            'source': 'finviz_screener'
                        })
            
            print(f"  Finviz screener: {len(stocks)} stocks")
            return stocks
            
        except Exception as e:
            print(f"  Finviz screener error: {e}")
            return []
    
    def _get_recent_ipos(self, days=90):
        """Get recently IPO'd stocks - potential breakout candidates"""
        try:
            # Try to get recent IPOs from various sources
            ipos = []
            
            # Method 1: Finnhub API (if available)
            if self.finnhub_key:
                url = f"https://finnhub.io/api/v1/ipo/calendar?token={self.finnhub_key}"
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    for ipo in data.get('ipoCalendar', []):
                        ipos.append({
                            'ticker': ipo.get('symbol', ''),
                            'name': ipo.get('name', ''),
                            'ipo_date': ipo.get('date', ''),
                            'source': 'finnhub_ipo'
                        })
            
            # Method 2: Known recent IPO list (fallback)
            recent_ipos = [
                'ARM', 'BIRK', 'CART', 'CAVA', 'COCO', 'CRDO', 'IBTA',
                'KARO', 'LNZA', 'PRPH', 'RELY', 'SAG', 'SOUN', 'TOST',
                'VFS', 'VKTX', 'WING'  # Add more as they come
            ]
            
            for ticker in recent_ipos:
                if ticker not in [i['ticker'] for i in ipos]:
                    ipos.append({'ticker': ticker, 'source': 'recent_ipo_list'})
            
            print(f"  Recent IPOs: {len(ipos)} stocks")
            return ipos
            
        except Exception as e:
            print(f"  IPO fetch error: {e}")
            return []
    
    # ================================================================
    # BREAKOUT DETECTION
    # ================================================================
    
    def analyze_breakout_potential(self, ticker):
        """
        Analyze a stock's breakout potential
        Returns score 0-100 and detailed analysis
        """
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="3mo")
            info = stock.info
            
            if hist.empty or len(hist) < 20:
                return None
            
            analysis = {
                'ticker': ticker,
                'name': info.get('longName', ticker),
                'price': hist['Close'].iloc[-1],
                'breakout_score': 0,
                'signals': [],
                'risks': [],
                'catalysts': []
            }
            
            # ---- BREAKOUT SIGNALS ----
            
            # 1. Price near 52-week high (within 10%)
            high_52w = info.get('fiftyTwoWeekHigh', 0)
            if high_52w and analysis['price'] >= high_52w * 0.90:
                analysis['signals'].append(f"Near 52-week high (${high_52w:.2f})")
                analysis['breakout_score'] += 15
            
            # 2. Volume surge (2x average)
            avg_vol = hist['Volume'].mean()
            recent_vol = hist['Volume'].iloc[-5:].mean()
            if avg_vol > 0 and recent_vol > avg_vol * 1.5:
                vol_ratio = recent_vol / avg_vol
                analysis['signals'].append(f"Volume surge: {vol_ratio:.1f}x average")
                analysis['breakout_score'] += min(20, int(vol_ratio * 5))
            
            # 3. Breaking above resistance (20-day high)
            high_20d = hist['High'].iloc[-20:].max()
            if analysis['price'] >= high_20d * 0.98:
                analysis['signals'].append(f"Breaking 20-day resistance (${high_20d:.2f})")
                analysis['breakout_score'] += 15
            
            # 4. Strong momentum (price up 10%+ in 2 weeks)
            if len(hist) >= 10:
                price_2w_ago = hist['Close'].iloc[-10]
                pct_change = (analysis['price'] - price_2w_ago) / price_2w_ago * 100
                if pct_change > 10:
                    analysis['signals'].append(f"Strong momentum: +{pct_change:.1f}% in 2 weeks")
                    analysis['breakout_score'] += min(20, int(pct_change))
            
            # 5. Moving average crossover (20 > 50)
            if len(hist) >= 50:
                ma20 = hist['Close'].iloc[-20:].mean()
                ma50 = hist['Close'].iloc[-50:].mean()
                if ma20 > ma50:
                    analysis['signals'].append(f"Bullish MA crossover (20 > 50)")
                    analysis['breakout_score'] += 10
            
            # 6. Consolidation breakout (low volatility then expansion)
            if len(hist) >= 20:
                recent_range = (hist['High'].iloc[-5:].max() - hist['Low'].iloc[-5:].min()) / analysis['price']
                prior_range = (hist['High'].iloc[-20:-5].max() - hist['Low'].iloc[-20:-5].min()) / analysis['price']
                if recent_range > prior_range * 1.5:
                    analysis['signals'].append("Breaking out of consolidation")
                    analysis['breakout_score'] += 15
            
            # ---- FUNDAMENTAL CATALYSTS ----
            
            # Revenue growth
            rev_growth = info.get('revenueGrowth', 0)
            if rev_growth and rev_growth > 0.2:
                analysis['catalysts'].append(f"Revenue growth: +{rev_growth*100:.0f}%")
                analysis['breakout_score'] += 10
            
            # Earnings growth
            earn_growth = info.get('earningsGrowth', 0)
            if earn_growth and earn_growth > 0.2:
                analysis['catalysts'].append(f"Earnings growth: +{earn_growth*100:.0f}%")
                analysis['breakout_score'] += 10
            
            # Cap the score
            analysis['breakout_score'] = min(100, analysis['breakout_score'])
            
            return analysis
            
        except Exception as e:
            return {'ticker': ticker, 'error': str(e)}
    
    # ================================================================
    # NEWS & SENTIMENT ANALYSIS
    # ================================================================
    
    def get_news_sentiment(self, ticker):
        """
        Get recent news and analyze sentiment
        Returns sentiment score and news items
        """
        news_items = []
        
        # Try Yahoo Finance news
        try:
            stock = yf.Ticker(ticker)
            yahoo_news = stock.news
            
            for item in yahoo_news[:10]:
                news_items.append({
                    'title': item.get('title', ''),
                    'publisher': item.get('publisher', ''),
                    'link': item.get('link', ''),
                    'time': datetime.fromtimestamp(item.get('providerPublishTime', 0)),
                    'source': 'yahoo'
                })
        except:
            pass
        
        # Try Finnhub news API
        if self.finnhub_key:
            try:
                today = datetime.now().strftime('%Y-%m-%d')
                week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
                url = f"https://finnhub.io/api/v1/company-news?symbol={ticker}&from={week_ago}&to={today}&token={self.finnhub_key}"
                
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    for item in response.json()[:10]:
                        news_items.append({
                            'title': item.get('headline', ''),
                            'summary': item.get('summary', ''),
                            'source': 'finnhub',
                            'sentiment': item.get('sentiment', 0)
                        })
            except:
                pass
        
        # Analyze sentiment from titles
        sentiment = self._analyze_sentiment(news_items)
        
        return {
            'ticker': ticker,
            'news_count': len(news_items),
            'news': news_items[:5],  # Return top 5
            'sentiment': sentiment
        }
    
    def _analyze_sentiment(self, news_items):
        """Simple keyword-based sentiment analysis"""
        positive_words = [
            'surge', 'soar', 'jump', 'gain', 'rise', 'up', 'high', 'record',
            'beat', 'exceed', 'strong', 'growth', 'profit', 'buy', 'upgrade',
            'bullish', 'breakthrough', 'success', 'win', 'deal', 'partner',
            'launch', 'expand', 'boom', 'rally', 'breakout'
        ]
        
        negative_words = [
            'fall', 'drop', 'decline', 'down', 'low', 'miss', 'weak', 'loss',
            'sell', 'downgrade', 'bearish', 'warning', 'cut', 'layoff', 'debt',
            'lawsuit', 'investigation', 'fraud', 'crash', 'plunge', 'concern',
            'risk', 'trouble', 'problem', 'delay', 'fail'
        ]
        
        pos_count = 0
        neg_count = 0
        
        for item in news_items:
            title = item.get('title', '').lower()
            summary = item.get('summary', '').lower()
            text = title + ' ' + summary
            
            for word in positive_words:
                if word in text:
                    pos_count += 1
            
            for word in negative_words:
                if word in text:
                    neg_count += 1
        
        total = pos_count + neg_count
        if total == 0:
            return {'score': 0, 'label': 'NEUTRAL', 'positive': 0, 'negative': 0}
        
        score = (pos_count - neg_count) / total * 100
        
        if score > 20:
            label = 'BULLISH'
        elif score > 0:
            label = 'SLIGHTLY_BULLISH'
        elif score < -20:
            label = 'BEARISH'
        elif score < 0:
            label = 'SLIGHTLY_BEARISH'
        else:
            label = 'NEUTRAL'
        
        return {
            'score': score,
            'label': label,
            'positive': pos_count,
            'negative': neg_count
        }
    
    # ================================================================
    # RISK & DECLINE ANALYSIS
    # ================================================================
    
    def analyze_decline_risk(self, ticker):
        """
        Analyze likelihood of price decline
        Returns risk score 0-100 (higher = more risky)
        """
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="6mo")
            info = stock.info
            
            if hist.empty:
                return None
            
            risk = {
                'ticker': ticker,
                'risk_score': 0,
                'risk_factors': [],
                'warnings': []
            }
            
            price = hist['Close'].iloc[-1]
            
            # ---- PRICE RISK FACTORS ----
            
            # 1. Extended from 50-day MA (overbought)
            if len(hist) >= 50:
                ma50 = hist['Close'].iloc[-50:].mean()
                extension = (price - ma50) / ma50 * 100
                if extension > 20:
                    risk['risk_factors'].append(f"Overextended: {extension:.0f}% above 50-day MA")
                    risk['risk_score'] += min(25, int(extension))
            
            # 2. Near 52-week low (could go lower)
            low_52w = info.get('fiftyTwoWeekLow', 0)
            high_52w = info.get('fiftyTwoWeekHigh', 0)
            if low_52w and high_52w:
                position = (price - low_52w) / (high_52w - low_52w) if high_52w > low_52w else 0
                if position < 0.2:
                    risk['risk_factors'].append(f"Near 52-week low - downtrend intact")
                    risk['risk_score'] += 15
            
            # 3. High volatility
            if len(hist) >= 20:
                daily_returns = hist['Close'].pct_change().dropna()
                volatility = daily_returns.std() * 100
                if volatility > 5:
                    risk['risk_factors'].append(f"High volatility: {volatility:.1f}% daily swings")
                    risk['risk_score'] += min(20, int(volatility * 2))
            
            # 4. Declining volume (losing interest)
            if len(hist) >= 20:
                vol_early = hist['Volume'].iloc[:10].mean()
                vol_recent = hist['Volume'].iloc[-10:].mean()
                if vol_early > 0 and vol_recent < vol_early * 0.5:
                    risk['risk_factors'].append(f"Volume declining: {vol_recent/vol_early*100:.0f}% of average")
                    risk['risk_score'] += 15
            
            # ---- FUNDAMENTAL RISK FACTORS ----
            
            # 5. High debt
            debt_equity = info.get('debtToEquity', 0)
            if debt_equity and debt_equity > 200:
                risk['risk_factors'].append(f"High debt: D/E ratio {debt_equity:.0f}%")
                risk['risk_score'] += 15
            
            # 6. Negative earnings
            pe = info.get('trailingPE', 0)
            if pe and pe < 0:
                risk['risk_factors'].append("Negative earnings (not profitable)")
                risk['risk_score'] += 10
            
            # 7. Declining revenue
            rev_growth = info.get('revenueGrowth', 0)
            if rev_growth and rev_growth < -0.1:
                risk['risk_factors'].append(f"Revenue declining: {rev_growth*100:.0f}%")
                risk['risk_score'] += 15
            
            # 8. Low liquidity (hard to exit)
            avg_volume = info.get('averageVolume', 0)
            if avg_volume and avg_volume < 50000:
                risk['risk_factors'].append(f"Low liquidity: {avg_volume:,} avg volume")
                risk['risk_score'] += 10
            
            # 9. Short interest (potential squeeze OR decline)
            short_pct = info.get('shortPercentOfFloat', 0)
            if short_pct and short_pct > 0.15:
                risk['warnings'].append(f"High short interest: {short_pct*100:.0f}% - could squeeze OR crash")
                risk['risk_score'] += 10
            
            # Cap the score
            risk['risk_score'] = min(100, risk['risk_score'])
            
            # Risk level label
            if risk['risk_score'] >= 60:
                risk['risk_level'] = 'HIGH'
            elif risk['risk_score'] >= 40:
                risk['risk_level'] = 'MODERATE'
            elif risk['risk_score'] >= 20:
                risk['risk_level'] = 'LOW'
            else:
                risk['risk_level'] = 'VERY_LOW'
            
            return risk
            
        except Exception as e:
            return {'ticker': ticker, 'error': str(e)}
    
    # ================================================================
    # COMPREHENSIVE ANALYSIS
    # ================================================================
    
    def full_analysis(self, ticker):
        """
        Complete analysis: breakout potential + news + risk
        """
        print(f"\n  Analyzing {ticker}...")
        
        result = {
            'ticker': ticker,
            'timestamp': datetime.now().isoformat()
        }
        
        # Get breakout analysis
        breakout = self.analyze_breakout_potential(ticker)
        if breakout:
            result['breakout'] = breakout
        
        # Get news sentiment
        news = self.get_news_sentiment(ticker)
        result['news'] = news
        
        # Get risk analysis
        risk = self.analyze_decline_risk(ticker)
        if risk:
            result['risk'] = risk
        
        # Calculate overall recommendation
        breakout_score = breakout.get('breakout_score', 0) if breakout else 0
        risk_score = risk.get('risk_score', 50) if risk else 50
        sentiment_score = news.get('sentiment', {}).get('score', 0) if news else 0
        
        # Net score: breakout potential minus risk, adjusted by sentiment
        net_score = breakout_score - (risk_score * 0.5) + (sentiment_score * 0.2)
        
        if net_score >= 50:
            result['recommendation'] = 'STRONG_BUY'
        elif net_score >= 30:
            result['recommendation'] = 'BUY'
        elif net_score >= 10:
            result['recommendation'] = 'WATCH'
        elif net_score >= -10:
            result['recommendation'] = 'HOLD'
        else:
            result['recommendation'] = 'AVOID'
        
        result['net_score'] = net_score
        
        return result
    
    def hunt(self, max_stocks=50, min_breakout_score=30):
        """
        Main hunting function - find breakout candidates
        """
        print("\n" + "="*70)
        print(" " * 20 + "BREAKOUT HUNTER")
        print("="*70)
        
        # Step 1: Discover stocks
        discoveries = self.discover_small_caps()
        
        # Limit for analysis
        to_analyze = discoveries[:max_stocks]
        
        # Step 2: Analyze each stock
        print(f"\n📊 Analyzing {len(to_analyze)} stocks...")
        
        results = []
        for stock in to_analyze:
            ticker = stock['ticker']
            try:
                analysis = self.full_analysis(ticker)
                if analysis.get('breakout', {}).get('breakout_score', 0) >= min_breakout_score:
                    results.append(analysis)
                    bs = analysis.get('breakout', {}).get('breakout_score', 0)
                    rs = analysis.get('risk', {}).get('risk_score', 0)
                    rec = analysis.get('recommendation', 'N/A')
                    print(f"    ✓ {ticker}: Breakout={bs}, Risk={rs}, Rec={rec}")
            except Exception as e:
                print(f"    ✗ {ticker}: {e}")
            
            time.sleep(0.3)  # Rate limiting
        
        # Step 3: Sort by net score
        results.sort(key=lambda x: x.get('net_score', 0), reverse=True)
        
        # Step 4: Save results
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = self.results_dir / f"hunt_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        # Print summary
        print("\n" + "="*70)
        print(" " * 20 + "TOP BREAKOUT CANDIDATES")
        print("="*70)
        
        for i, result in enumerate(results[:10], 1):
            ticker = result['ticker']
            bs = result.get('breakout', {}).get('breakout_score', 0)
            rs = result.get('risk', {}).get('risk_score', 0)
            rec = result.get('recommendation', 'N/A')
            signals = result.get('breakout', {}).get('signals', [])
            
            print(f"\n{i}. {ticker}")
            print(f"   Breakout Score: {bs}/100 | Risk: {rs}/100 | {rec}")
            for sig in signals[:3]:
                print(f"   • {sig}")
        
        print(f"\n💾 Full results saved to: {filename}")
        
        return results


def main():
    """Run the breakout hunter"""
    hunter = BreakoutHunter()
    
    print("\nOPTIONS:")
    print("1. Hunt for breakouts (scan 50 stocks)")
    print("2. Analyze single stock")
    print("3. Quick discovery only")
    
    choice = input("\nChoice (1-3): ").strip()
    
    if choice == '1':
        hunter.hunt(max_stocks=50)
    elif choice == '2':
        ticker = input("Enter ticker: ").upper().strip()
        result = hunter.full_analysis(ticker)
        print(json.dumps(result, indent=2, default=str))
    elif choice == '3':
        stocks = hunter.discover_small_caps()
        for s in stocks[:20]:
            print(f"  {s['ticker']}: {s.get('source', 'unknown')}")


if __name__ == "__main__":
    main()
