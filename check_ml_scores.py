import sqlite3
from datetime import date

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

today = date.today().isoformat()

# Get top ML scores from today
c.execute('''
    SELECT ticker, ml_score 
    FROM predictions 
    WHERE scan_date = ? 
    ORDER BY ml_score DESC 
    LIMIT 10
''', (today,))

rows = c.fetchall()

print(f"\n📊 TOP 10 ML SCORES ({today})")
print("=" * 35)
for i, row in enumerate(rows, 1):
    ticker, ml = row
    ml_str = f"{ml:.1f}" if ml else "N/A"
    print(f"  {i}. {ticker:<8} ML: {ml_str}")

# Count with ML scores
c.execute('''
    SELECT COUNT(*) FROM predictions 
    WHERE scan_date = ? AND ml_score IS NOT NULL
''', (today,))
with_ml = c.fetchone()[0]

c.execute('''
    SELECT COUNT(*) FROM predictions 
    WHERE scan_date = ?
''', (today,))
total = c.fetchone()[0]

print(f"\n📈 SUMMARY")
print(f"  Total logged today: {total}")
print(f"  With ML scores: {with_ml}")

conn.close()
