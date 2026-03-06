import sqlite3

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

# Check stocks with and without ML scores
c.execute('''
    SELECT ticker, ml_score, signals 
    FROM predictions 
    WHERE scan_date = '2026-01-30'
    ORDER BY ml_score DESC NULLS LAST
''')

rows = c.fetchall()

print("\n📊 STOCKS WITH ML SCORES:")
print("=" * 50)
with_score = [r for r in rows if r[1] is not None]
for r in with_score:
    print(f"  {r[0]:<8} ML: {r[1]:<6.1f} Signals: {r[2][:40] if r[2] else 'None'}...")

print(f"\n\n📊 STOCKS WITHOUT ML SCORES (first 10):")
print("=" * 50)
without_score = [r for r in rows if r[1] is None][:10]
for r in without_score:
    print(f"  {r[0]:<8} Signals: {r[2][:50] if r[2] else 'None'}...")

print(f"\n📈 SUMMARY:")
print(f"  With ML scores: {len(with_score)}")
print(f"  Without ML scores: {len(without_score)}")

conn.close()
