"""Quick check of automation health and scan coverage"""
import sqlite3
from datetime import datetime, timedelta

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

# Get scan dates
c.execute("SELECT DISTINCT scan_date FROM predictions WHERE scan_date LIKE '2026-02%' ORDER BY scan_date")
scan_dates = set(r[0] for r in c.fetchall())
print(f"=== SCAN DATES IN FEB 2026 ({len(scan_dates)} days) ===")

today = datetime(2026, 2, 27)
start = datetime(2026, 2, 1)
d = start
missing = []
while d <= today:
    if d.weekday() < 5:
        ds = d.strftime('%Y-%m-%d')
        if ds in scan_dates:
            print(f"  {ds} ({d.strftime('%a')}) - OK")
        else:
            print(f"  {ds} ({d.strftime('%a')}) - MISSING")
            missing.append(ds)
    d += timedelta(days=1)

print(f"\nMissing weekdays: {len(missing)}")

# Outcome tracking
print("\n=== OUTCOME TRACKING ===")
c.execute('SELECT COUNT(*) FROM predictions')
total = c.fetchone()[0]
c.execute('SELECT COUNT(*) FROM predictions WHERE correct_1w IS NOT NULL')
print(f"  1-week outcomes: {c.fetchone()[0]} / {total}")
c.execute('SELECT COUNT(*) FROM predictions WHERE correct_1m IS NOT NULL')
print(f"  1-month outcomes: {c.fetchone()[0]} / {total}")
c.execute('SELECT COUNT(*) FROM predictions WHERE last_updated IS NOT NULL')
print(f"  Ever price-updated: {c.fetchone()[0]} / {total}")
c.execute('SELECT MAX(last_updated) FROM predictions')
print(f"  Last price update: {c.fetchone()[0]}")

# Check latest batch_results JSON files
print("\n=== LATEST SCAN FILES ===")
from pathlib import Path
batch_dir = Path(__file__).parent.parent / 'batch_results'
if batch_dir.exists():
    files = sorted(batch_dir.glob('scan_*.json'), key=lambda x: x.stat().st_mtime, reverse=True)
    for f in files[:10]:
        import json
        try:
            with open(f) as fh:
                data = json.load(fh)
            count = len(data) if isinstance(data, list) else len(data.get('stocks', []))
            print(f"  {f.name} - {count} stocks")
        except:
            print(f"  {f.name} - (error reading)")

conn.close()
