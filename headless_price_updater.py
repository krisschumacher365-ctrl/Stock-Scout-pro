#!/usr/bin/env python3
"""
Headless Price Updater - Updates prediction outcomes without GUI.

Extracts the price update logic from prediction_tracker.py and runs it
as a standalone CLI script suitable for Windows Task Scheduler.

Usage:
    python headless_price_updater.py              # Update all batches
    python headless_price_updater.py --recent 7   # Only batches from last 7 days
    python headless_price_updater.py --batch 105   # Update specific batch
"""

import sys
import os
import io
import sqlite3
import json
import time
import argparse
from datetime import datetime, timedelta
from pathlib import Path

# Fix Windows encoding
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

try:
    import yfinance as yf
except ImportError:
    print("[ERR] yfinance not installed. Run: pip install yfinance")
    sys.exit(1)

# Log setup
LOG_DIR = Path(__file__).parent / "automation_logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "price_updater.log"

DB_PATH = Path(__file__).parent / "predictions.db"


def log(msg):
    """Log to console and file."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")


def update_batch_prices(batch_id, db_path):
    """Update prices for a single batch — core logic from prediction_tracker.py"""
    conn = sqlite3.connect(str(db_path))
    c = conn.cursor()

    c.execute('''
        SELECT id, ticker, scan_date, scan_price, verdict,
               price_1w, price_1m, price_3m, price_6m
        FROM predictions WHERE batch_id = ?
    ''', (batch_id,))

    predictions = c.fetchall()
    now = datetime.now()
    updated = 0
    errors = 0

    for row in predictions:
        pred_id, ticker, scan_date, scan_price, verdict = row[:5]
        existing_1w, existing_1m, existing_3m, existing_6m = row[5:9]

        try:
            stock = yf.Ticker(ticker)
            scan_dt = datetime.fromisoformat(scan_date)
            days_elapsed = (now - scan_dt).days

            # Fetch historical data from scan date to now
            hist = stock.history(
                start=scan_dt.strftime('%Y-%m-%d'),
                end=(now + timedelta(days=1)).strftime('%Y-%m-%d')
            )

            if hist is None or hist.empty or 'Close' not in hist.columns:
                # Fallback to current price only
                info = stock.info
                current_price = info.get('currentPrice') or info.get('regularMarketPrice')
                if current_price:
                    c.execute("UPDATE predictions SET current_price = ?, last_updated = ? WHERE id = ?",
                              (current_price, now.isoformat(), pred_id))
                    updated += 1
                time.sleep(0.15)
                continue

            # Build price history JSON
            price_history = {}
            for date, row_data in hist.iterrows():
                day_num = (date.to_pydatetime().replace(tzinfo=None) - scan_dt).days
                if day_num >= 0:
                    price_history[day_num] = round(float(row_data['Close']), 2)

            current_price = float(hist.iloc[-1]['Close'])

            is_bullish = verdict and any(x in verdict for x in ['BUY', '\U0001f680', '\U0001f4c8'])
            is_bearish = verdict and any(x in verdict for x in ['AVOID', 'CAUTION', '\U0001f6d1', '\u26a0\ufe0f'])

            updates = {
                'current_price': current_price,
                'last_updated': now.isoformat(),
                'price_history': json.dumps(price_history)
            }

            # Calculate peak metrics within timeframes
            def calc_peak_in_range(start_day, end_day):
                prices_in_range = {d: p for d, p in price_history.items()
                                   if start_day <= d <= end_day}
                if not prices_in_range:
                    return None, None, None
                max_day = max(prices_in_range.keys(), key=lambda d: prices_in_range[d])
                max_price = prices_in_range[max_day]
                max_gain = ((max_price - scan_price) / scan_price) * 100
                return max_price, max_gain, max_day

            # 1 Week (days 0-7)
            if days_elapsed >= 7:
                max_price_1w, max_gain_1w, days_to_peak_1w = calc_peak_in_range(0, 7)
                if max_price_1w:
                    updates['max_price_1w'] = max_price_1w
                    updates['max_gain_1w'] = max_gain_1w
                    updates['days_to_peak_1w'] = days_to_peak_1w

                if existing_1w is None:
                    price_at_1w = price_history.get(7) or price_history.get(6) or price_history.get(8)
                    if price_at_1w:
                        updates['price_1w'] = price_at_1w
                        price_change_1w = ((price_at_1w - scan_price) / scan_price) * 100
                        if is_bullish:
                            updates['correct_1w'] = 1 if price_change_1w >= 2 else 0
                        elif is_bearish:
                            updates['correct_1w'] = 1 if price_change_1w <= -2 else 0

            # 1 Month (days 0-30)
            if days_elapsed >= 30:
                max_price_1m, max_gain_1m, days_to_peak_1m = calc_peak_in_range(0, 30)
                if max_price_1m:
                    updates['max_price_1m'] = max_price_1m
                    updates['max_gain_1m'] = max_gain_1m
                    updates['days_to_peak_1m'] = days_to_peak_1m
                    price_at_30 = price_history.get(30) or price_history.get(29) or price_history.get(31)
                    if price_at_30 and max_price_1m > 0:
                        updates['peak_drawdown_1m'] = ((price_at_30 - max_price_1m) / max_price_1m) * 100

                if existing_1m is None:
                    price_at_1m = price_history.get(30) or price_history.get(29) or price_history.get(31)
                    if price_at_1m:
                        updates['price_1m'] = price_at_1m
                        price_change_1m = ((price_at_1m - scan_price) / scan_price) * 100
                        if is_bullish:
                            updates['correct_1m'] = 1 if price_change_1m >= 2 else 0
                        elif is_bearish:
                            updates['correct_1m'] = 1 if price_change_1m <= -2 else 0

            # 3 Months
            if days_elapsed >= 90 and existing_3m is None:
                price_at_3m = price_history.get(90) or price_history.get(89) or price_history.get(91)
                if price_at_3m:
                    updates['price_3m'] = price_at_3m
                    price_change_3m = ((price_at_3m - scan_price) / scan_price) * 100
                    if is_bullish:
                        updates['correct_3m'] = 1 if price_change_3m >= 2 else 0
                    elif is_bearish:
                        updates['correct_3m'] = 1 if price_change_3m <= -2 else 0

            # 6 Months
            if days_elapsed >= 180 and existing_6m is None:
                price_at_6m = price_history.get(180) or price_history.get(179) or price_history.get(181)
                if price_at_6m:
                    updates['price_6m'] = price_at_6m
                    price_change_6m = ((price_at_6m - scan_price) / scan_price) * 100
                    if is_bullish:
                        updates['correct_6m'] = 1 if price_change_6m >= 2 else 0
                    elif is_bearish:
                        updates['correct_6m'] = 1 if price_change_6m <= -2 else 0

            set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
            c.execute(f"UPDATE predictions SET {set_clause} WHERE id = ?",
                      list(updates.values()) + [pred_id])
            updated += 1

            time.sleep(0.15)

        except Exception as e:
            errors += 1

    conn.commit()
    conn.close()

    # Update news prices if available
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from macro_news_scorer import MacroNewsScorer
        scorer = MacroNewsScorer()
        news_updated = scorer.update_stock_news_prices()
        if news_updated > 0:
            log(f"  Updated prices for {news_updated} news events")
    except Exception:
        pass

    return updated, errors, len(predictions)


def main():
    parser = argparse.ArgumentParser(description="Headless Price Updater for Predictions Tracker")
    parser.add_argument('--recent', type=int, default=None,
                        help='Only update batches from last N days (default: all)')
    parser.add_argument('--batch', type=int, default=None,
                        help='Update a specific batch ID')
    parser.add_argument('--needs-outcome', action='store_true',
                        help='Only update predictions that still need outcome data (1w/1m milestones)')

    args = parser.parse_args()

    if not DB_PATH.exists():
        log(f"[ERR] Database not found: {DB_PATH}")
        sys.exit(1)

    print()
    print("=" * 60)
    print("         HEADLESS PRICE UPDATER")
    print(f"         Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print()

    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()

    if args.batch:
        # Single batch
        batch_ids = [args.batch]
        log(f"Updating batch #{args.batch}")
    elif args.needs_outcome:
        # Only batches with predictions that still need milestone prices
        c.execute('''
            SELECT DISTINCT b.id FROM batches b
            JOIN predictions p ON p.batch_id = b.id
            WHERE (p.price_1w IS NULL AND julianday('now') - julianday(p.scan_date) >= 7)
               OR (p.price_1m IS NULL AND julianday('now') - julianday(p.scan_date) >= 30)
               OR (p.price_3m IS NULL AND julianday('now') - julianday(p.scan_date) >= 90)
            ORDER BY b.scan_datetime ASC
        ''')
        batch_ids = [row[0] for row in c.fetchall()]
        log(f"Found {len(batch_ids)} batches needing outcome updates")
    elif args.recent:
        # Recent batches only
        cutoff = (datetime.now() - timedelta(days=args.recent)).isoformat()
        c.execute("SELECT id FROM batches WHERE scan_datetime >= ? ORDER BY scan_datetime ASC", (cutoff,))
        batch_ids = [row[0] for row in c.fetchall()]
        log(f"Found {len(batch_ids)} batches from last {args.recent} days")
    else:
        # All batches, oldest first (they need milestones most urgently)
        c.execute("SELECT id FROM batches ORDER BY scan_datetime ASC")
        batch_ids = [row[0] for row in c.fetchall()]
        log(f"Updating ALL {len(batch_ids)} batches")

    conn.close()

    if not batch_ids:
        log("No batches to update.")
        sys.exit(0)

    total_updated = 0
    total_errors = 0
    total_predictions = 0
    start_time = time.time()

    for i, batch_id in enumerate(batch_ids):
        log(f"Batch #{batch_id} ({i+1}/{len(batch_ids)})...")
        updated, errors, count = update_batch_prices(batch_id, DB_PATH)
        total_updated += updated
        total_errors += errors
        total_predictions += count
        if errors > 0:
            log(f"  {updated}/{count} updated, {errors} errors")

    elapsed = time.time() - start_time
    minutes = elapsed / 60

    print()
    log("=" * 50)
    log("PRICE UPDATE COMPLETE")
    log(f"  Batches processed: {len(batch_ids)}")
    log(f"  Predictions updated: {total_updated}/{total_predictions}")
    if total_errors > 0:
        log(f"  Errors: {total_errors}")
    log(f"  Time: {minutes:.1f} minutes")
    log("=" * 50)

    # Quick stats on outcomes
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1w IS NOT NULL")
    has_1w = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1m IS NOT NULL")
    has_1m = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM predictions")
    total = c.fetchone()[0]
    conn.close()

    log(f"\nOutcome coverage: {has_1w}/{total} have 1W, {has_1m}/{total} have 1M")

    sys.exit(0)


if __name__ == "__main__":
    main()
