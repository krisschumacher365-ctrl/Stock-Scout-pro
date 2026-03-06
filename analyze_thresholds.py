"""Analyze net scores vs win rates to optimize verdict thresholds"""
import sqlite3
from collections import defaultdict

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

print("="*60)
print("NET SCORE vs WIN RATE ANALYSIS")
print("="*60)
print("\nCurrent Thresholds:")
print("  net >= 40  → 🚀 STRONG BUY")
print("  net >= 20  → 📈 BUY")
print("  net >= 0   → 👁️ WATCH")
print("  net >= -20 → ⚠️ CAUTION")
print("  net < -20  → 🛑 AVOID")

# Get breakout scores and their outcomes
c.execute('''
    SELECT breakout_score, risk_score, correct_1w
    FROM predictions 
    WHERE correct_1w IS NOT NULL 
    AND breakout_score IS NOT NULL
    AND risk_score IS NOT NULL
''')

# Group by net score ranges
ranges = {
    "net >= 60": {"wins": 0, "total": 0},
    "net 50-59": {"wins": 0, "total": 0},
    "net 40-49": {"wins": 0, "total": 0},
    "net 30-39": {"wins": 0, "total": 0},
    "net 20-29": {"wins": 0, "total": 0},
    "net 10-19": {"wins": 0, "total": 0},
    "net 0-9": {"wins": 0, "total": 0},
    "net -10 to -1": {"wins": 0, "total": 0},
    "net -20 to -11": {"wins": 0, "total": 0},
    "net < -20": {"wins": 0, "total": 0},
}

for row in c.fetchall():
    bs, rs, correct = row
    net = bs - rs
    
    if net >= 60:
        key = "net >= 60"
    elif net >= 50:
        key = "net 50-59"
    elif net >= 40:
        key = "net 40-49"
    elif net >= 30:
        key = "net 30-39"
    elif net >= 20:
        key = "net 20-29"
    elif net >= 10:
        key = "net 10-19"
    elif net >= 0:
        key = "net 0-9"
    elif net >= -10:
        key = "net -10 to -1"
    elif net >= -20:
        key = "net -20 to -11"
    else:
        key = "net < -20"
    
    ranges[key]["total"] += 1
    if correct == 1:
        ranges[key]["wins"] += 1

print("\n" + "="*60)
print("WIN RATE BY NET SCORE RANGE")
print("="*60)
print(f"{'Range':<18} | {'Count':>5} | {'Wins':>4} | {'Win%':>5}")
print("-"*45)

for key in ["net >= 60", "net 50-59", "net 40-49", "net 30-39", 
            "net 20-29", "net 10-19", "net 0-9", "net -10 to -1",
            "net -20 to -11", "net < -20"]:
    d = ranges[key]
    wr = 100 * d["wins"] / d["total"] if d["total"] > 0 else 0
    indicator = "🟢" if wr >= 50 else "🟡" if wr >= 35 else "🔴"
    print(f"{key:<18} | {d['total']:>5} | {d['wins']:>4} | {wr:>4.0f}% {indicator}")

# Also check ML score performance
print("\n" + "="*60)
print("ML SCORE vs WIN RATE")
print("="*60)

c.execute('''
    SELECT 
        CASE 
            WHEN ml_score >= 70 THEN 'ML >= 70'
            WHEN ml_score >= 60 THEN 'ML 60-69'
            WHEN ml_score >= 50 THEN 'ML 50-59'
            WHEN ml_score >= 40 THEN 'ML 40-49'
            WHEN ml_score IS NULL THEN 'No ML'
            ELSE 'ML < 40'
        END as ml_range,
        COUNT(*) as cnt,
        SUM(correct_1w) as wins
    FROM predictions
    WHERE correct_1w IS NOT NULL
    GROUP BY ml_range
''')

print(f"{'ML Range':<12} | {'Count':>5} | {'Wins':>4} | {'Win%':>5}")
print("-"*40)
for row in c.fetchall():
    ml_range, cnt, wins = row
    wins = wins or 0
    wr = 100 * wins / cnt if cnt > 0 else 0
    indicator = "🟢" if wr >= 50 else "🟡" if wr >= 35 else "🔴"
    print(f"{ml_range:<12} | {cnt:>5} | {wins:>4} | {wr:>4.0f}% {indicator}")

conn.close()

print("\n" + "="*60)
print("RECOMMENDED NEW THRESHOLDS")
print("="*60)
print("""
Based on actual performance data, consider:

OLD:                           NEW (stricter):
net >= 40 → STRONG BUY         net >= 60 + ML >= 60 → STRONG BUY
net >= 20 → BUY                net >= 50 → BUY  
net >= 0  → WATCH              net >= 30 → WATCH
net >= -20 → CAUTION           net >= 10 → CAUTION
net < -20 → AVOID              net < 10  → AVOID

The key insight: Lower thresholds were letting through 
too many bad predictions. Make it HARDER to get BUY/STRONG BUY.
""")
