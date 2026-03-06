"""
Price Validator
Cross-validates stock prices across multiple data sources
Helps identify stale data, pricing errors, and data quality issues
"""

from typing import Dict, List, Optional, Tuple


class PriceValidator:
    """Validates stock prices across multiple sources"""
    
    def __init__(self, yahoo_fetcher, alpha_vantage_api=None, iex_api=None, fmp_api=None):
        """
        Initialize validator with data sources
        
        Args:
            yahoo_fetcher: YahooFinanceAPI instance (primary source)
            alpha_vantage_api: AlphaVantageAPI instance (optional)
            iex_api: IEXCloudAPI instance (optional)
            fmp_api: FinancialModelingPrepAPI instance (optional)
        """
        self.yahoo = yahoo_fetcher
        self.alpha_vantage = alpha_vantage_api
        self.iex = iex_api
        self.fmp = fmp_api
    
    def validate_price(self, ticker: str) -> Dict:
        """
        Cross-validate price across all available sources
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            dict with validation results:
            {
                'prices': {'yahoo': 150.25, 'iex': 150.30, 'fmp': 150.28},
                'consensus_price': 150.28,
                'variance': 0.03,
                'variance_percent': 0.02,
                'confidence': 95,
                'sources_count': 3,
                'is_valid': True,
                'warnings': []
            }
        """
        prices = {}
        warnings = []
        
        # Get price from Yahoo (primary)
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'currentPrice' in yahoo_data:
                prices['yahoo'] = yahoo_data['currentPrice']
        except Exception as e:
            warnings.append(f"Yahoo price unavailable: {str(e)}")
        
        # Get price from Alpha Vantage if available
        if self.alpha_vantage:
            try:
                av_price = self.alpha_vantage.get_price(ticker)
                if av_price:
                    prices['alpha_vantage'] = av_price
            except Exception as e:
                warnings.append(f"Alpha Vantage price unavailable: {str(e)}")
        
        # Get price from IEX if available
        if self.iex:
            try:
                iex_price = self.iex.get_price(ticker)
                if iex_price:
                    prices['iex'] = iex_price
            except Exception as e:
                warnings.append(f"IEX price unavailable: {str(e)}")
        
        # Get price from FMP if available
        if self.fmp:
            try:
                fmp_quote = self.fmp.get_quote(ticker)
                if fmp_quote and 'price' in fmp_quote:
                    prices['fmp'] = fmp_quote['price']
            except Exception as e:
                warnings.append(f"FMP price unavailable: {str(e)}")
        
        # Calculate consensus and confidence
        if not prices:
            return self._empty_validation()
        
        price_values = list(prices.values())
        consensus_price = sum(price_values) / len(price_values)
        
        # Calculate variance
        if len(price_values) > 1:
            variance = max(price_values) - min(price_values)
            variance_percent = (variance / consensus_price) * 100
        else:
            variance = 0
            variance_percent = 0
        
        # Calculate confidence score (0-100)
        confidence = self._calculate_price_confidence(
            len(prices), 
            variance_percent
        )
        
        # Determine if validation passed
        is_valid = confidence >= 50  # At least 50% confidence
        
        if variance_percent > 5:
            warnings.append(f"High price variance: {variance_percent:.2f}%")
        
        return {
            'prices': prices,
            'consensus_price': consensus_price,
            'variance': variance,
            'variance_percent': variance_percent,
            'confidence': confidence,
            'sources_count': len(prices),
            'is_valid': is_valid,
            'warnings': warnings
        }
    
    def _calculate_price_confidence(self, source_count: int, variance_percent: float) -> int:
        """
        Calculate price confidence score
        
        Args:
            source_count: Number of sources providing price
            variance_percent: Percentage variance between prices
        
        Returns:
            confidence score 0-100
        """
        # Base score from number of sources
        if source_count >= 3:
            score = 100
        elif source_count == 2:
            score = 80
        else:
            score = 60  # Single source
        
        # Reduce score based on variance
        if variance_percent > 10:
            score -= 40  # Very high variance
        elif variance_percent > 5:
            score -= 25  # High variance
        elif variance_percent > 2:
            score -= 15  # Moderate variance
        elif variance_percent > 1:
            score -= 5   # Low variance
        
        return max(0, min(100, score))
    
    def validate_volume(self, ticker: str) -> Dict:
        """
        Cross-validate trading volume across sources
        
        Args:
            ticker: Stock ticker symbol
        
        Returns:
            dict with volume validation results
        """
        volumes = {}
        warnings = []
        
        # Get volume from Yahoo
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'volume' in yahoo_data:
                volumes['yahoo'] = yahoo_data['volume']
        except Exception as e:
            warnings.append(f"Yahoo volume unavailable: {str(e)}")
        
        # Get volume from IEX if available
        if self.iex:
            try:
                iex_quote = self.iex.get_quote(ticker)
                if iex_quote and 'latestVolume' in iex_quote:
                    volumes['iex'] = iex_quote['latestVolume']
            except Exception as e:
                warnings.append(f"IEX volume unavailable: {str(e)}")
        
        # Get volume from FMP if available
        if self.fmp:
            try:
                fmp_quote = self.fmp.get_quote(ticker)
                if fmp_quote and 'volume' in fmp_quote:
                    volumes['fmp'] = fmp_quote['volume']
            except Exception as e:
                warnings.append(f"FMP volume unavailable: {str(e)}")
        
        # Calculate consensus
        if not volumes:
            return {'volumes': {}, 'consensus_volume': 0, 'confidence': 0, 'is_valid': False}
        
        volume_values = list(volumes.values())
        consensus_volume = sum(volume_values) / len(volume_values)
        
        # Volume can vary more than price (different update times)
        if len(volume_values) > 1:
            variance_percent = ((max(volume_values) - min(volume_values)) / consensus_volume) * 100
        else:
            variance_percent = 0
        
        confidence = self._calculate_volume_confidence(len(volumes), variance_percent)
        
        return {
            'volumes': volumes,
            'consensus_volume': int(consensus_volume),
            'variance_percent': variance_percent,
            'confidence': confidence,
            'sources_count': len(volumes),
            'is_valid': confidence >= 40,  # Lower bar for volume
            'warnings': warnings
        }
    
    def _calculate_volume_confidence(self, source_count: int, variance_percent: float) -> int:
        """Calculate volume confidence (more lenient than price)"""
        if source_count >= 3:
            score = 100
        elif source_count == 2:
            score = 75
        else:
            score = 50
        
        # Volume can vary more legitimately
        if variance_percent > 50:
            score -= 30
        elif variance_percent > 25:
            score -= 15
        elif variance_percent > 10:
            score -= 5
        
        return max(0, min(100, score))
    
    def _empty_validation(self) -> Dict:
        """Return empty validation result"""
        return {
            'prices': {},
            'consensus_price': 0,
            'variance': 0,
            'variance_percent': 0,
            'confidence': 0,
            'sources_count': 0,
            'is_valid': False,
            'warnings': ['No price data available']
        }


# Test function
if __name__ == "__main__":
    print("Price Validator module loaded successfully")
    print("This module cross-validates prices across Yahoo, IEX, and FMP")
    print()
    print("Example usage:")
    print("  validator = PriceValidator(yahoo_api, iex_api, fmp_api)")
    print("  result = validator.validate_price('AAPL')")
    print("  print(f'Consensus price: ${result['consensus_price']:.2f}')")
    print("  print(f'Confidence: {result['confidence']}%')")
