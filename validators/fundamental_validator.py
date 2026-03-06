"""
Fundamental Validator
Cross-validates fundamental metrics (P/E, ROE, margins, etc.) across sources
Identifies data inconsistencies and calculates confidence scores
"""

from typing import Dict, Optional


class FundamentalValidator:
    """Validates fundamental data across multiple sources"""
    
    def __init__(self, yahoo_fetcher, alpha_vantage_api=None, fmp_api=None):
        """
        Initialize validator
        
        Args:
            yahoo_fetcher: YahooFinanceAPI instance (primary)
            alpha_vantage_api: AlphaVantageAPI instance (optional)
            fmp_api: FinancialModelingPrepAPI instance (optional)
        """
        self.yahoo = yahoo_fetcher
        self.alpha_vantage = alpha_vantage_api
        self.fmp = fmp_api
    
    def validate_fundamentals(self, ticker: str) -> Dict:
        """
        Cross-validate fundamental metrics
        
        Returns comprehensive validation with confidence scores
        """
        result = {
            'pe_ratio': self._validate_pe_ratio(ticker),
            'market_cap': self._validate_market_cap(ticker),
            'revenue_growth': self._validate_revenue_growth(ticker),
            'profit_margin': self._validate_profit_margin(ticker),
            'roe': self._validate_roe(ticker),
            'debt_to_equity': self._validate_debt_to_equity(ticker),
            'overall_confidence': 0,
            'sources_available': []
        }
        
        # Track which sources are available
        if self.yahoo:
            result['sources_available'].append('yahoo')
        if self.fmp:
            result['sources_available'].append('fmp')
        
        # Calculate overall confidence
        confidences = []
        for key, value in result.items():
            if isinstance(value, dict) and 'confidence' in value:
                confidences.append(value['confidence'])
        
        if confidences:
            result['overall_confidence'] = sum(confidences) / len(confidences)
        
        return result
    
    def _validate_pe_ratio(self, ticker: str) -> Dict:
        """Validate P/E ratio across sources"""
        values = {}
        
        # Get from Yahoo
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'trailingPE' in yahoo_data:
                values['yahoo'] = yahoo_data['trailingPE']
        except:
            pass
        
        # Get from Alpha Vantage
        if self.alpha_vantage:
            try:
                av_overview = self.alpha_vantage.get_company_overview(ticker)
                if av_overview and av_overview.get('pe_ratio'):
                    values['alpha_vantage'] = av_overview['pe_ratio']
            except:
                pass
        
        # Get from FMP
        if self.fmp:
            try:
                fmp_metrics = self.fmp.get_key_metrics(ticker)
                if fmp_metrics and 'peRatio' in fmp_metrics:
                    values['fmp'] = fmp_metrics['peRatio']
            except:
                pass
        
        return self._calculate_metric_consensus(values, 'P/E Ratio', tolerance=10)
    
    def _validate_market_cap(self, ticker: str) -> Dict:
        """Validate market cap across sources"""
        values = {}
        
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'marketCap' in yahoo_data:
                values['yahoo'] = yahoo_data['marketCap']
        except:
            pass
        
        if self.fmp:
            try:
                fmp_quote = self.fmp.get_quote(ticker)
                if fmp_quote and 'marketCap' in fmp_quote:
                    values['fmp'] = fmp_quote['marketCap']
            except:
                pass
        
        return self._calculate_metric_consensus(values, 'Market Cap', tolerance=5)
    
    def _validate_revenue_growth(self, ticker: str) -> Dict:
        """Validate revenue growth across sources"""
        values = {}
        
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'revenueGrowth' in yahoo_data:
                values['yahoo'] = yahoo_data['revenueGrowth'] * 100  # Convert to percent
        except:
            pass
        
        if self.fmp:
            try:
                fmp_metrics = self.fmp.get_key_metrics(ticker)
                if fmp_metrics and 'revenueGrowth' in fmp_metrics:
                    values['fmp'] = fmp_metrics['revenueGrowth']
            except:
                pass
        
        return self._calculate_metric_consensus(values, 'Revenue Growth', tolerance=15)
    
    def _validate_profit_margin(self, ticker: str) -> Dict:
        """Validate profit margin across sources"""
        values = {}
        
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'profitMargins' in yahoo_data:
                values['yahoo'] = yahoo_data['profitMargins'] * 100
        except:
            pass
        
        if self.fmp:
            try:
                fmp_ratios = self.fmp.get_financial_ratios(ticker)
                if fmp_ratios and 'netProfitMargin' in fmp_ratios:
                    values['fmp'] = fmp_ratios['netProfitMargin']
            except:
                pass
        
        return self._calculate_metric_consensus(values, 'Profit Margin', tolerance=10)
    
    def _validate_roe(self, ticker: str) -> Dict:
        """Validate Return on Equity across sources"""
        values = {}
        
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'returnOnEquity' in yahoo_data:
                values['yahoo'] = yahoo_data['returnOnEquity'] * 100
        except:
            pass
        
        if self.fmp:
            try:
                fmp_ratios = self.fmp.get_financial_ratios(ticker)
                if fmp_ratios and 'returnOnEquity' in fmp_ratios:
                    values['fmp'] = fmp_ratios['returnOnEquity']
            except:
                pass
        
        return self._calculate_metric_consensus(values, 'ROE', tolerance=15)
    
    def _validate_debt_to_equity(self, ticker: str) -> Dict:
        """Validate debt-to-equity ratio across sources"""
        values = {}
        
        try:
            yahoo_data = self.yahoo.get_stock_data(ticker)
            if yahoo_data and 'debtToEquity' in yahoo_data:
                values['yahoo'] = yahoo_data['debtToEquity']
        except:
            pass
        
        if self.fmp:
            try:
                fmp_ratios = self.fmp.get_financial_ratios(ticker)
                if fmp_ratios and 'debtEquityRatio' in fmp_ratios:
                    values['fmp'] = fmp_ratios['debtEquityRatio']
            except:
                pass
        
        return self._calculate_metric_consensus(values, 'Debt/Equity', tolerance=20)
    
    def _calculate_metric_consensus(self, values: Dict, metric_name: str, tolerance: float = 10) -> Dict:
        """
        Calculate consensus value and confidence for a metric
        
        Args:
            values: Dict of source -> value
            metric_name: Name of the metric
            tolerance: Acceptable variance percent
        
        Returns:
            {
                'consensus': float,
                'values': dict,
                'variance_percent': float,
                'confidence': int (0-100),
                'is_valid': bool,
                'warnings': list
            }
        """
        if not values:
            return {
                'consensus': None,
                'values': {},
                'variance_percent': 0,
                'confidence': 0,
                'is_valid': False,
                'warnings': [f'No {metric_name} data available']
            }
        
        # Filter out None/zero values
        valid_values = {k: v for k, v in values.items() if v is not None and v != 0}
        
        if not valid_values:
            return {
                'consensus': None,
                'values': values,
                'variance_percent': 0,
                'confidence': 0,
                'is_valid': False,
                'warnings': [f'{metric_name} values are zero or None']
            }
        
        value_list = list(valid_values.values())
        consensus = sum(value_list) / len(value_list)
        
        # Calculate variance
        if len(value_list) > 1:
            max_val = max(value_list)
            min_val = min(value_list)
            if consensus != 0:
                variance_percent = abs((max_val - min_val) / consensus) * 100
            else:
                variance_percent = 0
        else:
            variance_percent = 0
        
        # Calculate confidence
        confidence = self._calculate_confidence(len(valid_values), variance_percent, tolerance)
        
        warnings = []
        if variance_percent > tolerance:
            warnings.append(f'{metric_name} variance ({variance_percent:.1f}%) exceeds tolerance ({tolerance}%)')
        
        return {
            'consensus': consensus,
            'values': valid_values,
            'variance_percent': variance_percent,
            'confidence': confidence,
            'is_valid': confidence >= 50,
            'warnings': warnings
        }
    
    def _calculate_confidence(self, source_count: int, variance_percent: float, tolerance: float) -> int:
        """Calculate confidence score for a metric"""
        # Base score from source count
        if source_count >= 2:
            score = 100
        else:
            score = 60  # Single source
        
        # Reduce based on variance vs tolerance
        if variance_percent > tolerance * 2:
            score -= 40
        elif variance_percent > tolerance * 1.5:
            score -= 25
        elif variance_percent > tolerance:
            score -= 15
        
        return max(0, min(100, score))


# Test function
if __name__ == "__main__":
    print("Fundamental Validator module loaded successfully")
    print("This module cross-validates fundamental metrics across Yahoo and FMP")
    print()
    print("Example usage:")
    print("  validator = FundamentalValidator(yahoo_api, fmp_api)")
    print("  result = validator.validate_fundamentals('AAPL')")
    print("  print(f'P/E Ratio: {result['pe_ratio']['consensus']:.2f}')")
    print("  print(f'Overall Confidence: {result['overall_confidence']:.1f}%')")
