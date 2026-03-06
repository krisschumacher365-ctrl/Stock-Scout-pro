"""
Stock Analyzer - Main Program
Daily stock scanner to find growth opportunities

Run this script daily to generate a report of stocks with the highest growth potential
"""

import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import config
from data_fetcher import DataFetcher
from fundamental_filter import FundamentalFilter
from technical_analyzer import TechnicalAnalyzer
from scorer import StockScorer
from reporter import Reporter
from comparison_analyzer import ComparisonAnalyzer
from batch_scanner import BatchScanner


class StockAnalyzer:
    """Main orchestrator for stock analysis"""
    
    def __init__(self, batch_mode=False, batch_name=None):
        print("=" * 80)
        print(" " * 20 + "STOCK ANALYZER")
        print("=" * 80)
        print()
        
        self.batch_mode = batch_mode
        self.batch_name = batch_name
        self.data_fetcher = DataFetcher()
        self.scorer = StockScorer()
        self.reporter = Reporter()
        self.comparison_analyzer = ComparisonAnalyzer()
        self.batch_scanner = BatchScanner()
        
        self.stats = {
            'total_scanned': 0,
            'passed_filters': 0,
            'failed_filters': 0,
            'errors': 0,
            'start_time': None,
            'end_time': None
        }
    
    def run(self):
        """Execute the full stock analysis pipeline"""
        self.stats['start_time'] = time.time()
        
        try:
            # Step 1: Get stock universe
            print("🔍 STEP 1: Gathering stock list...")
            tickers = self.data_fetcher.get_stock_universe()
            self.stats['total_scanned'] = len(tickers)
            
            if not tickers:
                print("❌ No tickers found. Please check your configuration.")
                return
            
            print(f"✓ Found {len(tickers)} stocks to analyze")
            print()
            
            # Step 2: Fetch and analyze stocks
            print("📊 STEP 2: Fetching and analyzing stock data...")
            print(f"This may take several minutes...")
            if self.batch_mode:
                print(f"Running in BATCH MODE: {self.batch_name}")
            print()
            
            scored_stocks = self._analyze_stocks_parallel(tickers)
            
            # Step 3: Rank stocks
            print()
            print("🏆 STEP 3: Ranking stocks...")
            top_stocks = self.scorer.rank_stocks(scored_stocks)
            
            print(f"✓ Found {len(top_stocks)} qualified opportunities")
            print()
            
            # If in batch mode, save results and skip reports
            if self.batch_mode:
                self.stats['end_time'] = time.time()
                scan_duration = self.stats['end_time'] - self.stats['start_time']
                scan_stats = {
                    'total_scanned': self.stats['total_scanned'],
                    'passed_filters': self.stats['passed_filters'],
                    'failed_filters': self.stats['failed_filters'],
                    'errors': self.stats['errors'],
                    'scan_time': self._format_duration(scan_duration)
                }
                
                # Save batch results
                batch_file = self.batch_scanner.save_batch_results(
                    self.batch_name,
                    top_stocks,
                    scan_stats
                )
                
                print()
                print("=" * 80)
                print(f" " * 20 + f"BATCH {self.batch_name} COMPLETE!")
                print("=" * 80)
                print(f"\n✓ Results saved to: {batch_file}")
                print(f"✓ Qualified stocks in batch: {len(top_stocks)}")
                print()
                return
            
            # Step 4: Generate reports
            print("📄 STEP 4: Generating reports...")
            
            self.stats['end_time'] = time.time()
            scan_duration = self.stats['end_time'] - self.stats['start_time']
            scan_stats = {
                'total_scanned': self.stats['total_scanned'],
                'passed_filters': self.stats['passed_filters'],
                'failed_filters': self.stats['failed_filters'],
                'errors': self.stats['errors'],
                'scan_time': self._format_duration(scan_duration)
            }
            
            # Generate main report (all stocks)
            reports = self.reporter.generate_reports(top_stocks, scan_stats)
            
            # Generate low-price report with AGGRESSIVE MODE (relaxed filters)
            print()
            print(f"📄 Generating low-price stock report (under ${config.LOW_PRICE_THRESHOLD} with aggressive filters)...")
            low_price_stocks = self._rescan_with_aggressive_mode(tickers)
            if low_price_stocks:
                low_price_reports = self.reporter.generate_reports(
                    low_price_stocks, 
                    scan_stats,
                    report_prefix="low_price_"
                )
                reports.extend(low_price_reports)  # FIXED: extend list instead of update dict
                print(f"Found {len(low_price_stocks)} low-price opportunities")
            else:
                print("No low-price stocks found")
            
            # Step 5: Day-over-day comparison analysis
            print()
            print("📊 STEP 5: Performing day-over-day comparison analysis...")
            comparison_report = self._perform_comparison_analysis(top_stocks)
            
            print()
            print("=" * 80)
            print(" " * 25 + "SCAN COMPLETE!")
            print("=" * 80)
            print()
            
            # Print comparison analysis
            if comparison_report:
                print(comparison_report)
            
            # Print summary
            self._print_summary(top_stocks, scan_stats, reports)
            
        except KeyboardInterrupt:
            print("\n\nScan interrupted by user")
            print("Generating reports with data collected so far...")
            
            # Still generate reports with whatever data we have
            try:
                self.stats['end_time'] = time.time()
                scan_duration = self.stats['end_time'] - self.stats['start_time']
                scan_stats = {
                    'total_scanned': self.stats['total_scanned'],
                    'passed_filters': self.stats['passed_filters'],
                    'failed_filters': self.stats['failed_filters'],
                    'errors': self.stats['errors'],
                    'scan_time': self._format_duration(scan_duration)
                }
                
                scored_stocks = []  # Get from parallel analysis if available
                top_stocks = self.scorer.rank_stocks(scored_stocks) if scored_stocks else []
                
                if top_stocks:
                    reports = self.reporter.generate_reports(top_stocks, scan_stats)
                    print(f"\n✓ Reports generated with {len(top_stocks)} stocks")
                    self._print_summary(top_stocks, scan_stats, reports)
            except:
                pass
                
        except Exception as e:
            print(f"\n\nError during scan: {e}")
            if config.DEBUG_MODE:
                import traceback
                traceback.print_exc()
    
    def _analyze_stocks_parallel(self, tickers):
        """Analyze stocks in parallel for better performance"""
        scored_stocks = []
        progress_count = 0
        
        with ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as executor:
            # Submit all tasks
            future_to_ticker = {
                executor.submit(self._analyze_single_stock, ticker): ticker 
                for ticker in tickers
            }
            
            # Process as they complete
            for future in as_completed(future_to_ticker):
                ticker = future_to_ticker[future]
                progress_count += 1
                
                try:
                    result = future.result()
                    
                    if result and result.get('passed_filter'):
                        scored_stocks.append(result)
                        self.stats['passed_filters'] += 1
                        if config.DEBUG_MODE:
                            print(f"✓ {ticker}: Score {result['total_score']:.1f}")
                    else:
                        self.stats['failed_filters'] += 1
                        if config.DEBUG_MODE and result:
                            reasons = result.get('rejection_reasons', ['Unknown']) if result else ['Unknown']
                            print(f"X {ticker}: {reasons[0]}")
                
                except Exception as e:
                    self.stats['errors'] += 1
                    if config.DEBUG_MODE:
                        print(f"! {ticker}: Error - {e}")
                
                # Print progress every 50 stocks
                if progress_count % 50 == 0:
                    percent = (progress_count / len(tickers)) * 100
                    print(f"Progress: {progress_count}/{len(tickers)} ({percent:.1f}%) - "
                          f"Qualified: {self.stats['passed_filters']}")
        
        return scored_stocks
    
    def _analyze_single_stock(self, ticker):
        """Analyze a single stock (called in parallel)"""
        try:
            # Fetch data
            stock_data = self.data_fetcher.fetch_stock_data(ticker)
            
            if not stock_data:
                return None
            
            # Score the stock
            result = self.scorer.score_stock(stock_data)
            
            return result
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"Error analyzing {ticker}: {e}")
            return None
    
    def _filter_low_price_stocks(self, scored_stocks):
        """
        Filter stocks under LOW_PRICE_THRESHOLD and rank them
        Returns top 20 low-price stocks sorted by score
        """
        # Filter for low-price stocks
        low_price = [
            stock for stock in scored_stocks
            if stock.get('current_price', 999) < config.LOW_PRICE_THRESHOLD
            and stock.get('total_score', 0) >= config.LOW_PRICE_MIN_SCORE
        ]
        
        # Sort by score (descending)
        low_price.sort(key=lambda x: x['total_score'], reverse=True)
        
        # Return top 20
        return low_price[:config.TOP_STOCKS_COUNT]
    
    def _rescan_with_aggressive_mode(self, tickers):
        """
        Re-scan stocks with AGGRESSIVE MODE for low-price opportunities
        Uses relaxed filters: lower market cap, lower volume, accepts negative momentum
        Only keeps stocks under LOW_PRICE_THRESHOLD that score >= LOW_PRICE_MIN_SCORE
        """
        LOW_PRICE_THRESHOLD = config.LOW_PRICE_THRESHOLD  # Use config value
        
        print(f"  Rescanning with aggressive filters (under ${LOW_PRICE_THRESHOLD}, market cap >${config.LOW_PRICE_MIN_MARKET_CAP}M, volume >{config.LOW_PRICE_MIN_VOLUME}, score >{config.LOW_PRICE_MIN_SCORE})...")
        
        low_price_stocks = []
        rejection_logged = 0
        aggressive_scorer = StockScorer(aggressive_mode=True)
        # Re-analyze each ticker with aggressive mode
        for ticker in tickers:
            try:
                stock_data = self.data_fetcher.fetch_stock_data(ticker)
                if not stock_data:
                    continue
                # Only process if price is under threshold
                if stock_data.get('current_price', 999) >= LOW_PRICE_THRESHOLD:
                    continue
                # Score with aggressive mode
                result = aggressive_scorer.score_stock(stock_data)
                if result and result.get('passed_filter') and result.get('total_score', 0) >= config.LOW_PRICE_MIN_SCORE:
                    low_price_stocks.append(result)
                elif result and 'rejection_reasons' in result and rejection_logged < 20:
                    print(f"REJECTED {ticker}: {result['rejection_reasons']}")
                    rejection_logged += 1
            except Exception as e:
                if config.DEBUG_MODE:
                    print(f"  Error rescanning {ticker}: {e}")
                continue
        # Sort by score and return top 20
        low_price_stocks.sort(key=lambda x: x['total_score'], reverse=True)
        return low_price_stocks[:config.TOP_STOCKS_COUNT]
    
    def _perform_comparison_analysis(self, current_stocks):
        """Perform day-over-day comparison with previous report"""
        try:
            # Convert scored stocks to CSV-like format for comparison
            current_stocks_csv = []
            for rank, stock in enumerate(current_stocks, 1):
                key_metrics = stock.get('key_metrics', {})
                current_stocks_csv.append({
                    'Rank': rank,
                    'Ticker': stock['ticker'],
                    'Name': stock['name'],
                    'Price': f"{stock['current_price']:.2f}",
                    'Total_Score': f"{stock['total_score']:.2f}",
                    'Fundamental_Score': f"{stock['fundamental_score']:.2f}",
                    'Technical_Score': f"{stock['technical_score']:.2f}",
                    'Momentum_Score': f"{stock['momentum_score']:.2f}",
                    'Volume_Score': f"{stock['volume_score']:.2f}",
                })
            
            # Run comparison
            comparison_report = self.comparison_analyzer.compare_with_previous(current_stocks_csv)
            return comparison_report
            
        except Exception as e:
            if config.DEBUG_MODE:
                print(f"⚠️  Error during comparison analysis: {e}")
                import traceback
                traceback.print_exc()
            return None
    
    def _print_summary(self, top_stocks, scan_stats, reports):
        """Print a summary of results to console"""
        print(f"📊 SCAN STATISTICS:")
        print(f"  • Stocks Scanned: {scan_stats['total_scanned']}")
        print(f"  • Passed Filters: {scan_stats['passed_filters']}")
        print(f"  • Failed Filters: {scan_stats['failed_filters']}")
        print(f"  • Errors: {scan_stats['errors']}")
        print(f"  • Scan Duration: {scan_stats['scan_time']}")
        print()
        
        if top_stocks:
            print(f"🎯 TOP {len(top_stocks)} OPPORTUNITIES:")
            print()
            print(f"{'#':<4} {'Ticker':<8} {'Name':<30} {'Score':<8} {'Rating':<12} {'Potential':<12}")
            print("-" * 80)
            
            for rank, stock in enumerate(top_stocks[:10], 1):  # Show top 10 in console
                name = stock['name'][:28] + '..' if len(stock['name']) > 30 else stock['name']
                print(f"{rank:<4} {stock['ticker']:<8} {name:<30} "
                      f"{stock['total_score']:<8.1f} {stock['rating']:<12} "
                      f"{stock['potential_return']:<12}")
            
            if len(top_stocks) > 10:
                print(f"\n... and {len(top_stocks) - 10} more (see full report)")
        
        print()
        print("📄 REPORTS GENERATED:")
        for report in reports:
            print(f"  • {report}")
        
        print()
        print("💡 TIP: Open the HTML report in your browser for best viewing experience")
        print()
        print(config.DISCLAIMER)
        print()
    
    def _format_duration(self, seconds):
        """Format duration in human-readable format"""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            minutes = seconds / 60
            return f"{minutes:.1f}m"
        else:
            hours = seconds / 3600
            return f"{hours:.1f}h"


def main():
    """Main entry point"""
    print()
    print(f"Starting scan at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    if config.TEST_MODE:
        print("WARNING: Running in TEST MODE (limited stocks)")
        print(f"  Only scanning first {config.TEST_STOCK_COUNT} stocks")
        print()
    
    # Create and run analyzer
    analyzer = StockAnalyzer()
    analyzer.run()
    
    print()
    print("Scan completed successfully! 🎉")
    print()


if __name__ == "__main__":
    main()
