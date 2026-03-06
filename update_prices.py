"""Update prices for recent predictions so they can be used for ML learning"""
import sqlite3
import yfinance as yf
from datetime import datetime, timedelta

print("=" * 60)
print("UPDATING PRICES FOR RECENT PREDICTIONS")
print("=" * 60)

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

# Get predictions that need price updates (has scan_price, missing price_1w)
c.execute('''
    SELECT id, ticker, scan_date, scan_price 
    FROM predictions 
    WHERE scan_price IS NOT NULL 
    AND price_1w IS NULL
    AND scan_date >= '2026-01-25'
    ORDER BY scan_date
''')

to_update = c.fetchall()
print(f"\nPredictions needing price update: {len(to_update)}")

if not to_update:
    print("All predictions already have prices!")
    conn.close()
    exit()

# Group by ticker to minimize API calls
ticker_map = {}
for id, ticker, scan_date, scan_price in to_update:
    if ticker not in ticker_map:
        ticker_map[ticker] = []
    ticker_map[ticker].append((id, scan_date, scan_price))

print(f"Unique tickers: {len(ticker_map)}")
print("\nFetching current prices...")

updated = 0
errors = 0

for i, (ticker, records) in enumerate(ticker_map.items()):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="1mo")
        
        if hist.empty:
            errors += 1
            continue
        
        current_price = hist['Close'].iloc[-1]
        
        for id, scan_date, scan_price in records:
            # Calculate if this is a win (>5% gain)
            return_pct = ((current_price - scan_price) / scan_price) * 100 if scan_price else 0
            is_win = 1 if return_pct >= 5 else (0 if return_pct <= -5 else None)
            
            # Calculate days since scan
            scan_dt = datetime.strptime(scan_date, '%Y-%m-%d')
            days_elapsed = (datetime.now() - scan_dt).days
            
            # Update price_1w if at least 7 days old
            if days_elapsed >= 7:
                c.execute('''
                    UPDATE predictions 
                    SET price_1w = ?, correct_1w = ?, last_updated = ?
                    WHERE id = ?
                ''', (current_price, is_win, datetime.now().isoformat(), id))
                updated += 1
            
            # Update price_1m if at least 30 days old
            if days_elapsed >= 30:
                c.execute('''
                    UPDATE predictions 
                    SET price_1m = ?, correct_1m = ?
                    WHERE id = ?
                ''', (current_price, is_win, id))
        
        if (i + 1) % 20 == 0:
            print(f"  Progress: {i+1}/{len(ticker_map)} tickers")
            conn.commit()
            
    except Exception as e:
        errors += 1

conn.commit()
conn.close()

print(f"\n✅ Updated {updated} predictions")
print(f"❌ Errors: {errors}")
print("\nNow run 'Analyze Combos' in ML Analyzer to learn from this data!")
