import sqlite3
c = sqlite3.connect('predictions.db').cursor()

# Check indexes
print("INDEXES:")
c.execute("SELECT sql FROM sqlite_master WHERE type='index'")
for r in c.fetchall():
    if r[0]:
        print(f"  {r[0]}")

# Check table schema
c.execute("SELECT sql FROM sqlite_master WHERE name='predictions'")
schema = c.fetchone()[0]
print("\nSCHEMA:")
print(schema)


# Count today's batches
print("\nTODAY'S BATCHES:")
c.execute("SELECT batch_id, COUNT(*) as cnt FROM predictions WHERE scan_date='2026-02-27' GROUP BY batch_id ORDER BY batch_id DESC")
for r in c.fetchall():
    print(f"  batch {r[0]}: {r[1]} predictions")

# Check unique constraints on (ticker, scan_date)
print("\nDUPLICATE CHECK (ticker+scan_date):")
c.execute("""
    SELECT ticker, COUNT(*) as cnt 
    FROM predictions 
    WHERE scan_date='2026-02-27' 
    GROUP BY ticker 
    HAVING cnt > 1 
    ORDER BY cnt DESC 
    LIMIT 10
""")
dupes = c.fetchall()
print(f"  {len(dupes)} tickers with multiple entries today")
if dupes:
    for d in dupes[:5]:
        print(f"    {d[0]}: {d[1]} times")
