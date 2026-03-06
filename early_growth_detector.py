
"""
Early Growth Detector
Analyzes existing scan results to find stocks BEFORE they rise
Looks for: oversold, undervalued, early signals, catalysts

This module works OFFLINE with existing batch results and cached data
"""

import json
from pathlib import Path
from datetime import datetime
import config
from performance_tracker import PerformanceTracker


class EarlyGrowthDetector:
    """Finds stocks about to grow, not stocks already growing"""
    
    def __init__(self):
        self.batch_dir = Path("batch_results")
        self.early_opportunities = []
    
    def analyze_batch_results(self, batch_files=None):
        """
        Analyze existing batch results for early growth signals
        
        Args:
            batch_files: List of batch result files (or None for latest)
        
        Returns:
            List of early growth candidates
        """
        if batch_files is None:
            # Find latest successful batch set (with actual data)
            batch_files = sorted(self.batch_dir.glob("batch_*.json"))
            
            if not batch_files:
                print("[ERROR] No batch files found. Run a scan first.")
                return []
            
            # Find the most recent batch set that has data
            # Group by timestamp
            from collections import defaultdict
            batches_by_time = defaultdict(list)
            
            for f in batch_files:
                # Extract timestamp from filename (e.g., batch_A-E_2025-10-22_11-32-25.json)
                parts = f.stem.split('_')
                if len(parts) >= 4:
                    timestamp = f"{parts[-2]}_{parts[-1]}"
                    batches_by_time[timestamp].append(f)
            
            # Find most recent batch set with 5 files (complete scan)
            for timestamp in sorted(batches_by_time.keys(), reverse=True):
                files = batches_by_time[timestamp]
                if len(files) == 5:  # Complete batch set
                    batch_files = files
                    break
            else:
                # Fallback to latest available
                batch_files = list(batch_files)[-5:]
        
        print(f"\n[SEARCH] Analyzing {len(batch_files)} batches for early growth opportunities...")
        print()
        
        all_stocks = []
        
        # Load all stocks from batches
        for batch_file in batch_files:
            try:
                with open(batch_file, 'r') as f:
                    data = json.load(f)
                    all_stocks.extend(data['stocks'])
            except Exception as e:
                print(f"[WARN] Error loading {batch_file}: {e}")
                continue
        
        print(f"[OK] Loaded {len(all_stocks)} stocks from batches")
        print()
        
        # Apply early growth filters
        early_candidates = []
        
        for stock in all_stocks:
            early_score = self._calculate_early_growth_score(stock)
            
            if early_score > 0:
                stock['early_growth_score'] = early_score
                stock['early_growth_signals'] = self._get_early_signals(stock)
                early_candidates.append(stock)
        
        # Sort by early growth score (highest first)
        early_candidates.sort(key=lambda x: x['early_growth_score'], reverse=True)
        
        print(f"[OK] Found {len(early_candidates)} early growth candidates")
        
        return early_candidates
    
    def _calculate_early_growth_score(self, stock):
        """
        Calculate early growth potential score
        INVERTED logic from normal scoring:
        - Rewards oversold conditions (low RSI)
        - Rewards below moving averages (undervalued)
        - Rewards negative short-term momentum (recent dip)
        - Rewards strong fundamentals despite low price
        
        Returns:
            Score 0-100 (higher = better early opportunity)
        """
        score = 0
        
        # Get technical analysis data
        signals = stock.get('signals', [])
        key_metrics = stock.get('key_metrics', {})
        
        # 1. OVERSOLD CONDITION (20 points)
        # Look for stocks with low RSI (30-45 range = oversold, ready to bounce)
        rsi = None
        for signal in signals:
            if 'RSI' in signal:
                # Extract RSI value from signal text
                try:
                    rsi = float(signal.split(':')[1].strip().split()[0])
                except:
                    pass
        
        if rsi:
            if 30 <= rsi <= 40:  # Strong oversold
                score += 20
            elif 40 < rsi <= 50:  # Mild oversold
                score += 15
            elif 25 <= rsi < 30:  # Extremely oversold (risky but high potential)
                score += 10
        
        # 2. BELOW MOVING AVERAGES (20 points)
        # Stock trading below MA = undervalued, potential reversal
        below_ma_count = 0
        for signal in signals:
            if 'Below' in signal and 'MA' in signal:
                below_ma_count += 1
        
        if below_ma_count >= 2:  # Below multiple MAs
            score += 20
        elif below_ma_count == 1:
            score += 10
        
        # 3. RECENT DIP WITH VOLUME (15 points)
        # Negative short-term momentum + high volume = potential bottom
        momentum_score = stock.get('momentum_score', 50)
        volume_score = stock.get('volume_score', 50)
        
        if momentum_score < 40 and volume_score > 60:
            # Dipping with volume = accumulation
            score += 15
        elif momentum_score < 50:
            score += 8
        
        # 4. STRONG FUNDAMENTALS DESPITE LOW PRICE (25 points)
        # Good company temporarily beaten down
        fundamental_score = stock.get('fundamental_score', 50)
        current_price = stock.get('current_price', 999)
        
        if fundamental_score >= 60 and current_price < 50:
            # Strong fundamentals + affordable = value play
            score += 25
        elif fundamental_score >= 50:
            score += 15
        
        # 5. VALUE METRICS (20 points)
        # Low P/E, low P/B = undervalued
        pe_ratio = key_metrics.get('PE_Ratio')
        pb_ratio = key_metrics.get('Price_to_Book')
        
        value_points = 0
        
        if pe_ratio and 5 < pe_ratio < 15:  # Cheap valuation
            value_points += 10
        
        if pb_ratio and pb_ratio < 2:  # Trading below book value threshold
            value_points += 10
        
        score += value_points
        
        # PENALTY: Already rising (we want BEFORE the rise)
        technical_score = stock.get('technical_score', 50)
        if technical_score > 70:  # Already overbought
            score -= 20
        
        # Only return stocks with meaningful early growth potential
        return max(0, score) if score >= 40 else 0
    
    def _get_early_signals(self, stock):
        """Get list of early growth signals for a stock"""
        signals = []
        
        # Extract key data
        stock_signals = stock.get('signals', [])
        key_metrics = stock.get('key_metrics', {})
        momentum_score = stock.get('momentum_score', 50)
        fundamental_score = stock.get('fundamental_score', 50)
        volume_score = stock.get('volume_score', 50)
        current_price = stock.get('current_price', 0)
        
        # Oversold detection
        for signal in stock_signals:
            if 'RSI' in signal:
                try:
                    rsi = float(signal.split(':')[1].strip().split()[0])
                    if rsi < 45:
                        signals.append(f"🟢 OVERSOLD: RSI {rsi:.0f} - Ready to bounce")
                except:
                    pass
        
        # Below moving averages
        below_ma = sum(1 for s in stock_signals if 'Below' in s and 'MA' in s)
        if below_ma >= 2:
            signals.append(f"🟢 UNDERVALUED: Trading below {below_ma} moving averages")
        
        # Recent dip with volume
        if momentum_score < 45 and volume_score > 60:
            signals.append("🟢 ACCUMULATION: Dipping with high volume - potential bottom")
        
        # Strong fundamentals
        if fundamental_score >= 60:
            signals.append(f"🟢 SOLID FOUNDATION: Strong fundamentals (Score: {fundamental_score:.0f})")
        
        # Low price entry
        if current_price < 10:
            signals.append(f"🟢 LOW ENTRY: Affordable at ${current_price:.2f}")
        elif current_price < 50:
            signals.append(f"🟢 MID ENTRY: Reasonable entry at ${current_price:.2f}")
        
        # Value metrics
        pe_ratio = key_metrics.get('PE_Ratio')
        if pe_ratio and 5 < pe_ratio < 15:
            signals.append(f"🟢 VALUE PLAY: Low P/E of {pe_ratio:.1f}")
        
        # Potential catalysts (from existing signals)
        for signal in stock_signals:
            if any(keyword in signal for keyword in ['Golden Cross', 'Breakout', 'Support']):
                signals.append(f"🟡 TECHNICAL: {signal}")
        
        return signals
    
    def generate_early_growth_report(self, candidates):
        """Generate a focused report of early growth opportunities"""
        
        if not candidates:
            print("[ERROR] No early growth candidates found")
            return None
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        report_file = Path("reports") / f"early_growth_opportunities_{timestamp}.txt"
        
        report = []
        report.append("=" * 100)
        report.append(" " * 35 + "EARLY GROWTH OPPORTUNITIES")
        report.append(" " * 30 + "Stocks About to Rise (Not Already Rising)")
        report.append("=" * 100)
        report.append("")
        report.append(f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}")
        report.append(f"Total Candidates: {len(candidates)}")
        report.append("")
        report.append("STRATEGY: These stocks show early signals of growth BEFORE the major move.")
        report.append("Focus: Oversold, undervalued, strong fundamentals, accumulation patterns.")
        report.append("")
        report.append("=" * 100)
        report.append("")
        
        # Top 50 early opportunities
        for rank, stock in enumerate(candidates[:50], 1):
            report.append(f"\n{'─' * 100}")
            report.append(f"#{rank} - {stock['ticker']} - {stock['name']}")
            report.append(f"{'─' * 100}")
            report.append(f"Current Price: ${stock['current_price']:.2f}")
            report.append(f"Early Growth Score: {stock['early_growth_score']:.0f}/100")
            report.append(f"Original Score: {stock['total_score']:.1f}/100 (for reference)")
            report.append(f"Sector: {stock.get('sector', 'N/A')} | Industry: {stock.get('industry', 'N/A')}")
            report.append("")
            report.append("🎯 EARLY GROWTH SIGNALS:")
            for signal in stock['early_growth_signals']:
                report.append(f"   {signal}")
            report.append("")
            report.append(f"[REPORT] Component Scores:")
            report.append(f"   Fundamental: {stock['fundamental_score']:.0f} | Technical: {stock['technical_score']:.0f} | " + 
                         f"Momentum: {stock['momentum_score']:.0f} | Volume: {stock['volume_score']:.0f}")
            report.append("")
            
            # Show original buy reasons (for context)
            reasons = stock.get('reasons', [])
            if reasons:
                report.append("[TIP] Original Analysis Highlights:")
                for reason in reasons[:3]:
                    report.append(f"   • {reason}")
                report.append("")
        
        report.append("")
        report.append("=" * 100)
        report.append("DISCLAIMER: This analysis identifies early-stage opportunities with higher risk.")
        report.append("These stocks have NOT risen yet - they show POTENTIAL to rise.")
        report.append("Always do your own research and consult with a financial advisor.")
        report.append("=" * 100)
        
        # Write to file
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report))
        
        print(f"[OK] Early growth report generated: {report_file}")
        
        return report_file


def main():
    """Main entry point"""
    print()
    print("=" * 100)
    print(" " * 35 + "EARLY GROWTH DETECTOR")
    print(" " * 28 + "Find Stocks BEFORE They Rise")
    print("=" * 100)
    print()
    
    detector = EarlyGrowthDetector()
    
    # Analyze existing batch results
    candidates = detector.analyze_batch_results()
    
    if not candidates:
        print("\n[ERROR] No early growth opportunities found.")
        print("[TIP] Try running a fresh scan during market hours for better data.")
        return
    
    # Generate report
    print()
    report_file = detector.generate_early_growth_report(candidates)
    
    # Log predictions for future validation
    print()
    tracker = PerformanceTracker()
    tracker.log_batch_predictions(candidates, report_type='early_growth')
    
    if report_file:
        print()
        print("=" * 100)
        print(" " * 40 + "ANALYSIS COMPLETE!")
        print("=" * 100)
        print()
        print(f"[FILE] Report: {report_file}")
        print()
        print("[TROPHY] TOP 10 EARLY GROWTH OPPORTUNITIES:")
        print()
        print(f"{'#':<4} {'Ticker':<10} {'Name':<35} {'Early Score':<12} {'Price':<10}")
        print("─" * 100)
        
        for rank, stock in enumerate(candidates[:10], 1):
            name = stock['name'][:33] + '..' if len(stock['name']) > 35 else stock['name']
            print(f"{rank:<4} {stock['ticker']:<10} {name:<35} {stock['early_growth_score']:<12.0f} ${stock['current_price']:<9.2f}")
        
        if len(candidates) > 10:
            print(f"\n... and {len(candidates) - 10} more (see full report)")
        
        print()
        print("[TIP] TIP: These stocks are UNDERVALUED and OVERSOLD - potential for significant upside!")
        print()


if __name__ == "__main__":
    main()
