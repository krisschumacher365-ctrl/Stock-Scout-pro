"""
Comparison Analyzer Module
Automatically compares current scan results with previous reports
Identifies market movements, dropouts, new opportunities, and trends
"""

import csv
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import config


class ComparisonAnalyzer:
    """Analyzes day-over-day changes in stock scanner results"""
    
    def __init__(self):
        self.report_dir = Path(config.REPORT_DIR)
    
    def find_previous_report(self) -> Optional[Path]:
        """Find the most recent CSV report (excluding today's)"""
        csv_files = sorted(
            self.report_dir.glob("stock_report_*.csv"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )
        
        # Skip today's reports, find most recent from a different day
        today_date = datetime.now().strftime("%Y-%m-%d")
        
        for csv_file in csv_files:
            file_date = csv_file.stem.split('_')[2]  # Extract date from filename
            if file_date != today_date:
                return csv_file
        
        return None
    
    def load_report_data(self, csv_path: Path) -> List[Dict]:
        """Load stock data from CSV report"""
        stocks = []
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    stocks.append(row)
        except Exception as e:
            print(f"⚠ Error loading {csv_path}: {e}")
            return []
        
        return stocks
    
    def analyze_changes(self, current_stocks: List[Dict], previous_stocks: List[Dict]) -> Dict:
        """Perform comprehensive comparison analysis"""
        
        # Create lookup dictionaries
        current_by_ticker = {s['Ticker']: s for s in current_stocks}
        previous_by_ticker = {s['Ticker']: s for s in previous_stocks}
        
        current_tickers = set(current_by_ticker.keys())
        previous_tickers = set(previous_by_ticker.keys())
        
        # Overall statistics
        analysis = {
            'current_count': len(current_stocks),
            'previous_count': len(previous_stocks),
            'count_change': len(current_stocks) - len(previous_stocks),
            'count_change_pct': ((len(current_stocks) - len(previous_stocks)) / len(previous_stocks) * 100) if previous_stocks else 0,
            
            # New and dropped stocks
            'new_qualifiers': list(current_tickers - previous_tickers),
            'lost_qualification': list(previous_tickers - current_tickers),
            
            # Movement analysis
            'movers': [],
            'top_10_changes': {},
            'score_distribution_changes': {},
        }
        
        # Analyze stocks that appear in both reports
        common_tickers = current_tickers & previous_tickers
        
        for ticker in common_tickers:
            curr = current_by_ticker[ticker]
            prev = previous_by_ticker[ticker]
            
            try:
                curr_rank = int(curr['Rank'])
                prev_rank = int(prev['Rank'])
                curr_score = float(curr['Total_Score'])
                prev_score = float(prev['Total_Score'])
                
                rank_change = prev_rank - curr_rank  # Positive = improved
                score_change = curr_score - prev_score
                
                analysis['movers'].append({
                    'ticker': ticker,
                    'name': curr['Name'],
                    'current_rank': curr_rank,
                    'previous_rank': prev_rank,
                    'rank_change': rank_change,
                    'current_score': curr_score,
                    'previous_score': prev_score,
                    'score_change': score_change,
                    'price': float(curr['Price']),
                })
            except (ValueError, KeyError) as e:
                continue
        
        # Sort movers by score change
        analysis['movers'].sort(key=lambda x: x['score_change'], reverse=True)
        
        # Analyze top 10 changes
        prev_top_10 = [s['Ticker'] for s in previous_stocks[:10]]
        curr_top_10 = [s['Ticker'] for s in current_stocks[:10]]
        
        analysis['top_10_changes'] = {
            'previous': prev_top_10,
            'current': curr_top_10,
            'maintained': [t for t in curr_top_10 if t in prev_top_10],
            'dropped_out': [t for t in prev_top_10 if t not in curr_top_10],
            'new_entries': [t for t in curr_top_10 if t not in prev_top_10],
            'turnover_rate': (1 - len([t for t in curr_top_10 if t in prev_top_10]) / 10) * 100
        }
        
        # Score distribution analysis
        def count_by_score_range(stocks):
            ranges = {'60+': 0, '50-60': 0, '40-50': 0, '30-40': 0, '25-30': 0}
            for s in stocks:
                try:
                    score = float(s['Total_Score'])
                    if score >= 60:
                        ranges['60+'] += 1
                    elif score >= 50:
                        ranges['50-60'] += 1
                    elif score >= 40:
                        ranges['40-50'] += 1
                    elif score >= 30:
                        ranges['30-40'] += 1
                    else:
                        ranges['25-30'] += 1
                except (ValueError, KeyError):
                    continue
            return ranges
        
        prev_ranges = count_by_score_range(previous_stocks)
        curr_ranges = count_by_score_range(current_stocks)
        
        analysis['score_distribution_changes'] = {
            'previous': prev_ranges,
            'current': curr_ranges,
            'changes': {k: curr_ranges[k] - prev_ranges[k] for k in prev_ranges}
        }
        
        # Average score changes
        try:
            prev_avg = sum(float(s['Total_Score']) for s in previous_stocks) / len(previous_stocks)
            curr_avg = sum(float(s['Total_Score']) for s in current_stocks) / len(current_stocks)
            analysis['avg_score_change'] = curr_avg - prev_avg
            analysis['avg_score_current'] = curr_avg
            analysis['avg_score_previous'] = prev_avg
        except:
            analysis['avg_score_change'] = 0
            analysis['avg_score_current'] = 0
            analysis['avg_score_previous'] = 0
        
        return analysis
    
    def generate_comparison_report(self, analysis: Dict, previous_report_path: Path) -> str:
        """Generate human-readable comparison report"""
        
        report_lines = []
        report_lines.append("\n" + "="*80)
        report_lines.append("📊 DAY-OVER-DAY MARKET COMPARISON ANALYSIS")
        report_lines.append("="*80)
        
        # Extract date from previous report filename
        prev_date = previous_report_path.stem.split('_')[2]
        prev_time = previous_report_path.stem.split('_')[3]
        report_lines.append(f"\n🕐 Comparing: {prev_date} {prev_time.replace('-', ':')} → {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Overall market health
        report_lines.append("\n" + "-"*80)
        report_lines.append("📈 OVERALL MARKET HEALTH")
        report_lines.append("-"*80)
        
        count_change = analysis['count_change']
        pct_change = analysis['count_change_pct']
        
        emoji = "🔴" if count_change < 0 else "🟢" if count_change > 0 else "⚪"
        report_lines.append(f"{emoji} Qualified Stocks: {analysis['previous_count']} → {analysis['current_count']} ({count_change:+d}, {pct_change:+.1f}%)")
        
        avg_change = analysis['avg_score_change']
        avg_emoji = "🔴" if avg_change < 0 else "🟢" if avg_change > 0 else "⚪"
        report_lines.append(f"{avg_emoji} Average Score: {analysis['avg_score_previous']:.2f} → {analysis['avg_score_current']:.2f} ({avg_change:+.2f})")
        
        # Market interpretation
        if count_change < -30:
            market_status = "⚠️  SIGNIFICANT MARKET CONTRACTION - Many stocks failing criteria"
        elif count_change < -10:
            market_status = "⚠️  Market becoming more selective - Quality threshold tightening"
        elif count_change > 30:
            market_status = "✅ STRONG MARKET EXPANSION - More opportunities emerging"
        elif count_change > 10:
            market_status = "✅ Market broadening - More stocks qualifying"
        else:
            market_status = "➡️  Stable market conditions - Minimal change in opportunity count"
        
        report_lines.append(f"\n💬 Market Status: {market_status}")
        
        # Top 10 Analysis
        report_lines.append("\n" + "-"*80)
        report_lines.append("🏆 TOP 10 ANALYSIS")
        report_lines.append("-"*80)
        
        top_10 = analysis['top_10_changes']
        turnover = top_10['turnover_rate']
        
        report_lines.append(f"🔄 Turnover Rate: {turnover:.0f}% ({len(top_10['new_entries'])} of 10 positions changed)")
        report_lines.append(f"✅ Maintained Position: {len(top_10['maintained'])} stocks")
        report_lines.append(f"📉 Dropped Out: {len(top_10['dropped_out'])} stocks")
        report_lines.append(f"📈 New Entries: {len(top_10['new_entries'])} stocks")
        
        if top_10['dropped_out']:
            report_lines.append(f"\n❌ Dropped from Top 10:")
            for ticker in top_10['dropped_out'][:5]:  # Show first 5
                # Find where they landed
                movers = [m for m in analysis['movers'] if m['ticker'] == ticker]
                if movers:
                    m = movers[0]
                    report_lines.append(f"   • {ticker}: Rank #{m['previous_rank']} → #{m['current_rank']} (Score: {m['previous_score']:.1f} → {m['current_score']:.1f}, {m['score_change']:+.1f})")
                elif ticker in analysis['lost_qualification']:
                    report_lines.append(f"   • {ticker}: COMPLETELY DROPPED OUT (fell below minimum score)")
        
        if top_10['new_entries']:
            report_lines.append(f"\n⭐ New to Top 10:")
            for ticker in top_10['new_entries'][:5]:  # Show first 5
                # Find their previous position
                movers = [m for m in analysis['movers'] if m['ticker'] == ticker]
                if movers:
                    m = movers[0]
                    report_lines.append(f"   • {ticker}: Rank #{m['previous_rank']} → #{m['current_rank']} (Score: {m['previous_score']:.1f} → {m['current_score']:.1f}, {m['score_change']:+.1f})")
                elif ticker in analysis['new_qualifiers']:
                    # Find current rank
                    curr = next((s for s in analysis['movers'] if s['ticker'] == ticker), None)
                    if curr:
                        report_lines.append(f"   • {ticker}: NEW QUALIFIER → Rank #{curr['current_rank']} (Score: {curr['current_score']:.1f})")
        
        # Biggest Winners and Losers
        report_lines.append("\n" + "-"*80)
        report_lines.append("📊 BIGGEST MOVERS (Score Changes)")
        report_lines.append("-"*80)
        
        # Top 5 winners
        winners = [m for m in analysis['movers'] if m['score_change'] > 0][:5]
        if winners:
            report_lines.append("\n🚀 Top Gainers:")
            for m in winners:
                rank_emoji = "⬆️" if m['rank_change'] > 0 else "⬇️" if m['rank_change'] < 0 else "➡️"
                report_lines.append(f"   {rank_emoji} {m['ticker']}: {m['previous_score']:.1f} → {m['current_score']:.1f} ({m['score_change']:+.1f} points)")
                report_lines.append(f"      Rank: #{m['previous_rank']} → #{m['current_rank']} ({m['rank_change']:+d})")
        
        # Top 5 losers
        losers = [m for m in analysis['movers'] if m['score_change'] < 0][-5:]
        losers.reverse()
        if losers:
            report_lines.append("\n📉 Top Decliners:")
            for m in losers:
                rank_emoji = "⬆️" if m['rank_change'] > 0 else "⬇️" if m['rank_change'] < 0 else "➡️"
                report_lines.append(f"   {rank_emoji} {m['ticker']}: {m['previous_score']:.1f} → {m['current_score']:.1f} ({m['score_change']:+.1f} points)")
                report_lines.append(f"      Rank: #{m['previous_rank']} → #{m['current_rank']} ({m['rank_change']:+d})")
        
        # New Qualifiers
        if analysis['new_qualifiers']:
            report_lines.append("\n" + "-"*80)
            report_lines.append(f"🆕 NEW QUALIFIERS ({len(analysis['new_qualifiers'])} stocks)")
            report_lines.append("-"*80)
            report_lines.append(f"These stocks crossed the minimum score threshold for the first time:")
            
            # Show first 10 new qualifiers with their current data
            for ticker in analysis['new_qualifiers'][:10]:
                mover = next((m for m in analysis['movers'] if m['ticker'] == ticker), None)
                if mover:
                    report_lines.append(f"   ✨ {ticker} - Rank #{mover['current_rank']}, Score: {mover['current_score']:.1f}, Price: ${mover['price']:.2f}")
        
        # Lost Qualification
        if analysis['lost_qualification']:
            report_lines.append("\n" + "-"*80)
            report_lines.append(f"❌ LOST QUALIFICATION ({len(analysis['lost_qualification'])} stocks)")
            report_lines.append("-"*80)
            report_lines.append(f"These stocks fell below the minimum score threshold:")
            
            # Show first 10 dropouts
            for ticker in analysis['lost_qualification'][:10]:
                report_lines.append(f"   ⚠️  {ticker}")
        
        # Score Distribution Changes
        report_lines.append("\n" + "-"*80)
        report_lines.append("📊 SCORE DISTRIBUTION CHANGES")
        report_lines.append("-"*80)
        
        dist_changes = analysis['score_distribution_changes']
        report_lines.append(f"\n{'Score Range':<15} {'Previous':<12} {'Current':<12} {'Change':<12}")
        report_lines.append("-"*50)
        
        for range_name in ['60+', '50-60', '40-50', '30-40', '25-30']:
            prev_count = dist_changes['previous'][range_name]
            curr_count = dist_changes['current'][range_name]
            change = dist_changes['changes'][range_name]
            change_str = f"{change:+d}" if change != 0 else "0"
            emoji = "🟢" if change > 0 else "🔴" if change < 0 else "⚪"
            
            report_lines.append(f"{range_name:<15} {prev_count:<12} {curr_count:<12} {emoji} {change_str}")
        
        # Insights & Recommendations
        report_lines.append("\n" + "-"*80)
        report_lines.append("💡 INSIGHTS & RECOMMENDATIONS")
        report_lines.append("-"*80)
        
        insights = []
        
        # Market contraction insights
        if count_change < -20:
            insights.append("⚠️  DEFENSIVE POSTURE: Market conditions deteriorating. Consider tightening stop losses.")
            insights.append("📊 Quality over Quantity: Scanner is rejecting more stocks - focus on top scorers only.")
        elif count_change > 20:
            insights.append("✅ OPPORTUNITY EXPANSION: More stocks qualifying - broader market strength.")
            insights.append("🔍 Diversification Opportunity: Consider spreading positions across multiple qualified stocks.")
        
        # High turnover insights
        if turnover >= 60:
            insights.append(f"🔄 HIGH VOLATILITY WARNING: {turnover:.0f}% top 10 turnover indicates unstable market conditions.")
            insights.append("⏱️  Short-term trading conditions - be prepared for rapid changes.")
        elif turnover <= 20:
            insights.append("✅ STABLE MARKET: Low turnover indicates consistent leaders - good for position building.")
        
        # Score trend insights
        if avg_change < -2:
            insights.append(f"📉 DETERIORATING SCORES: Average score dropped {avg_change:.1f} points - market weakness developing.")
        elif avg_change > 2:
            insights.append(f"📈 IMPROVING SCORES: Average score gained {avg_change:+.1f} points - market strength building.")
        
        # Distribution insights
        if dist_changes['changes']['60+'] < -5:
            insights.append("⚠️  HIGH-QUALITY STOCKS DECLINING: Fewer stocks scoring 60+ suggests top-tier deterioration.")
        elif dist_changes['changes']['60+'] > 5:
            insights.append("✅ QUALITY EXPANSION: More stocks scoring 60+ indicates improving market quality.")
        
        # New qualifiers insights
        if len(analysis['new_qualifiers']) > 30:
            insights.append(f"🆕 EMERGING OPPORTUNITIES: {len(analysis['new_qualifiers'])} new qualifiers - fresh momentum developing.")
        
        # Dropouts insights
        if len(analysis['lost_qualification']) > 30:
            insights.append(f"❌ HIGH FAILURE RATE: {len(analysis['lost_qualification'])} stocks dropped out - tread carefully.")
        
        for insight in insights:
            report_lines.append(f"\n{insight}")
        
        report_lines.append("\n" + "="*80)
        report_lines.append("📌 Remember: Use this analysis with your full reports for complete context")
        report_lines.append("="*80 + "\n")
        
        return "\n".join(report_lines)
    
    def compare_with_previous(self, current_stocks: List[Dict]) -> Optional[str]:
        """Main entry point: compare current results with previous report"""
        
        # Find previous report
        previous_report = self.find_previous_report()
        
        if not previous_report:
            return "\n⚠️  No previous report found for comparison. Run the scanner again tomorrow to enable day-over-day analysis.\n"
        
        print(f"\n📊 Comparing with previous report: {previous_report.name}")
        
        # Load previous data
        previous_stocks = self.load_report_data(previous_report)
        
        if not previous_stocks:
            return "\n⚠️  Could not load previous report data.\n"
        
        # Perform analysis
        analysis = self.analyze_changes(current_stocks, previous_stocks)
        
        # Generate report
        comparison_report = self.generate_comparison_report(analysis, previous_report)
        
        # Save comparison to file
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        comparison_file = self.report_dir / f"comparison_analysis_{timestamp}.txt"
        
        try:
            with open(comparison_file, 'w', encoding='utf-8') as f:
                f.write(comparison_report)
            print(f"✓ Comparison analysis saved: {comparison_file}")
        except Exception as e:
            print(f"⚠️  Could not save comparison file: {e}")
        
        return comparison_report


# Test function
if __name__ == "__main__":
    print("Testing Comparison Analyzer...")
    
    analyzer = ComparisonAnalyzer()
    
    # Find previous report
    prev_report = analyzer.find_previous_report()
    if prev_report:
        print(f"Found previous report: {prev_report}")
        
        # Load it
        stocks = analyzer.load_report_data(prev_report)
        print(f"Loaded {len(stocks)} stocks from previous report")
        
        # Simulate comparison with itself (for testing)
        comparison = analyzer.compare_with_previous(stocks)
        print(comparison)
    else:
        print("No previous report found")
