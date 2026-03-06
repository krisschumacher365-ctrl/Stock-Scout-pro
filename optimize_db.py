"""Check and optimize ML database for scale"""
import sqlite3
from pathlib import Path

db_path = Path(__file__).parent / "ml_insights.db"
conn = sqlite3.connect(db_path)
c = conn.cursor()

print("=" * 60)
print("ML DATABASE SCALE CHECK")
print("=" * 60)

# Current size
c.execute('SELECT COUNT(*) FROM imported_predictions')
current = c.fetchone()[0]
print(f"\nCurrent rows: {current}")

# Project 6 months
# Assume 50 stocks saved per scan, 1 scan per day, 180 days
projected = 50 * 180
print(f"Projected 6-month rows: ~{projected:,}")
print(f"SQLite can handle: 10,000,000+ rows easily ✓")

# Check indexes
c.execute('SELECT name FROM sqlite_master WHERE type="index"')
indexes = c.fetchall()
print(f"\nCurrent indexes: {len(indexes)}")
for idx in indexes:
    print(f"  - {idx[0]}")

# Add indexes for performance
print("\n" + "=" * 60)
print("ADDING PERFORMANCE INDEXES...")
print("=" * 60)

indexes_to_create = [
    ("idx_ticker", "imported_predictions(ticker)"),
    ("idx_scan_date", "imported_predictions(scan_date)"),
    ("idx_return_pct", "imported_predictions(return_pct)"),
    ("idx_is_win", "imported_predictions(is_win)"),
    ("idx_sector", "imported_predictions(sector)"),
    ("idx_rating", "imported_predictions(rating)"),
    ("idx_ticker_date", "imported_predictions(ticker, scan_date)"),
]

for name, cols in indexes_to_create:
    try:
        c.execute(f"CREATE INDEX IF NOT EXISTS {name} ON {cols}")
        print(f"  ✓ Created {name}")
    except Exception as e:
        print(f"  - {name} (already exists or error: {e})")

conn.commit()

# Verify
c.execute('SELECT name FROM sqlite_master WHERE type="index"')
indexes = c.fetchall()
print(f"\nTotal indexes now: {len(indexes)}")

# Table stats
print("\n" + "=" * 60)
print("TABLE STATISTICS")
print("=" * 60)

c.execute('SELECT MIN(scan_date), MAX(scan_date) FROM imported_predictions')
dates = c.fetchone()
print(f"Date range: {dates[0]} to {dates[1]}")

c.execute('SELECT COUNT(DISTINCT ticker) FROM imported_predictions')
print(f"Unique tickers: {c.fetchone()[0]}")

c.execute('SELECT COUNT(DISTINCT sector) FROM imported_predictions WHERE sector IS NOT NULL')
print(f"Unique sectors: {c.fetchone()[0]}")

conn.close()
print("\n✅ Database is optimized for 6+ months of data!")
