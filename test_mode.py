"""
Test Mode Scanner - Works Even When Markets Are Closed
Pulls historical data to demonstrate the system
"""

import sys
from data_sources.data_fetcher import DataFetcher
from stock_analyzer import StockAnalyzer
from reporter import Reporter
from datetime import datetime

def run_test_scan():
    """Run a quick test scan with a small sample of stocks"""
    
    print()
    print("=" * 100)
    print(" " * 30 + "QUANTUM STOCK ANALYZER - TEST MODE")
    print(" " * 25 + "Demonstrating System with Sample Stocks")
    print("=" * 100)
    print()
    print("NOTE: This test uses historical data and works even when markets are closed.")
    print()
    
    # Sample of well-known tickers for testing
    test_tickers = [
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA',  # Big tech
        'AMD', 'NVDA', 'INTC', 'META', 'NFLX',     # More tech
        'JPM', 'BAC', 'WFC', 'GS', 'C',            # Banks
        'PFE', 'JNJ', 'MRNA', 'ABBV', 'LLY',       # Healthcare
        'F', 'GM', 'NIO', 'RIVN', 'LCID'           # Auto/EV
    ]
    
    print(f"Testing with {len(test_tickers)} sample stocks...")
    print()
    
    # Initialize analyzer
    analyzer = StockAnalyzer(batch_mode=True, batch_name="test_run")
    
    # Analyze stocks
    qualified_stocks = []
    
    for i, ticker in enumerate(test_tickers, 1):
        print(f"[{i}/{len(test_tickers)}] Analyzing {ticker}...", end=' ')
        
        try:
            result = analyzer.analyze_stock(ticker)
            if result and result.get('qualified', False):
                qualified_stocks.append(result)
                print(f"[OK] Score: {result.get('final_score', 0):.1f}")
            else:
                print("[SKIP]")
        except Exception as e:
            print(f"[ERROR] {e}")
    
    print()
    print("=" * 100)
    print(f"Test Complete: {len(qualified_stocks)}/{len(test_tickers)} stocks qualified")
    print("=" * 100)
    print()
    
    if qualified_stocks:
        # Generate report
        reporter = Reporter()
        report_files = reporter.generate_report(qualified_stocks)
        
        print("Reports Generated:")
        for report_type, filepath in report_files.items():
            print(f"  - {report_type.upper()}: {filepath}")
        
        print()
        print("=" * 100)
        print("TOP 5 PICKS FROM TEST:")
        print("=" * 100)
        
        for i, stock in enumerate(qualified_stocks[:5], 1):
            print(f"\n{i}. {stock['ticker']} - {stock.get('name', 'N/A')}")
            print(f"   Score: {stock.get('final_score', 0):.1f}/100")
            print(f"   Current Price: ${stock.get('current_price', 0):.2f}")
            print(f"   Predicted Return: {stock.get('predicted_return', 0):.1f}%")
            print(f"   Reason: {stock.get('recommendation_reason', 'N/A')}")
        
        print()
        print("=" * 100)
        print("You can now:")
        print("  1. Open the HTML report in your browser")
        print("  2. View results in the dashboard (Reports tab)")
        print("  3. Run a full scan tomorrow during market hours (9:30 AM - 4:00 PM EST)")
        print("=" * 100)
        print()
    else:
        print("No stocks qualified in this test run.")
        print("This is normal - try running during market hours for live data.")
        print()

if __name__ == "__main__":
    run_test_scan()
