"""Quick system check for Stock Scout ML"""
import sqlite3
from pathlib import Path

print("=" * 50)
print("  STOCK SCOUT SYSTEM CHECK")
print("=" * 50)
print()

# Check predictions.db
db1 = Path("predictions.db")
print(f"predictions.db exists: {db1.exists()}")
if db1.exists():
    conn = sqlite3.connect(db1)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM predictions")
    print(f"  → Predictions logged: {c.fetchone()[0]}")
    c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1m IS NOT NULL")
    print(f"  → With outcomes: {c.fetchone()[0]}")
    conn.close()

print()

# Check ml_insights.db
db2 = Path("ml_insights.db")
print(f"ml_insights.db exists: {db2.exists()}")
if db2.exists():
    conn = sqlite3.connect(db2)
    c = conn.cursor()
    
    try:
        c.execute("SELECT COUNT(*) FROM imported_predictions")
        print(f"  → Imported from batch: {c.fetchone()[0]}")
    except:
        print("  → imported_predictions table: not created yet")
    
    try:
        c.execute("SELECT COUNT(*) FROM imported_predictions WHERE current_price IS NOT NULL")
        print(f"  → With prices fetched: {c.fetchone()[0]}")
    except:
        pass
    
    try:
        c.execute("SELECT COUNT(*) FROM signal_performance")
        print(f"  → Signals analyzed: {c.fetchone()[0]}")
    except:
        print("  → signal_performance table: not created yet")
    
    conn.close()

print()

# Check batch_results
batch_dir = Path(__file__).parent.parent / "batch_results"
if batch_dir.exists():
    json_files = list(batch_dir.glob("*.json"))
    print(f"batch_results folder: {len(json_files)} JSON files")
else:
    print("batch_results folder: NOT FOUND")

print()
print("=" * 50)
print("  SCALABILITY INFO")
print("=" * 50)
print("""
SQLite can handle MILLIONS of rows efficiently.
At your current pace:
- 50 predictions/week = 2,600/year
- 10 years = 26,000 predictions

That's TINY for SQLite. No performance issues
until you hit 100,000+ rows.

Current indexes ensure fast lookups by:
- ticker
- scan_date  
- batch_id

You're good for YEARS of data collection!
""")
