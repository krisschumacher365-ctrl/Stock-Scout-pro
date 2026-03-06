"""
AUDIT: What ML data is CAPTURED vs what is actually USED in scoring
"""
import sqlite3
from pathlib import Path

print("=" * 70)
print("ML DATA FLOW AUDIT - UPDATED")
print("=" * 70)

# What MLScorer actually USES (from reading the updated code)
used_in_scoring = {
    "signals": "✅ YES - signal_performance table, combos",
    "sector": "✅ YES - condition_performance table",
    "market_cap_category": "✅ YES - condition_performance table",
    "market_trend": "⚠️ PARTIAL - checked but rarely passed in",
    # Technical factors now connected:
    "rsi": "✅ YES - technical_factor_performance table",
    "volatility": "✅ YES - technical_factor_performance table",
    "momentum_score": "✅ YES - technical_factor_performance table",
    "volume_ratio": "✅ YES - technical_factor_performance table",
    "industry": "✅ YES - technical_factor_performance table",
    "technical_score": "⚠️ Captured but not yet analyzed",
    "price_change_1w": "⚠️ Captured but not yet used in scorer",
}

print("\n🧠 WHAT MLScorer USES FOR LIVE SCORING:")
print("-" * 50)
for field, status in used_in_scoring.items():
    print(f"  {field:25} {status}")

print("\n\n📋 TABLES THAT FEED INTO MLSCORER:")
print("-" * 50)

db_path = Path(__file__).parent / "ml_insights.db"
conn = sqlite3.connect(db_path)
c = conn.cursor()

tables = {
    "signal_performance": "Individual signal win rates",
    "signal_combos": "2-signal and 3-signal combinations",
    "market_condition_performance": "Sector, market_cap win rates",
    "pattern_combinations": "Complex patterns (signal+trend)",
    "technical_factor_performance": "RSI, volatility, momentum patterns"
}

for table, desc in tables.items():
    try:
        c.execute(f"SELECT COUNT(*) FROM {table}")
        count = c.fetchone()[0]
        status = "✅" if count > 0 else "⚠️ Empty"
        print(f"  {status} {table}: {count} records - {desc}")
    except Exception as e:
        print(f"  ❌ {table}: MISSING - {desc}")

# Check technical factor details
print("\n\n📊 TECHNICAL FACTOR PATTERNS LEARNED:")
print("-" * 50)
try:
    c.execute("""SELECT factor_type, COUNT(*) as buckets, 
                 SUM(times_seen) as samples,
                 AVG(win_rate) as avg_wr
              FROM technical_factor_performance 
              GROUP BY factor_type""")
    for row in c.fetchall():
        print(f"  {row[0]:20} {row[1]:2} buckets, {row[2]:4} samples, avg WR: {row[3]:.1f}%")
except Exception as e:
    print(f"  Table doesn't exist or is empty - run 'Analyze Combos' in ML Analyzer!")

conn.close()

print("\n" + "=" * 70)
print("DATA FLOW SUMMARY:")
print("=" * 70)
print("""
1. imported_predictions → stores all captured data (30 fields)
2. analyze_signals() → signal_performance table
3. analyze_signal_combinations() → signal_combos table  
4. analyze_technical_factors() → technical_factor_performance table ← NEW!
5. MLScorer.load_insights() → loads all tables
6. MLScorer.score_stock() → uses all loaded patterns

To populate technical factors:
1. Open ML Analyzer  
2. Click "Analyze Combos" - this now also runs analyze_technical_factors()
3. The technical patterns will be learned and used in live scans
""")
