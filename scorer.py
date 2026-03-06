"""
Scorer Module
Combines fundamental, technical, and momentum analysis into final score
"""

import config
from fundamental_filter import FundamentalFilter
from technical_analyzer import TechnicalAnalyzer


class StockScorer:
    """Calculates comprehensive scores for stocks"""
    
    def __init__(self, aggressive_mode=False):
        self.fundamental_filter = FundamentalFilter(aggressive_mode=aggressive_mode)
        self.technical_analyzer = TechnicalAnalyzer()
        self.aggressive_mode = aggressive_mode
    
    def score_stock(self, stock_data):
        """
        Calculate comprehensive score for a stock
        Returns dict with scores, reasons, and recommendation
        
        aggressive_mode: Use relaxed filters for low-price stocks
        """
        ticker = stock_data['ticker']
        
        # First, check if stock passes fundamental filters
        passes_filter, rejection_reasons = self.fundamental_filter.passes_filters(stock_data)
        
        if not passes_filter:
            return {
                'ticker': ticker,
                'passed_filter': False,
                'rejection_reasons': rejection_reasons,
                'total_score': 0
            }
        
        # Calculate component scores
        fundamental_score = self.fundamental_filter.get_fundamental_score(stock_data)
        
        # Perform technical analysis
        technical_analysis = self.technical_analyzer.analyze(stock_data)
        
        if technical_analysis is None:
            return {
                'ticker': ticker,
                'passed_filter': False,
                'rejection_reasons': ['Insufficient price data for technical analysis'],
                'total_score': 0
            }
        
        technical_score = technical_analysis['technical_score']
        momentum_score = self.technical_analyzer.get_momentum_score(technical_analysis)
        volume_score = self._calculate_volume_score(technical_analysis)
        
        # NEW: Calculate supplemental scores
        confidence_score = self._calculate_confidence_score(stock_data)
        insider_score = self._calculate_insider_score(stock_data)
        short_interest_score = self._calculate_short_interest_score(stock_data)
        
        # Calculate weighted total score (now with 7 components)
        total_score = (
            fundamental_score * (config.WEIGHTS['fundamental_score'] / 100) +
            technical_score * (config.WEIGHTS['technical_score'] / 100) +
            momentum_score * (config.WEIGHTS['momentum_score'] / 100) +
            volume_score * (config.WEIGHTS['volume_score'] / 100) +
            confidence_score * (config.WEIGHTS['data_confidence'] / 100) +
            insider_score * (config.WEIGHTS['insider_activity'] / 100) +
            short_interest_score * (config.WEIGHTS['short_interest'] / 100)
        )
        
        # Generate reasons (why this stock is recommended)
        reasons = self._generate_reasons(
            stock_data, 
            technical_analysis, 
            fundamental_score,
            technical_score,
            momentum_score,
            volume_score
        )
        
        # Generate warnings
        warnings = self._generate_warnings(stock_data, technical_analysis)
        
        # Determine rating
        rating = self._get_rating(total_score)
        
        # Estimate potential (rough estimate based on momentum and valuation)
        potential = self._estimate_potential(stock_data, technical_analysis, total_score)
        
        return {
            'ticker': ticker,
            'name': stock_data.get('name', ticker),
            'passed_filter': True,
            'current_price': stock_data['current_price'],
            'market_cap': stock_data.get('market_cap'),
            'sector': stock_data.get('sector', 'Unknown'),
            'industry': stock_data.get('industry', 'Unknown'),
            
            # Scores
            'total_score': round(total_score, 2),
            'fundamental_score': round(fundamental_score, 2),
            'technical_score': round(technical_score, 2),
            'momentum_score': round(momentum_score, 2),
            'volume_score': round(volume_score, 2),
            'data_confidence_score': round(confidence_score, 2),
            'insider_activity_score': round(insider_score, 2),
            'short_interest_score': round(short_interest_score, 2),
            
            # Rating and potential
            'rating': rating,
            'potential_return': potential['estimated_return'],
            'confidence': potential['confidence'],
            'timeframe': potential['timeframe'],
            
            # Analysis details
            'reasons': reasons,
            'warnings': warnings,
            'signals': technical_analysis['signals'],
            'technical_analysis': technical_analysis,
            
            # Key metrics for display
            'key_metrics': {
                'PE_Ratio': stock_data.get('pe_ratio'),
                'Price_to_Book': stock_data.get('price_to_book'),
                'Debt_to_Equity': stock_data.get('debt_to_equity'),
                'ROE': stock_data.get('roe'),
                'Profit_Margin': stock_data.get('profit_margin'),
                'Revenue_Growth': stock_data.get('revenue_growth'),
                'RSI': technical_analysis.get('rsi'),
                'Volume_Ratio': technical_analysis.get('volume_ratio'),
                '1W_Change': technical_analysis.get('price_change_1w'),
                '1M_Change': technical_analysis.get('price_change_1m'),
            }
        }
    
    def _calculate_volume_score(self, technical_analysis):
        """Calculate volume score (0-100)"""
        volume_ratio = technical_analysis.get('volume_ratio', 1.0)
        
        score = 0
        
        if volume_ratio >= 3.0:
            score = 100
        elif volume_ratio >= 2.0:
            score = 85
        elif volume_ratio >= 1.5:
            score = 70
        elif volume_ratio >= 1.2:
            score = 50
        elif volume_ratio >= 1.0:
            score = 30
        else:
            score = 10
        
        return score
    
    def _generate_reasons(self, stock_data, tech_analysis, fund_score, tech_score, mom_score, vol_score):
        """Generate human-readable reasons for recommendation"""
        reasons = []
        
        # Fundamental reasons
        if fund_score >= 70:
            reasons.append(f"Strong fundamentals (score: {fund_score:.0f}/100)")
            
            profit_margin = stock_data.get('profit_margin')
            if profit_margin and profit_margin > 0.15:
                reasons.append(f"High profit margin ({profit_margin*100:.1f}%)")
            
            revenue_growth = stock_data.get('revenue_growth')
            if revenue_growth and revenue_growth > 0.15:
                reasons.append(f"Strong revenue growth ({revenue_growth*100:.1f}% YoY)")
            
            roe = stock_data.get('roe')
            if roe and roe > 0.15:
                reasons.append(f"Excellent ROE ({roe*100:.1f}%)")
        
        # Technical reasons
        if tech_score >= 70:
            reasons.append(f"Bullish technical setup (score: {tech_score:.0f}/100)")
        
        # Momentum reasons
        if mom_score >= 70:
            reasons.append(f"Strong upward momentum (score: {mom_score:.0f}/100)")
            
            price_change_1w = tech_analysis.get('price_change_1w')
            price_change_1m = tech_analysis.get('price_change_1m')
            
            if price_change_1w and price_change_1w > 5:
                reasons.append(f"Up {price_change_1w:.1f}% this week")
            if price_change_1m and price_change_1m > 10:
                reasons.append(f"Up {price_change_1m:.1f}% this month")
        
        # Volume reasons
        if vol_score >= 70:
            volume_ratio = tech_analysis.get('volume_ratio', 1.0)
            reasons.append(f"High trading volume ({volume_ratio:.1f}x average)")
        
        # Add top signals
        bullish_signals = [s for s in tech_analysis.get('signals', []) if s['type'] == 'bullish']
        for signal in bullish_signals[:3]:  # Top 3 bullish signals
            reasons.append(f"{signal['name']}: {signal['description']}")
        
        return reasons
    
    def _generate_warnings(self, stock_data, tech_analysis):
        """
        Generate comprehensive risk warnings to help user assess risk/reward
        Philosophy: Report all risks, let user decide if reward justifies risk
        """
        warnings = []
        price = stock_data.get('current_price', 0)
        
        # LIQUIDITY RISKS
        avg_volume = stock_data.get('avg_volume', 0)
        if avg_volume < getattr(config, 'WARN_VERY_LOW_VOLUME', 10000):
            warnings.append(f"⚠️ EXTREME LOW VOLUME ({avg_volume:,.0f}/day) - Very hard to buy/sell")
        elif avg_volume < getattr(config, 'WARN_LOW_VOLUME', 50000):
            warnings.append(f"⚠️ Low volume ({avg_volume:,.0f}/day) - May be hard to exit")
        
        # PENNY STOCK RISKS
        if price < 1.00:
            warnings.append(f"⚠️ SUB-DOLLAR PENNY STOCK (${price:.2f}) - Extreme volatility/manipulation risk")
        elif price < 5.00:
            warnings.append(f"⚠️ Penny stock (${price:.2f}) - Higher volatility and risk")
        
        # DEBT RISKS
        debt_to_equity = stock_data.get('debt_to_equity')
        if debt_to_equity and debt_to_equity > 100:
            debt_to_equity = debt_to_equity / 100
        
        if debt_to_equity:
            if debt_to_equity > getattr(config, 'WARN_VERY_HIGH_DEBT', 5.0):
                warnings.append(f"🔴 EXTREME DEBT (D/E: {debt_to_equity:.1f}) - High bankruptcy risk")
            elif debt_to_equity > getattr(config, 'WARN_HIGH_DEBT', 2.0):
                warnings.append(f"⚠️ High debt (D/E: {debt_to_equity:.1f}) - Financial stress risk")
        
        # LIQUIDITY/SOLVENCY RISKS
        current_ratio = stock_data.get('current_ratio')
        if current_ratio:
            if current_ratio < getattr(config, 'WARN_VERY_LOW_LIQUIDITY', 0.5):
                warnings.append(f"🔴 CRITICAL LIQUIDITY (Current Ratio: {current_ratio:.2f}) - Can't pay bills")
            elif current_ratio < getattr(config, 'WARN_LOW_LIQUIDITY', 1.0):
                warnings.append(f"⚠️ Low liquidity (Current Ratio: {current_ratio:.2f}) - Cash flow concerns")
        
        # PROFITABILITY RISKS
        profit_margin = stock_data.get('profit_margin')
        if profit_margin is not None and profit_margin < 0:
            warnings.append(f"⚠️ Unprofitable (Margin: {profit_margin*100:.1f}%) - Burning cash")
        
        # VALUATION RISKS
        pe_ratio = stock_data.get('pe_ratio')
        if pe_ratio:
            if pe_ratio > getattr(config, 'WARN_EXTREME_PE', 100):
                warnings.append(f"🔴 EXTREME VALUATION (P/E: {pe_ratio:.0f}) - Bubble risk")
            elif pe_ratio > getattr(config, 'WARN_HIGH_PE', 50):
                warnings.append(f"⚠️ High valuation (P/E: {pe_ratio:.0f}) - Expensive, needs growth")
        
        # TECHNICAL RISKS
        rsi = tech_analysis.get('rsi')
        if rsi:
            if rsi > 80:
                warnings.append(f"🔴 SEVERELY OVERBOUGHT (RSI: {rsi:.0f}) - Likely pullback")
            elif rsi > 75:
                warnings.append(f"⚠️ Overbought (RSI: {rsi:.0f}) - Could pull back")
            elif rsi < 20:
                warnings.append(f"⚠️ Severely oversold (RSI: {rsi:.0f}) - Falling knife or bounce?")
        
        # VOLATILITY RISKS
        volatility = tech_analysis.get('volatility')
        if volatility:
            if volatility > getattr(config, 'WARN_EXTREME_VOLATILITY', 0.10) * 100:
                warnings.append(f"🔴 EXTREME VOLATILITY ({volatility:.0f}%) - Massive daily swings")
            elif volatility > getattr(config, 'WARN_HIGH_VOLATILITY', 0.05) * 100:
                warnings.append(f"⚠️ High volatility ({volatility:.0f}%) - Big daily moves")
        
        # RESISTANCE RISKS
        near_high = tech_analysis.get('near_52w_high', {})
        if near_high.get('near_high') and near_high.get('percent_from_high', 0) > -2:
            warnings.append("⚠️ At 52-week high - May hit resistance")
        
        # DOWNTREND RISKS
        price_changes = tech_analysis.get('price_changes', {})
        month_change = price_changes.get('1_month', 0)
        week_change = price_changes.get('1_week', 0)
        
        if month_change < -0.20:
            warnings.append(f"⚠️ Down {abs(month_change)*100:.0f}% this month - Falling knife risk")
        elif week_change < -0.10:
            warnings.append(f"⚠️ Down {abs(week_change)*100:.0f}% this week - Negative momentum")
        
        # MARKET CAP RISKS
        market_cap = stock_data.get('market_cap')
        if market_cap:
            if market_cap < 50_000_000:
                warnings.append(f"🔴 NANO-CAP (${market_cap/1e6:.0f}M) - Extreme risk, possible manipulation")
            elif market_cap < 300_000_000:
                warnings.append(f"⚠️ Micro-cap (${market_cap/1e6:.0f}M) - High risk, low liquidity")
        
        # BEARISH SIGNALS
        bearish_signals = [s for s in tech_analysis.get('signals', []) if s['type'] == 'bearish']
        if bearish_signals:
            for signal in bearish_signals[:2]:  # Top 2 bearish signals
                warnings.append(f"⚠️ {signal['name']}")
        
        return warnings
    
    def _get_rating(self, score):
        """Convert score to rating"""
        if score >= config.EXCELLENT_THRESHOLD:
            return "EXCELLENT"
        elif score >= config.GOOD_THRESHOLD:
            return "GOOD"
        elif score >= config.FAIR_THRESHOLD:
            return "FAIR"
        else:
            return "POOR"
    
    def _estimate_potential(self, stock_data, tech_analysis, total_score):
        """
        Estimate potential return and confidence
        This is a rough estimate based on various factors
        NOT A GUARANTEE - just an educated guess
        """
        
        # Base potential on score
        if total_score >= 80:
            base_return = 25  # 25% potential
            base_confidence = 70  # 70% confidence
        elif total_score >= 70:
            base_return = 20
            base_confidence = 65
        elif total_score >= 60:
            base_return = 15
            base_confidence = 55
        else:
            base_return = 10
            base_confidence = 45
        
        # Adjust based on momentum
        momentum_score = self.technical_analyzer.get_momentum_score(tech_analysis)
        if momentum_score >= 80:
            base_return += 10
            base_confidence += 5
        elif momentum_score >= 60:
            base_return += 5
        
        # Adjust based on growth
        revenue_growth = stock_data.get('revenue_growth', 0)
        if revenue_growth and revenue_growth > 0.25:  # >25% growth
            base_return += 15
            base_confidence += 5
        elif revenue_growth and revenue_growth > 0.15:  # >15% growth
            base_return += 10
        
        # Adjust based on valuation
        pe_ratio = stock_data.get('pe_ratio')
        if pe_ratio and pe_ratio < 15:  # Undervalued
            base_return += 10
            base_confidence += 5
        elif pe_ratio and pe_ratio > 40:  # Overvalued
            base_return -= 5
            base_confidence -= 10
        
        # Cap values
        estimated_return = min(base_return, 100)  # Max 100%
        confidence = max(min(base_confidence, 85), 30)  # Between 30-85%
        
        # Timeframe based on momentum
        if momentum_score >= 75:
            timeframe = "1-3 weeks"
        elif momentum_score >= 60:
            timeframe = "2-4 weeks"
        else:
            timeframe = "3-6 weeks"
        
        return {
            'estimated_return': f"{estimated_return:.0f}%",
            'confidence': f"{confidence:.0f}%",
            'timeframe': timeframe
        }
    
    def _calculate_confidence_score(self, stock_data):
        """
        Calculate data confidence score (0-100) based on cross-validation
        
        Args:
            stock_data: Stock data dict with confidence information
        
        Returns:
            score 0-100 (higher = more confident in data quality)
        """
        # Get confidence data from stock_data (added by data_fetcher)
        confidence_data = stock_data.get('confidence', {})
        
        # Overall confidence already calculated by ConfidenceScorer
        overall_confidence = confidence_data.get('overall_confidence', 60)
        
        # Convert to 0-100 scale (already on that scale)
        score = overall_confidence
        
        # Apply minimum confidence threshold
        if overall_confidence < config.MIN_CONFIDENCE_SCORE:
            # Heavily penalize low-confidence data
            score = score * 0.5
        
        return min(100, max(0, score))
    
    def _calculate_insider_score(self, stock_data):
        """
        Calculate insider activity score (0-100)
        
        Args:
            stock_data: Stock data dict with insider activity information
        
        Returns:
            score 0-100 (higher = bullish insider activity)
        """
        # Get insider data (added by data_fetcher)
        insider_data = stock_data.get('insider_activity', {})
        
        if not insider_data:
            return 50  # Neutral if no data
        
        # Insider score already calculated (0-100 scale)
        # 50 = neutral, >50 = bullish, <50 = bearish
        insider_score = insider_data.get('score', 50)
        
        return min(100, max(0, insider_score))
    
    def _calculate_short_interest_score(self, stock_data):
        """
        Calculate short interest score (0-100)
        Accounts for both short squeeze potential and justified bearishness
        
        Args:
            stock_data: Stock data dict with short interest information
        
        Returns:
            score 0-100 (higher = short squeeze potential with strong fundamentals)
        """
        # Get short interest data (added by data_fetcher)
        short_data = stock_data.get('short_interest', {})
        
        if not short_data:
            return 50  # Neutral if no data
        
        # Squeeze score already calculated (0-100 scale)
        squeeze_score = short_data.get('squeeze_score', 0)
        
        # Short interest percentage
        short_percent = short_data.get('short_percent', 0)
        
        # If short interest is very low, return neutral
        if short_percent < 3:
            return 50  # Low short interest = neutral
        
        # Return the squeeze score (already accounts for fundamentals)
        return min(100, max(0, squeeze_score))
    
    def rank_stocks(self, scored_stocks):
        """
        Sort stocks by total score (highest first)
        Filter by minimum score
        Returns ALL qualified stocks (not just top N)
        """
        # Filter out stocks that didn't pass or have low scores
        qualified = [
            s for s in scored_stocks 
            if s['passed_filter'] and s['total_score'] >= config.MIN_SCORE_FOR_REPORT
        ]
        
        # Sort by total score (descending)
        ranked = sorted(qualified, key=lambda x: x['total_score'], reverse=True)
        
        # Return ALL qualified stocks (sorted by score)
        # The report generator will handle showing top N in summary
        return ranked


# Test function
if __name__ == "__main__":
    print("Testing Stock Scorer...")
    
    # This would normally come from data_fetcher
    # Creating minimal test data
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    
    dates = pd.date_range(end=datetime.now(), periods=100, freq='D')
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(100) * 2 + 0.3)
    
    hist = pd.DataFrame({
        'Close': prices,
        'Volume': np.random.randint(1_000_000, 3_000_000, 100)
    }, index=dates)
    
    test_stock = {
        'ticker': 'TEST',
        'name': 'Test Company Inc.',
        'sector': 'Technology',
        'industry': 'Software',
        'current_price': prices[-1],
        'market_cap': 5_000_000_000,
        'volume': 2_000_000,
        'avg_volume': 1_500_000,
        'pe_ratio': 25,
        'price_to_book': 3.5,
        'debt_to_equity': 0.8,
        'current_ratio': 1.5,
        'profit_margin': 0.20,
        'revenue_growth': 0.18,
        'roe': 0.22,
        'history': hist
    }
    
    scorer = StockScorer()
    result = scorer.score_stock(test_stock)
    
    if result['passed_filter']:
        print(f"\nStock: {result['name']} ({result['ticker']})")
        print(f"Overall Score: {result['total_score']:.1f}/100")
        print(f"Rating: {result['rating']}")
        print(f"Potential: {result['potential_return']} in {result['timeframe']}")
        print(f"Confidence: {result['confidence']}")
        print(f"\nComponent Scores:")
        print(f"  Fundamental: {result['fundamental_score']:.1f}/100")
        print(f"  Technical: {result['technical_score']:.1f}/100")
        print(f"  Momentum: {result['momentum_score']:.1f}/100")
        print(f"  Volume: {result['volume_score']:.1f}/100")
        print(f"\nTop Reasons:")
        for reason in result['reasons'][:5]:
            print(f"  ✓ {reason}")
        if result['warnings']:
            print(f"\nWarnings:")
            for warning in result['warnings']:
                print(f"  ⚠ {warning}")
    else:
        print(f"\nStock rejected: {result['rejection_reasons']}")
