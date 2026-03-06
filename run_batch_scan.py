"""
Run Stock Scanner in Batch Mode
Scans all stocks in alphabetical batches, then merges results
"""

import sys
import time
from datetime import datetime
from main import StockAnalyzer
from batch_scanner import BatchScanner
from data_fetcher import DataFetcher
from reporter import Reporter
from performance_tracker import PerformanceTracker
import config


def run_batch_scan():
    """Run complete batch scan: split → scan → merge → report"""
    
    print()
    print("=" * 80)
    print(" " * 20 + "BATCH STOCK SCANNER")
    print("=" * 80)
    print(f"\nStarting batch scan at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Step 1: Get full ticker universe
    print("[LIST] STEP 1: Gathering full stock universe...")
    data_fetcher = DataFetcher()
    all_tickers = data_fetcher.get_stock_universe()
    
    if not all_tickers:
        print("[ERROR] No tickers found. Exiting.")
        return
    
    print(f"[OK] Total tickers to scan: {len(all_tickers)}")
    print()
    
    # Step 2: Split into batches
    print("[BOX] STEP 2: Splitting into alphabetical batches...")
    batch_scanner = BatchScanner()
    batches = batch_scanner.split_tickers_by_letter(all_tickers, letters_per_batch=5)
    
    print(f"[OK] Created {len(batches)} batches:")
    for batch_name, tickers in batches.items():
        print(f"  • {batch_name}: {len(tickers)} tickers")
    print()
    
    # Step 3: Scan each batch
    print("[SEARCH] STEP 3: Scanning batches...")
    print()
    
    batch_files = []
    for batch_name, batch_tickers in batches.items():
        print(f"\n{'=' * 80}")
        print(f" " * 25 + f"SCANNING BATCH {batch_name}")
        print(f"{'=' * 80}\n")
        
        try:
            # Create analyzer for this batch
            analyzer = StockAnalyzer(batch_mode=True, batch_name=batch_name)
            
            # Override get_stock_universe to return only this batch
            analyzer.data_fetcher.get_stock_universe = lambda: batch_tickers
            
            # Run scan for this batch
            analyzer.run()
            
            # Find the batch result file
            latest_batch = sorted(batch_scanner.batch_dir.glob(f"batch_{batch_name}_*.json"))[-1]
            batch_files.append(latest_batch)
            
            print(f"\n[OK] Batch {batch_name} completed")
            
            # Small delay between batches
            time.sleep(2)
            
        except Exception as e:
            print(f"\n[X] Error in batch {batch_name}: {e}")
            if config.DEBUG_MODE:
                import traceback
                traceback.print_exc()
            continue
    
    # Step 4: Merge all batch results
    print()
    print("=" * 80)
    print(" " * 25 + "MERGING RESULTS")
    print("=" * 80)
    print()
    
    if not batch_files:
        print("[ERROR] No batch results to merge. Exiting.")
        return
    
    merged_stocks, merged_stats = batch_scanner.merge_batch_results(batch_files)
    
    if not merged_stocks:
        print("[ERROR] No qualified stocks found across all batches.")
        return
    
    # Step 5: Generate final report
    print()
    print("=" * 80)
    print(" " * 25 + "GENERATING FINAL REPORT")
    print("=" * 80)
    print()
    
    reporter = Reporter()
    
    # Calculate scan time from first to last batch
    total_scan_time = merged_stats.get('scan_time', 'N/A')
    
    final_stats = {
        'total_scanned': merged_stats['total_scanned'],
        'passed_filters': merged_stats['passed_filters'],
        'failed_filters': merged_stats['failed_filters'],
        'errors': merged_stats['errors'],
        'scan_time': f"Batched scan ({merged_stats['batches_processed']} batches)"
    }
    
    reports = reporter.generate_reports(merged_stocks, final_stats)
    
    # Log predictions for future validation
    print()
    print("=" * 80)
    print(" " * 25 + "LOGGING PREDICTIONS")
    print("=" * 80)
    print()
    
    tracker = PerformanceTracker()
    tracker.log_batch_predictions(merged_stocks, report_type='standard')
    
    # Print summary
    print()
    print("=" * 80)
    print(" " * 25 + "SCAN COMPLETE!")
    print("=" * 80)
    print()
    print(f"[REPORT] FINAL STATISTICS:")
    print(f"  • Total Stocks Scanned: {final_stats['total_scanned']}")
    print(f"  • Qualified Opportunities: {final_stats['passed_filters']}")
    print(f"  • Failed Filters: {final_stats['failed_filters']}")
    print(f"  • Errors: {final_stats['errors']}")
    print(f"  • Batches Processed: {merged_stats['batches_processed']}")
    print()
    print(f"[TROPHY] TOP {min(10, len(merged_stocks))} OPPORTUNITIES:")
    print()
    print(f"{'#':<4} {'Ticker':<8} {'Name':<30} {'Score':<8} {'Rating':<12} {'Potential':<12}")
    print("-" * 80)
    
    for rank, stock in enumerate(merged_stocks[:10], 1):
        name = stock['name'][:28] + '..' if len(stock['name']) > 30 else stock['name']
        print(f"{rank:<4} {stock['ticker']:<8} {name:<30} "
              f"{stock['total_score']:<8.1f} {stock['rating']:<12} "
              f"{stock['potential_return']:<12}")
    
    if len(merged_stocks) > 10:
        print(f"\n... and {len(merged_stocks) - 10} more (see full report)")
    
    print()
    print("[FILE] REPORTS GENERATED:")
    for report in reports:
        print(f"  • {report}")
    
    print()
    print("[TIP] TIP: Open the HTML report in your browser for best viewing experience")
    print()
    print(config.DISCLAIMER)
    print()


if __name__ == "__main__":
    run_batch_scan()
