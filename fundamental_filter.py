"""
Fundamental Filter Module
Filters out stocks that don't meet basic financial health criteria
"""

import config


class FundamentalFilter:
    """Applies fundamental analysis filters to remove risky/junk stocks"""
    
    def __init__(self, aggressive_mode=False):
        self.rejection_reasons = {}
        self.aggressive_mode = aggressive_mode  # Relaxed filters for low-price stocks
    
    def passes_filters(self, stock_data):
        """
        Check if stock passes all fundamental filters
        Returns (bool, list of reasons if rejected)
        
        aggressive_mode: Use relaxed thresholds for low-price stocks
        """
        ticker = stock_data['ticker']
        reasons = []
        
        # Filter 1: Market Cap
        if not self._check_market_cap(stock_data):
            reasons.append(f"Market cap too small (< ${config.MIN_MARKET_CAP}M)")
        
        # Filter 2: Stock Price Range
        if not self._check_price_range(stock_data):
            if stock_data['current_price'] < config.MIN_STOCK_PRICE:
                reasons.append(f"Penny stock (< ${config.MIN_STOCK_PRICE})")
            elif config.MAX_STOCK_PRICE and stock_data['current_price'] > config.MAX_STOCK_PRICE:
                reasons.append(f"Price too high (> ${config.MAX_STOCK_PRICE})")
        
        # Filter 3: Volume (Liquidity)
        if not self._check_volume(stock_data):
            reasons.append(f"Low volume (< {config.MIN_AVG_VOLUME:,} avg)")
        
        # Filter 4: Debt Levels - ONLY reject if extreme or missing critical data
        if not self._check_debt(stock_data):
            # Only reject if we explicitly filter on debt (MAX_DEBT_TO_EQUITY is set)
            if config.MAX_DEBT_TO_EQUITY is not None:
                reasons.append(f"Extreme debt (D/E > {config.MAX_DEBT_TO_EQUITY})")
        
        # Filter 5: Liquidity - ONLY reject if extreme or missing critical data
        if not self._check_liquidity(stock_data):
            # Only reject if we explicitly filter on liquidity (MIN_CURRENT_RATIO is set)
            if config.MIN_CURRENT_RATIO is not None:
                reasons.append(f"Critical liquidity issue (Current Ratio < {config.MIN_CURRENT_RATIO})")
        
        # Filter 6: Profitability - OPTIONAL
        if config.REQUIRE_PROFITABLE and not self._check_profitability(stock_data):
            reasons.append("Not profitable (negative earnings)")
        
        # Filter 7: Data Quality - ONLY hard requirement
        if not self._check_data_quality(stock_data):
            reasons.append("Insufficient data available")
        
        # Store rejection reasons
        if reasons:
            self.rejection_reasons[ticker] = reasons
            return False, reasons
        
        return True, []
    
    def _check_market_cap(self, stock_data):
        """
        Check if market cap meets minimum requirement
        RELAXED: Accept missing market cap (will just score lower)
        """
        market_cap = stock_data.get('market_cap')
        
        # ACCEPT if market cap is missing - other data sources might have it
        if market_cap is None:
            return True  # Changed from False to True
        
        # Convert to millions
        market_cap_millions = market_cap / 1_000_000
        
        # Use relaxed threshold in aggressive mode
        min_cap = config.LOW_PRICE_MIN_MARKET_CAP if self.aggressive_mode else config.MIN_MARKET_CAP
        return market_cap_millions >= min_cap
    
    def _check_price_range(self, stock_data):
        """Check if stock price is within acceptable range"""
        price = stock_data.get('current_price')
        
        if price is None:
            return False
        
        # Check minimum
        if price < config.MIN_STOCK_PRICE:
            return False
        
        # Check maximum (if set)
        if config.MAX_STOCK_PRICE and price > config.MAX_STOCK_PRICE:
            return False
        
        return True
    
    def _check_volume(self, stock_data):
        """Check if stock has sufficient trading volume"""
        avg_volume = stock_data.get('avg_volume')
        
        if avg_volume is None:
            return False
        
        # Use relaxed threshold in aggressive mode
        min_vol = config.LOW_PRICE_MIN_VOLUME if self.aggressive_mode else config.MIN_AVG_VOLUME
        return avg_volume >= min_vol
    
    def _check_debt(self, stock_data):
        """Check if debt levels are acceptable (only if config sets limit)"""
        debt_to_equity = stock_data.get('debt_to_equity')
        
        # If no debt data available, allow it (will be flagged in warnings)
        if debt_to_equity is None:
            return True
        
        # If no debt limit configured, allow all
        if config.MAX_DEBT_TO_EQUITY is None:
            return True
        
        # Convert percentage to ratio if needed
        if debt_to_equity > 100:
            debt_to_equity = debt_to_equity / 100
        
        # Only reject if truly extreme
        return debt_to_equity <= config.MAX_DEBT_TO_EQUITY
    
    def _check_liquidity(self, stock_data):
        """Check if company can pay short-term obligations (only if config sets limit)"""
        current_ratio = stock_data.get('current_ratio')
        
        # If no liquidity data available, allow it (will be flagged in warnings)
        if current_ratio is None:
            return True
        
        # If no liquidity limit configured, allow all
        if config.MIN_CURRENT_RATIO is None:
            return True
        
        # Only reject if truly extreme
        return current_ratio >= config.MIN_CURRENT_RATIO
    
    def _check_profitability(self, stock_data):
        """Check if company is profitable"""
        # Check multiple profit indicators
        profit_margin = stock_data.get('profit_margin')
        pe_ratio = stock_data.get('pe_ratio')
        
        # If profit margin is available and positive, it's profitable
        if profit_margin is not None and profit_margin > 0:
            return True
        
        # If P/E ratio is positive, company has earnings
        if pe_ratio is not None and pe_ratio > 0:
            return True
        
        # If we require profitability and can't confirm it, reject
        return False
    
    
    def _check_data_quality(self, stock_data):
        """
        Ensure we have enough data to make a decision
        RELAXED: Accept stocks with ANY useful data from ANY source
        """
        # Must have price data (from any source)
        if stock_data.get('current_price') is None:
            return False
        
        # Historical data is now OPTIONAL (for technical analysis)
        # If we have history, great. If not, we can still evaluate fundamentals.
        # This allows stocks from Finviz/APIs without full history to pass through.
        
        # Should have at least EITHER market cap OR volume (not both required)
        # This is very lenient - as long as we know something about the stock
        has_market_cap = stock_data.get('market_cap') is not None
        has_volume = stock_data.get('avg_volume') is not None or stock_data.get('volume') is not None
        
        if not (has_market_cap or has_volume):
            return False  # Must have at least ONE of these
        
        return True

    
    def get_fundamental_score(self, stock_data):
        """
        Calculate fundamental score (0-100)
        Higher score = better fundamentals
        """
        score = 0
        max_score = 100
        
        # Score component 1: Profitability (30 points)
        profit_margin = stock_data.get('profit_margin')
        if profit_margin is not None:
            if profit_margin > 0.20:  # >20% margin
                score += 30
            elif profit_margin > 0.10:  # >10% margin
                score += 20
            elif profit_margin > 0.05:  # >5% margin
                score += 10
        
        # Score component 2: Growth (25 points)
        revenue_growth = stock_data.get('revenue_growth')
        earnings_growth = stock_data.get('earnings_growth')
        
        if revenue_growth is not None and revenue_growth > 0:
            if revenue_growth > 0.20:  # >20% growth
                score += 15
            elif revenue_growth > 0.10:  # >10% growth
                score += 10
            elif revenue_growth > 0.05:  # >5% growth
                score += 5
        
        if earnings_growth is not None and earnings_growth > 0:
            if earnings_growth > 0.20:  # >20% growth
                score += 10
            elif earnings_growth > 0.10:  # >10% growth
                score += 6
        
        # Score component 3: Valuation (20 points)
        pe_ratio = stock_data.get('pe_ratio')
        if pe_ratio is not None and pe_ratio > 0:
            if pe_ratio < 15:  # Cheap
                score += 20
            elif pe_ratio < 25:  # Reasonable
                score += 15
            elif pe_ratio < 35:  # Fair
                score += 10
            elif pe_ratio < 50:  # Expensive
                score += 5
        
        # Score component 4: Financial Health (25 points)
        debt_to_equity = stock_data.get('debt_to_equity')
        current_ratio = stock_data.get('current_ratio')
        roe = stock_data.get('roe')
        
        # Low debt is good
        if debt_to_equity is not None:
            if debt_to_equity > 100:
                debt_to_equity = debt_to_equity / 100
            
            if debt_to_equity < 0.5:
                score += 10
            elif debt_to_equity < 1.0:
                score += 7
            elif debt_to_equity < 1.5:
                score += 4
        
        # Good liquidity
        if current_ratio is not None:
            if current_ratio > 2.0:
                score += 8
            elif current_ratio > 1.5:
                score += 6
            elif current_ratio > 1.0:
                score += 3
        
        # Strong ROE
        if roe is not None:
            if roe > 0.20:  # >20% ROE
                score += 7
            elif roe > 0.15:  # >15% ROE
                score += 5
            elif roe > 0.10:  # >10% ROE
                score += 3
        
        return min(score, max_score)
    
    def get_filter_summary(self):
        """Get summary of filtering results"""
        return {
            'total_rejected': len(self.rejection_reasons),
            'rejection_reasons': self.rejection_reasons
        }


# Test function
if __name__ == "__main__":
    print("Testing Fundamental Filter...")
    
    # Test with sample data
    good_stock = {
        'ticker': 'AAPL',
        'current_price': 150,
        'market_cap': 2_500_000_000_000,  # 2.5T
        'avg_volume': 50_000_000,
        'debt_to_equity': 1.5,
        'current_ratio': 1.2,
        'profit_margin': 0.25,
        'pe_ratio': 28,
        'revenue_growth': 0.15,
        'earnings_growth': 0.18,
        'roe': 0.30,
        'history': {'dummy': 'data'}
    }
    
    penny_stock = {
        'ticker': 'JUNK',
        'current_price': 0.50,
        'market_cap': 50_000_000,  # 50M (too small)
        'avg_volume': 10_000,  # Low volume
        'history': {'dummy': 'data'}
    }
    
    filter = FundamentalFilter()
    
    # Test good stock
    passed, reasons = filter.passes_filters(good_stock)
    print(f"\nGood Stock (AAPL):")
    print(f"  Passed: {passed}")
    print(f"  Score: {filter.get_fundamental_score(good_stock)}/100")
    
    # Test penny stock
    passed, reasons = filter.passes_filters(penny_stock)
    print(f"\nPenny Stock (JUNK):")
    print(f"  Passed: {passed}")
    if not passed:
        print(f"  Reasons: {reasons}")
