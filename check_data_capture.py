"""Check recent predictions for new data fields"""
import sqlite3

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

# Check data gaps BEFORE and AFTER
print("="*60)
print("DATA CAPTURE STATUS")
print("="*60)

c.execute('SELECT COUNT(*) FROM predictions')
total = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE sector IS NOT NULL')
has_sector = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE rsi IS NOT NULL')
has_rsi = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE volume_ratio IS NOT NULL')
has_vol = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE market_cap IS NOT NULL')
has_mcap = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE vix_level IS NOT NULL')
has_vix = c.fetchone()[0]

print(f"\nTotal predictions: {total}")
print(f"Has sector: {has_sector} ({100*has_sector/total:.0f}%)")
print(f"Has RSI: {has_rsi} ({100*has_rsi/total:.0f}%)")
print(f"Has volume_ratio: {has_vol} ({100*has_vol/total:.0f}%)")
print(f"Has market_cap: {has_mcap} ({100*has_mcap/total:.0f}%)")
print(f"Has VIX: {has_vix} ({100*has_vix/total:.0f}%)")

# Show most recent predictions
print("\n" + "="*60)
print("MOST RECENT PREDICTIONS (newest first)")
print("="*60)

c.execute('''
    SELECT id, ticker, scan_date, sector, rsi, volume_ratio, market_cap 
    FROM predictions 
    ORDER BY id DESC 
    LIMIT 10
''')

print(f"{'ID':>5} | {'TICKER':6} | {'DATE':10} | {'SECTOR':15} | {'RSI':>5} | {'VOL':>5} | MCAP")
print("-"*70)
for row in c.fetchall():
    id_, ticker, date, sector, rsi, vol, mcap = row
    print(f"{id_:5d} | {ticker:6} | {date:10} | {str(sector)[:15]:15} | {str(rsi)[:5]:>5} | {str(vol)[:5]:>5} | {mcap or 'N/A'}")

conn.close()
