"""Check for missing data in ML database"""
import sqlite3

conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()

print("=" * 50)
print("ML DATABASE DATA QUALITY CHECK")
print("=" * 50)

# Get all columns
c.execute("PRAGMA table_info(imported_predictions)")
columns = [col[1] for col in c.fetchall()]
print(f"\nColumns ({len(columns)}): {', '.join(columns)}")

# Total records
c.execute('SELECT COUNT(*) FROM imported_predictions')
total = c.fetchone()[0]
print(f"\nTotal predictions: {total}")

# Check each column
print("\n" + "=" * 50)
print("DATA COMPLETENESS BY COLUMN")
print("=" * 50)

complete = []
partial = []
missing = []

for col in columns:
    c.execute(f"SELECT COUNT(*) FROM imported_predictions WHERE {col} IS NULL OR {col} = ''")
    miss_count = c.fetchone()[0]
    pct = (miss_count / total * 100) if total > 0 else 0
    
    if miss_count == 0:
        complete.append(col)
    elif miss_count < total:
        partial.append((col, miss_count, pct))
    else:
        missing.append(col)

print(f"\n✅ Complete (0 missing): {len(complete)}")
for col in complete:
    print(f"   {col}")

print(f"\n⚠️ Partial ({len(partial)}):")
for col, cnt, pct in partial:
    print(f"   {col}: {cnt} missing ({pct:.1f}%)")

print(f"\n❌ All Missing ({len(missing)}):")
for col in missing:
    print(f"   {col}")

# Sample enhanced data
print("\n" + "=" * 50)
print("SAMPLE ENHANCED DATA")
print("=" * 50)
try:
    c.execute("""SELECT ticker, industry, technical_score, momentum_score, 
                  volatility, rsi, pe_ratio 
              FROM imported_predictions 
              WHERE industry IS NOT NULL 
              LIMIT 5""")
    rows = c.fetchall()
    if rows:
        for row in rows:
            print(row)
    else:
        print("No enhanced data found - need to re-import")
except sqlite3.OperationalError as e:
    print(f"Enhanced columns not yet added - re-import needed: {e}")

conn.close()
print("\n✅ Check complete")
for row in c.fetchall():
    print(f"  {row[0]}: rating={row[1]}, score={row[2]}")

conn.close()
