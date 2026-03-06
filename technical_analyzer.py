"""
Technical Analysis Module
Analyzes price patterns, momentum, and generates technical signals
"""

import pandas as pd
import numpy as np
import config


class TechnicalAnalyzer:
    """Performs technical analysis on stock price data"""
    
    def __init__(self):
        self.signals = {}
    
    def analyze(self, stock_data):
        """
        Perform complete technical analysis
        Returns dict with technical indicators and signals
        RELAXED: Accept as little as 30 days of history
        """
        ticker = stock_data['ticker']
        hist = stock_data.get('history')
        
        # RELAXED: Accept 30+ days instead of 50+ days
        if hist is None or hist.empty or len(hist) < 30:
            return None
        
        # Calculate all technical indicators
        analysis = {
            'ticker': ticker,
            'current_price': stock_data['current_price'],
            
            # Moving Averages (adjust periods based on available data)
            'sma_20': self._calculate_sma(hist, min(config.MA_SHORT, len(hist))),
            'sma_50': self._calculate_sma(hist, min(config.MA_MEDIUM, len(hist))) if len(hist) >= 50 else None,
            'sma_200': self._calculate_sma(hist, min(config.MA_LONG, len(hist))) if len(hist) >= 200 else None,
            
            # RSI
            'rsi': self._calculate_rsi(hist),
            
            # MACD
            'macd': self._calculate_macd(hist),
            
            # Volume analysis
            'volume_ratio': self._calculate_volume_ratio(stock_data),
            
            # Price momentum (adjust periods based on available data)
            'price_change_1w': self._calculate_price_change(hist, min(5, len(hist))),
            'price_change_1m': self._calculate_price_change(hist, min(20, len(hist))),
            'price_change_3m': self._calculate_price_change(hist, min(60, len(hist))) if len(hist) >= 60 else None,
            
            # Volatility
            'volatility': self._calculate_volatility(hist),
            
            # Support/Resistance
            'near_52w_high': self._check_near_high(hist),
            'near_52w_low': self._check_near_low(hist),
        }
        
        # Generate signals
        analysis['signals'] = self._generate_signals(analysis, hist)
        
        # Calculate technical score
        analysis['technical_score'] = self._calculate_technical_score(analysis)
        
        return analysis
    
    def _calculate_sma(self, hist, period):
        """Calculate Simple Moving Average"""
        if len(hist) < period:
            return None
        
        sma = hist['Close'].rolling(window=period).mean().iloc[-1]
        return round(sma, 2)
    
    def _calculate_rsi(self, hist, period=14):
        """Calculate Relative Strength Index"""
        if len(hist) < period + 1:
            return None
        
        # Calculate price changes
        delta = hist['Close'].diff()
        
        # Separate gains and losses
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        # Calculate RS and RSI
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return round(rsi.iloc[-1], 2)
    
    def _calculate_macd(self, hist):
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(hist) < 26:
            return None
        
        # Calculate EMAs
        ema_12 = hist['Close'].ewm(span=12, adjust=False).mean()
        ema_26 = hist['Close'].ewm(span=26, adjust=False).mean()
        
        # MACD line
        macd_line = ema_12 - ema_26
        
        # Signal line
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        
        # MACD histogram
        histogram = macd_line - signal_line
        
        return {
            'macd_line': round(macd_line.iloc[-1], 2),
            'signal_line': round(signal_line.iloc[-1], 2),
            'histogram': round(histogram.iloc[-1], 2),
            'bullish': histogram.iloc[-1] > 0
        }
    
    def _calculate_volume_ratio(self, stock_data):
        """Calculate current volume vs average volume"""
        current_volume = stock_data.get('volume', 0)
        avg_volume = stock_data.get('avg_volume', 1)
        
        if avg_volume == 0:
            return 1.0
        
        return round(current_volume / avg_volume, 2)
    
    def _calculate_price_change(self, hist, days):
        """Calculate percentage price change over period"""
        if len(hist) < days + 1:
            return None
        
        current_price = hist['Close'].iloc[-1]
        past_price = hist['Close'].iloc[-(days + 1)]
        
        change_pct = ((current_price - past_price) / past_price) * 100
        return round(change_pct, 2)
    
    def _calculate_volatility(self, hist, period=20):
        """Calculate price volatility (standard deviation)"""
        if len(hist) < period:
            return None
        
        returns = hist['Close'].pct_change()
        volatility = returns.rolling(window=period).std().iloc[-1] * np.sqrt(252)  # Annualized
        
        return round(volatility * 100, 2)  # As percentage
    
    def _check_near_high(self, hist):
        """Check if price is near 52-week high"""
        if len(hist) < 252:
            period = len(hist)
        else:
            period = 252
        
        current_price = hist['Close'].iloc[-1]
        high_52w = hist['Close'].iloc[-period:].max()
        
        percent_from_high = ((current_price - high_52w) / high_52w) * 100
        
        return {
            'high': round(high_52w, 2),
            'percent_from_high': round(percent_from_high, 2),
            'near_high': percent_from_high > -5  # Within 5% of high
        }
    
    def _check_near_low(self, hist):
        """Check if price is near 52-week low"""
        if len(hist) < 252:
            period = len(hist)
        else:
            period = 252
        
        current_price = hist['Close'].iloc[-1]
        low_52w = hist['Close'].iloc[-period:].min()
        
        percent_from_low = ((current_price - low_52w) / low_52w) * 100
        
        return {
            'low': round(low_52w, 2),
            'percent_from_low': round(percent_from_low, 2),
            'near_low': percent_from_low < 5  # Within 5% of low
        }
    
    def _generate_signals(self, analysis, hist):
        """Generate buy/sell signals based on technical indicators"""
        signals = []
        current_price = analysis['current_price']
        
        # Signal 1: Golden Cross (bullish)
        if analysis['sma_50'] and analysis['sma_200']:
            if analysis['sma_50'] > analysis['sma_200']:
                signals.append({
                    'type': 'bullish',
                    'name': 'Golden Cross',
                    'description': '50-day MA above 200-day MA (long-term uptrend)'
                })
        
        # Signal 2: Death Cross (bearish)
        if analysis['sma_50'] and analysis['sma_200']:
            if analysis['sma_50'] < analysis['sma_200']:
                signals.append({
                    'type': 'bearish',
                    'name': 'Death Cross',
                    'description': '50-day MA below 200-day MA (long-term downtrend)'
                })
        
        # Signal 3: Price above moving averages (bullish)
        above_mas = []
        if analysis['sma_20'] and current_price > analysis['sma_20']:
            above_mas.append('20-day')
        if analysis['sma_50'] and current_price > analysis['sma_50']:
            above_mas.append('50-day')
        if analysis['sma_200'] and current_price > analysis['sma_200']:
            above_mas.append('200-day')
        
        if len(above_mas) >= 2:
            signals.append({
                'type': 'bullish',
                'name': 'Above Moving Averages',
                'description': f'Price above {", ".join(above_mas)} MAs'
            })
        
        # Signal 4: RSI signals
        if analysis['rsi']:
            if config.RSI_MIN <= analysis['rsi'] <= config.RSI_MAX:
                signals.append({
                    'type': 'bullish',
                    'name': 'RSI in Sweet Spot',
                    'description': f'RSI at {analysis["rsi"]} (healthy momentum, not overbought)'
                })
            elif analysis['rsi'] < 30:
                signals.append({
                    'type': 'neutral',
                    'name': 'RSI Oversold',
                    'description': f'RSI at {analysis["rsi"]} (oversold, potential bounce)'
                })
            elif analysis['rsi'] > 75:
                signals.append({
                    'type': 'bearish',
                    'name': 'RSI Overbought',
                    'description': f'RSI at {analysis["rsi"]} (overbought, potential pullback)'
                })
        
        # Signal 5: MACD signals
        if analysis['macd']:
            if analysis['macd']['bullish']:
                signals.append({
                    'type': 'bullish',
                    'name': 'MACD Bullish',
                    'description': 'MACD above signal line (upward momentum)'
                })
            else:
                signals.append({
                    'type': 'bearish',
                    'name': 'MACD Bearish',
                    'description': 'MACD below signal line (downward momentum)'
                })
        
        # Signal 6: Volume surge
        if analysis['volume_ratio'] >= config.VOLUME_SURGE_MULTIPLIER:
            signals.append({
                'type': 'bullish',
                'name': 'Volume Surge',
                'description': f'Volume {analysis["volume_ratio"]:.1f}x average (strong interest)'
            })
        
        # Signal 7: Strong momentum
        if analysis['price_change_1w'] and analysis['price_change_1m']:
            if analysis['price_change_1w'] > 5 and analysis['price_change_1m'] > 10:
                signals.append({
                    'type': 'bullish',
                    'name': 'Strong Momentum',
                    'description': f'+{analysis["price_change_1w"]:.1f}% (1W), +{analysis["price_change_1m"]:.1f}% (1M)'
                })
        
        # Signal 8: Near 52-week high (breakout potential)
        if analysis['near_52w_high']['near_high']:
            signals.append({
                'type': 'bullish',
                'name': 'Near 52-Week High',
                'description': f'Within {abs(analysis["near_52w_high"]["percent_from_high"]):.1f}% of 52W high (strength)'
            })
        
        # Signal 9: Breakout from consolidation
        if len(hist) >= 20:
            recent_range = hist['Close'].iloc[-20:].max() - hist['Close'].iloc[-20:].min()
            current_price = hist['Close'].iloc[-1]
            recent_high = hist['Close'].iloc[-20:].max()
            
            if current_price >= recent_high * 0.98 and recent_range / current_price < 0.05:
                signals.append({
                    'type': 'bullish',
                    'name': 'Breakout Pattern',
                    'description': 'Breaking out from tight consolidation'
                })
        
        return signals
    
    def _calculate_technical_score(self, analysis):
        """Calculate overall technical score (0-100)"""
        score = 0
        
        # Score component 1: Moving Average alignment (30 points)
        if analysis['sma_50'] and analysis['sma_200']:
            if analysis['sma_50'] > analysis['sma_200']:  # Golden cross
                score += 15
        
        current_price = analysis['current_price']
        if analysis['sma_20'] and current_price > analysis['sma_20']:
            score += 5
        if analysis['sma_50'] and current_price > analysis['sma_50']:
            score += 5
        if analysis['sma_200'] and current_price > analysis['sma_200']:
            score += 5
        
        # Score component 2: RSI (25 points)
        if analysis['rsi']:
            if 40 <= analysis['rsi'] <= 70:  # Sweet spot
                score += 25
            elif 30 <= analysis['rsi'] < 40:  # Oversold but recovering
                score += 20
            elif 70 < analysis['rsi'] <= 75:  # Strong but not extreme
                score += 15
            elif analysis['rsi'] < 30:  # Very oversold
                score += 10
        
        # Score component 3: MACD (15 points)
        if analysis['macd'] and analysis['macd']['bullish']:
            score += 15
        
        # Score component 4: Momentum (20 points)
        if analysis['price_change_1w'] and analysis['price_change_1w'] > 0:
            score += 5
        if analysis['price_change_1m'] and analysis['price_change_1m'] > 5:
            score += 10
        if analysis['price_change_3m'] and analysis['price_change_3m'] > 10:
            score += 5
        
        # Score component 5: Volume (10 points)
        if analysis['volume_ratio'] >= config.VOLUME_SURGE_MULTIPLIER:
            score += 10
        elif analysis['volume_ratio'] >= 1.0:
            score += 5
        
        return min(score, 100)
    
    def get_momentum_score(self, analysis):
        """Calculate momentum score (0-100)"""
        score = 0
        
        # Recent price action (50 points)
        if analysis.get('price_change_1w'):
            week_change = analysis['price_change_1w']
            if week_change > 10:
                score += 30
            elif week_change > 5:
                score += 20
            elif week_change > 2:
                score += 10
            elif week_change > 0:
                score += 5
        
        if analysis.get('price_change_1m'):
            month_change = analysis['price_change_1m']
            if month_change > 20:
                score += 20
            elif month_change > 10:
                score += 15
            elif month_change > 5:
                score += 10
            elif month_change > 0:
                score += 5
        
        # Volume confirmation (30 points)
        if analysis.get('volume_ratio'):
            vol_ratio = analysis['volume_ratio']
            if vol_ratio >= 2.0:
                score += 30
            elif vol_ratio >= 1.5:
                score += 20
            elif vol_ratio >= 1.2:
                score += 15
            elif vol_ratio >= 1.0:
                score += 10
        
        # Trend strength (20 points)
        if analysis.get('near_52w_high', {}).get('near_high'):
            score += 20
        elif analysis.get('near_52w_high', {}).get('percent_from_high', -100) > -10:
            score += 10
        
        return min(score, 100)


# Test function
if __name__ == "__main__":
    print("Testing Technical Analyzer...")
    
    # Create sample historical data
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    
    # Generate 6 months of sample price data
    dates = pd.date_range(end=datetime.now(), periods=120, freq='D')
    np.random.seed(42)
    
    # Simulate uptrending stock
    prices = 100 + np.cumsum(np.random.randn(120) * 2 + 0.5)
    volumes = np.random.randint(1_000_000, 5_000_000, 120)
    
    hist = pd.DataFrame({
        'Close': prices,
        'Volume': volumes
    }, index=dates)
    
    stock_data = {
        'ticker': 'TEST',
        'current_price': prices[-1],
        'volume': volumes[-1],
        'avg_volume': volumes.mean(),
        'history': hist
    }
    
    analyzer = TechnicalAnalyzer()
    analysis = analyzer.analyze(stock_data)
    
    if analysis:
        print(f"\nTechnical Analysis for {analysis['ticker']}:")
        print(f"  Current Price: ${analysis['current_price']:.2f}")
        print(f"  RSI: {analysis['rsi']}")
        print(f"  20-day SMA: ${analysis['sma_20']:.2f}")
        print(f"  50-day SMA: ${analysis['sma_50']:.2f}")
        print(f"  Technical Score: {analysis['technical_score']}/100")
        print(f"  Momentum Score: {analyzer.get_momentum_score(analysis)}/100")
        print(f"\n  Signals ({len(analysis['signals'])}):")
        for signal in analysis['signals']:
            print(f"    [{signal['type'].upper()}] {signal['name']}: {signal['description']}")
