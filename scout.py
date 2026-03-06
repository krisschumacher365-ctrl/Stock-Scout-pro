"""
Stock Scout - Unified Command Center
Finds obscure stocks, analyzes breakouts, assesses risk
One command to rule them all
"""

import sys
import json
from pathlib import Path
from datetime import datetime

from cache_updater import CacheUpdater
from breakout_hunter import BreakoutHunter
from ai_analyst import AIAnalyst, SmartAnalyzer


def print_header(title):
    print("\n" + "="*70)
    print(" " * ((70 - len(title)) // 2) + title)
    print("="*70)


def quick_hunt(count=30):
    """Quick hunt for breakout candidates"""
    print_header("BREAKOUT HUNT")
    hunter = BreakoutHunter()
    return hunter.hunt(max_stocks=count, min_breakout_score=20)


def deep_scan(ticker):
    """Deep analysis of a single stock"""
    print_header(f"DEEP SCAN: {ticker}")
    
    analyzer = SmartAnalyzer()
    return analyzer.analyze_stock_live(ticker)


def discover_hidden_gems(max_price=10, max_mcap=500e6, count=20):
    """Find truly obscure small-caps"""
    print_header("HIDDEN GEMS DISCOVERY")
    
    hunter = BreakoutHunter()
    
    # Find small stocks
    discoveries = hunter.discover_small_caps(
        min_price=0.50, 
        max_price=max_price, 
        max_market_cap=max_mcap
    )
    
    print(f"\nAnalyzing top {count} candidates...")
    
    results = []
    for stock in discoveries[:count]:
        ticker = stock['ticker']
        try:
            analysis = hunter.full_analysis(ticker)
            bs = analysis.get('breakout', {}).get('breakout_score', 0)
            rs = analysis.get('risk', {}).get('risk_score', 0)
            
            # Only include if decent breakout potential
            if bs >= 15:
                results.append(analysis)
                rec = analysis.get('recommendation', 'N/A')
                print(f"  ✓ {ticker}: Breakout={bs}, Risk={rs}, {rec}")
        except Exception as e:
            print(f"  ✗ {ticker}: {e}")
    
    # Sort by net score
    results.sort(key=lambda x: x.get('net_score', 0), reverse=True)
    
    print_header("TOP HIDDEN GEMS")
    for i, r in enumerate(results[:10], 1):
        t = r['ticker']
        bs = r.get('breakout', {}).get('breakout_score', 0)
        rs = r.get('risk', {}).get('risk_score', 0)
        rec = r.get('recommendation', 'N/A')
        print(f"{i}. {t}: Breakout={bs}, Risk={rs} → {rec}")
    
    return results


def refresh_and_hunt(refresh_count=30, hunt_count=30):
    """Refresh data then hunt for breakouts"""
    print_header("REFRESH + HUNT")
    
    # Step 1: Refresh cache
    print("\n📊 Refreshing cached data...")
    updater = CacheUpdater()
    updater.quick_update(refresh_count)
    
    # Step 2: Hunt
    print("\n🎯 Hunting for breakouts...")
    return quick_hunt(hunt_count)


def daily_report():
    """Generate daily analysis report"""
    print_header("DAILY STOCK REPORT")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    hunter = BreakoutHunter()
    
    # 1. Discover stocks
    print("\n[1/4] Discovering stocks...")
    discoveries = hunter.discover_small_caps()
    print(f"  Found {len(discoveries)} candidates")
    
    # 2. Analyze top candidates
    print("\n[2/4] Analyzing top 40 candidates...")
    results = []
    for stock in discoveries[:40]:
        try:
            analysis = hunter.full_analysis(stock['ticker'])
            if analysis.get('breakout', {}).get('breakout_score', 0) >= 20:
                results.append(analysis)
        except:
            pass
    
    results.sort(key=lambda x: x.get('net_score', 0), reverse=True)
    
    # 3. Categorize results
    print("\n[3/4] Categorizing results...")
    
    strong_buys = [r for r in results if r.get('recommendation') == 'STRONG_BUY']
    buys = [r for r in results if r.get('recommendation') == 'BUY']
    watch = [r for r in results if r.get('recommendation') == 'WATCH']
    avoid = [r for r in results if r.get('recommendation') == 'AVOID']
    
    # 4. Print report
    print("\n[4/4] Generating report...\n")
    
    print("=" * 70)
    print("  🚀 STRONG BUY")
    print("=" * 70)
    for r in strong_buys[:5]:
        _print_stock_summary(r)
    
    if not strong_buys:
        print("  None found\n")
    
    print("=" * 70)
    print("  📈 BUY")
    print("=" * 70)
    for r in buys[:5]:
        _print_stock_summary(r)
    
    if not buys:
        print("  None found\n")
    
    print("=" * 70)
    print("  👁️ WATCH LIST")
    print("=" * 70)
    for r in watch[:5]:
        _print_stock_summary(r)
    
    print("=" * 70)
    print("  ⚠️ HIGH RISK / AVOID")
    print("=" * 70)
    for r in avoid[:3]:
        _print_stock_summary(r)
    
    # Save report
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    report_file = Path("breakout_alerts") / f"daily_report_{timestamp}.json"
    
    with open(report_file, 'w') as f:
        json.dump({
            'date': timestamp,
            'strong_buys': strong_buys,
            'buys': buys,
            'watch': watch,
            'avoid': avoid
        }, f, indent=2, default=str)
    
    print(f"\n💾 Report saved: {report_file}")
    
    return results


def _print_stock_summary(r):
    """Print a single stock summary"""
    ticker = r['ticker']
    bs = r.get('breakout', {}).get('breakout_score', 0)
    rs = r.get('risk', {}).get('risk_score', 0)
    ns = r.get('net_score', 0)
    price = r.get('breakout', {}).get('price', 0)
    
    signals = r.get('breakout', {}).get('signals', [])
    risks = r.get('risk', {}).get('risk_factors', [])
    
    print(f"\n  {ticker} @ ${price:.2f}")
    print(f"  Breakout: {bs} | Risk: {rs} | Net: {ns:.1f}")
    
    if signals:
        print(f"  Signals: {'; '.join(signals[:2])}")
    if risks:
        print(f"  Risks: {'; '.join(risks[:2])}")
    print()


def main():
    """Interactive command center"""
    print_header("STOCK SCOUT COMMAND CENTER")
    
    print("""
  COMMANDS:
  
  1. quick     - Quick breakout hunt (30 stocks)
  2. deep      - Deep analysis of single stock
  3. gems      - Find hidden gems (obscure small-caps)
  4. refresh   - Refresh data + hunt
  5. daily     - Full daily report
  6. ask       - Ask AI about stocks (requires API key)
  
  Or type a ticker symbol to analyze it directly.
""")
    
    while True:
        try:
            cmd = input("\n> ").strip().lower()
            
            if cmd in ['q', 'quit', 'exit']:
                break
            elif cmd == 'quick' or cmd == '1':
                quick_hunt()
            elif cmd == 'deep' or cmd == '2':
                ticker = input("  Ticker: ").upper().strip()
                deep_scan(ticker)
            elif cmd == 'gems' or cmd == '3':
                discover_hidden_gems()
            elif cmd == 'refresh' or cmd == '4':
                refresh_and_hunt()
            elif cmd == 'daily' or cmd == '5':
                daily_report()
            elif cmd == 'ask' or cmd == '6':
                question = input("  Question: ").strip()
                ai = AIAnalyst()
                ai.ask(question)
            elif len(cmd) <= 5 and cmd.isalpha():
                # Assume it's a ticker
                deep_scan(cmd.upper())
            else:
                print("  Unknown command. Type 'quick', 'deep', 'gems', 'refresh', 'daily', or a ticker.")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"  Error: {e}")
    
    print("\n  Goodbye!")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Command line mode
        cmd = sys.argv[1].lower()
        
        if cmd == 'quick':
            quick_hunt()
        elif cmd == 'daily':
            daily_report()
        elif cmd == 'gems':
            discover_hidden_gems()
        elif cmd == 'refresh':
            refresh_and_hunt()
        elif len(cmd) <= 5:
            deep_scan(cmd.upper())
        else:
            print("Usage: python scout.py [quick|daily|gems|refresh|TICKER]")
    else:
        # Interactive mode
        main()
