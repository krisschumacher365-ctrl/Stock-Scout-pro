"""
Confidence Scorer
Calculates overall data quality and confidence scores
Combines price validation, fundamental validation, and data completeness
"""

from typing import Dict, Optional


class ConfidenceScorer:
    """Calculates data confidence scores"""
    
    def __init__(self, price_validator, fundamental_validator):
        """
        Initialize confidence scorer
        
        Args:
            price_validator: PriceValidator instance
            fundamental_validator: FundamentalValidator instance
        """
        self.price_validator = price_validator
        self.fundamental_validator = fundamental_validator
    
    def calculate_confidence_score(self, ticker: str, stock_data: Dict) -> Dict:
        """
        Calculate comprehensive confidence score for a stock
        
        Args:
            ticker: Stock ticker symbol
            stock_data: Stock data dict from data fetcher
        
        Returns:
            dict with confidence breakdown:
            {
                'overall_confidence': 85,
                'price_confidence': 90,
                'fundamental_confidence': 80,
                'data_completeness': 85,
                'sources_used': ['yahoo', 'iex', 'fmp'],
                'grade': 'A',
                'warnings': [],
                'is_reliable': True
            }
        """
        # Validate price
        price_validation = self.price_validator.validate_price(ticker)
        price_confidence = price_validation.get('confidence', 0)
        
        # Validate fundamentals
        fundamental_validation = self.fundamental_validator.validate_fundamentals(ticker)
        fundamental_confidence = fundamental_validation.get('overall_confidence', 0)
        
        # Calculate data completeness
        completeness = self._calculate_completeness(stock_data)
        
        # Calculate overall confidence (weighted average)
        overall_confidence = (
            price_confidence * 0.35 +           # 35% weight on price accuracy
            fundamental_confidence * 0.40 +     # 40% weight on fundamental accuracy
            completeness * 0.25                 # 25% weight on data completeness
        )
        
        # Collect all sources used
        sources_used = set()
        if price_validation.get('sources_count', 0) > 0:
            sources_used.update(price_validation['prices'].keys())
        if fundamental_validation.get('sources_available'):
            sources_used.update(fundamental_validation['sources_available'])
        
        # Collect warnings
        warnings = []
        warnings.extend(price_validation.get('warnings', []))
        for metric_key in ['pe_ratio', 'market_cap', 'revenue_growth', 'profit_margin', 'roe', 'debt_to_equity']:
            if metric_key in fundamental_validation:
                warnings.extend(fundamental_validation[metric_key].get('warnings', []))
        
        # Assign grade
        grade = self._assign_grade(overall_confidence)
        
        # Determine reliability
        is_reliable = overall_confidence >= 60  # At least 60% confidence
        
        return {
            'overall_confidence': round(overall_confidence, 1),
            'price_confidence': price_confidence,
            'fundamental_confidence': round(fundamental_confidence, 1),
            'data_completeness': round(completeness, 1),
            'sources_used': sorted(list(sources_used)),
            'grade': grade,
            'warnings': warnings,
            'is_reliable': is_reliable
        }
    
    def _calculate_completeness(self, stock_data: Dict) -> float:
        """
        Calculate data completeness score based on available fields
        
        Args:
            stock_data: Stock data dictionary
        
        Returns:
            completeness score 0-100
        """
        # Critical fields that should be present
        critical_fields = [
            'currentPrice',
            'marketCap',
            'volume',
            'sector',
            'industry'
        ]
        
        # Important fields
        important_fields = [
            'trailingPE',
            'forwardPE',
            'priceToBook',
            'profitMargins',
            'revenueGrowth',
            'returnOnEquity'
        ]
        
        # Nice-to-have fields
        optional_fields = [
            'dividendYield',
            'beta',
            'fiftyTwoWeekHigh',
            'fiftyTwoWeekLow',
            'fiftyDayAverage',
            'twoHundredDayAverage'
        ]
        
        # Count available fields
        critical_available = sum(1 for field in critical_fields if field in stock_data and stock_data[field] is not None)
        important_available = sum(1 for field in important_fields if field in stock_data and stock_data[field] is not None)
        optional_available = sum(1 for field in optional_fields if field in stock_data and stock_data[field] is not None)
        
        # Calculate weighted score
        critical_score = (critical_available / len(critical_fields)) * 100 * 0.50  # 50% weight
        important_score = (important_available / len(important_fields)) * 100 * 0.35  # 35% weight
        optional_score = (optional_available / len(optional_fields)) * 100 * 0.15   # 15% weight
        
        total_score = critical_score + important_score + optional_score
        
        return total_score
    
    def _assign_grade(self, confidence: float) -> str:
        """
        Assign letter grade based on confidence score
        
        Args:
            confidence: Confidence score 0-100
        
        Returns:
            letter grade A, B, C, D, or F
        """
        if confidence >= 90:
            return 'A+'
        elif confidence >= 85:
            return 'A'
        elif confidence >= 80:
            return 'A-'
        elif confidence >= 75:
            return 'B+'
        elif confidence >= 70:
            return 'B'
        elif confidence >= 65:
            return 'B-'
        elif confidence >= 60:
            return 'C+'
        elif confidence >= 55:
            return 'C'
        elif confidence >= 50:
            return 'C-'
        elif confidence >= 45:
            return 'D+'
        elif confidence >= 40:
            return 'D'
        else:
            return 'F'
    
    def get_confidence_emoji(self, confidence: float) -> str:
        """Get emoji representing confidence level"""
        if confidence >= 85:
            return '🟢'  # Green - Excellent
        elif confidence >= 70:
            return '🟡'  # Yellow - Good
        elif confidence >= 50:
            return '🟠'  # Orange - Fair
        else:
            return '🔴'  # Red - Poor
    
    def get_source_count_bonus(self, sources_count: int) -> int:
        """
        Calculate bonus score for having multiple sources
        
        Args:
            sources_count: Number of data sources
        
        Returns:
            bonus points (0-15)
        """
        if sources_count >= 4:
            return 15
        elif sources_count == 3:
            return 10
        elif sources_count == 2:
            return 5
        else:
            return 0


# Test function
if __name__ == "__main__":
    print("Confidence Scorer module loaded successfully")
    print("This module calculates comprehensive data confidence scores")
    print()
    print("Scoring Breakdown:")
    print("  - Price Confidence: 35% weight")
    print("  - Fundamental Confidence: 40% weight")
    print("  - Data Completeness: 25% weight")
    print()
    print("Grade Scale:")
    print("  A+ = 90-100% confidence")
    print("  A  = 85-89% confidence")
    print("  B+ = 75-84% confidence")
    print("  B  = 70-74% confidence")
    print("  C  = 50-69% confidence")
    print("  D  = 40-49% confidence")
    print("  F  = <40% confidence")
    print()
    print("Example usage:")
    print("  scorer = ConfidenceScorer(price_validator, fundamental_validator)")
    print("  result = scorer.calculate_confidence_score('AAPL', stock_data)")
    print("  print(f'Overall Confidence: {result['overall_confidence']}%')")
    print("  print(f'Grade: {result['grade']}')")
