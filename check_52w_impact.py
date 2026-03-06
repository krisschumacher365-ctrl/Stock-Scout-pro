"""Check how the buggy Near 52-Week High signal affected ML learning"""
import sqlite3

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

print("=" * 60)
print("IMPACT OF BUGGY 'Near 52-Week High' SIGNAL ON ML")
print("=" * 60)

# Count predictions with Near 52-Week High signal
c.execute("""SELECT COUNT(*) FROM predictions WHERE signals LIKE '%52%'""")
total_52w = c.fetchone()[0]

# Check performance of those predictions
c.execute("""
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as wins,
        AVG(max_gain_1w) as avg_gain
    FROM predictions 
    WHERE signals LIKE '%52%'
    AND correct_1w IS NOT NULL
""")
row = c.fetchone()

print(f"\nPredictions with 'Near 52-Week High' signal: {total_52w}")
if row[0]:
    print(f"With outcomes tracked: {row[0]}")
    print(f"Wins: {row[1]} ({100*row[1]/row[0]:.1f}% win rate)")
    if row[2]:
        print(f"Avg max gain: {row[2]:.2f}%")

# Check vs overall performance
c.execute("""
    SELECT 
        COUNT(*) as total,
        SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as wins,
        AVG(max_gain_1w) as avg_gain
    FROM predictions 
    WHERE correct_1w IS NOT NULL
""")
overall = c.fetchone()

print(f"\nOverall predictions:")
if overall[0]:
    print(f"Total with outcomes: {overall[0]}")
    print(f"Wins: {overall[1]} ({100*overall[1]/overall[0]:.1f}% win rate)")
    if overall[2]:
        print(f"Avg max gain: {overall[2]:.2f}%")

# Check signal combos with 52-week high
print("\n" + "=" * 60)
print("SIGNAL COMBOS INCLUDING '52-Week High'")
print("=" * 60)

c.execute("""
    SELECT signals, COUNT(*) as cnt,
           SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as wins
    FROM predictions 
    WHERE signals LIKE '%52%'
    AND correct_1w IS NOT NULL
    GROUP BY signals
    ORDER BY cnt DESC
    LIMIT 10
""")

for row in c.fetchall():
    signals, cnt, wins = row
    win_rate = 100 * wins / cnt if cnt > 0 else 0
    print(f"\n{signals[:80]}...")
    print(f"  Count: {cnt}, Wins: {wins} ({win_rate:.0f}%)")

conn.close()

print("\n" + "=" * 60)
print("RECOMMENDATION")
print("=" * 60)
print("""
The 'Near 52-Week High' signal was being triggered incorrectly
(using 3-month max instead of actual 52-week high).

Options:
1. Keep data - ML learned compensated patterns
2. Delete affected predictions to start fresh for this signal
3. Add a 'version' flag to predictions going forward

Since the bug was consistent, the ML may have learned useful 
patterns anyway. Future predictions will use the correct signal.
""")
