"""
Stock Scout Pro - Full System Diagnostic
"""
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

print("\n" + "="*70)
print("            STOCK SCOUT PRO - FULL SYSTEM DIAGNOSTIC")
print("="*70)

# ═══════════════════════════════════════════════════════════════════════
# 1. PREDICTIONS DATABASE
# ═══════════════════════════════════════════════════════════════════════
print("\n[1] PREDICTIONS DATABASE (predictions.db)")
print("-"*50)

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

c.execute('SELECT COUNT(*) FROM predictions')
total_preds = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM batches')
total_batches = c.fetchone()[0]

c.execute('SELECT MIN(scan_date), MAX(scan_date) FROM predictions')
date_range = c.fetchone()

c.execute('SELECT COUNT(*) FROM predictions WHERE price_1w IS NOT NULL')
has_1w = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE price_1m IS NOT NULL')
has_1m = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE correct_1w IS NOT NULL')
scored_1w = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE correct_1m IS NOT NULL')
scored_1m = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE macro_snapshot IS NOT NULL')
has_macro = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE price_history IS NOT NULL')
has_history = c.fetchone()[0]

c.execute('SELECT COUNT(*) FROM predictions WHERE max_gain_1m IS NOT NULL')
has_peaks = c.fetchone()[0]

print(f"  Total Predictions: {total_preds}")
print(f"  Total Batches: {total_batches}")
print(f"  Date Range: {date_range[0]} to {date_range[1]}")
print(f"  Has 1W Price: {has_1w} ({has_1w/total_preds*100:.1f}%)")
print(f"  Has 1M Price: {has_1m} ({has_1m/total_preds*100:.1f}%)")
print(f"  Scored 1W: {scored_1w} ({scored_1w/total_preds*100:.1f}%)")
print(f"  Scored 1M: {scored_1m} ({scored_1m/total_preds*100:.1f}%)")
print(f"  Has Macro Snapshot: {has_macro} ({has_macro/total_preds*100:.1f}%)")
print(f"  Has Price History: {has_history} ({has_history/total_preds*100:.1f}%)")
print(f"  Has Peak Data: {has_peaks} ({has_peaks/total_preds*100:.1f}%)")

# ═══════════════════════════════════════════════════════════════════════
# 2. ML INSIGHTS DATABASE
# ═══════════════════════════════════════════════════════════════════════
print("\n[2] ML INSIGHTS DATABASE (ml_insights.db)")
print("-"*50)

conn2 = sqlite3.connect('ml_insights.db')
c2 = conn2.cursor()

c2.execute('SELECT COUNT(*) FROM signal_performance')
signals = c2.fetchone()[0]

c2.execute('SELECT COUNT(*) FROM signal_combos')
combos = c2.fetchone()[0]

c2.execute('SELECT COUNT(*) FROM pattern_combinations')
patterns = c2.fetchone()[0]

c2.execute('SELECT COUNT(*) FROM stock_news_events')
news_events = c2.fetchone()[0]

c2.execute('SELECT COUNT(*) FROM stock_news_events WHERE return_7d IS NOT NULL')
news_with_returns = c2.fetchone()[0]

c2.execute('SELECT COUNT(*) FROM news_category_performance')
macro_learned = c2.fetchone()[0]

print(f"  Signals Tracked: {signals}")
print(f"  Signal Combos: {combos}")
print(f"  Patterns Found: {patterns}")
print(f"  Stock News Events: {news_events}")
print(f"  News With Returns: {news_with_returns} (learning ready)")
print(f"  Macro Categories Learned: {macro_learned}")

# ═══════════════════════════════════════════════════════════════════════
# 3. ACCURACY METRICS
# ═══════════════════════════════════════════════════════════════════════
print("\n[3] ACCURACY METRICS")
print("-"*50)

# 1W accuracy
c.execute('SELECT COUNT(*), SUM(correct_1w) FROM predictions WHERE correct_1w IS NOT NULL')
row = c.fetchone()
if row[0] > 0:
    print(f"  1-Week Accuracy: {int(row[1])}/{row[0]} = {row[1]/row[0]*100:.1f}%")

# 1M accuracy
c.execute('SELECT COUNT(*), SUM(correct_1m) FROM predictions WHERE correct_1m IS NOT NULL')
row = c.fetchone()
if row[0] > 0:
    print(f"  1-Month Accuracy: {int(row[1])}/{row[0]} = {row[1]/row[0]*100:.1f}%")

# Peak-based accuracy
c.execute('SELECT COUNT(*), SUM(CASE WHEN max_gain_1m >= 2 THEN 1 ELSE 0 END) FROM predictions WHERE max_gain_1m IS NOT NULL')
row = c.fetchone()
if row[0] > 0:
    print(f"  Peak Opportunity Rate (1M): {row[1]}/{row[0]} = {row[1]/row[0]*100:.1f}%")

# By source type
print("\n  By Scan Type:")
c.execute('''
    SELECT source, COUNT(*),
           SUM(CASE WHEN correct_1w = 1 THEN 1 ELSE 0 END) as wins_1w,
           SUM(CASE WHEN correct_1w IS NOT NULL THEN 1 ELSE 0 END) as scored_1w
    FROM predictions
    GROUP BY source
''')
for row in c.fetchall():
    if row[3] > 0:
        print(f"    {row[0]}: {row[2]}/{row[3]} = {row[2]/row[3]*100:.1f}% (1W)")

# ═══════════════════════════════════════════════════════════════════════
# 4. TOP SIGNALS LEARNED
# ═══════════════════════════════════════════════════════════════════════
print("\n[4] TOP ML SIGNALS LEARNED")
print("-"*50)

conn2.row_factory = sqlite3.Row
c2 = conn2.cursor()

c2.execute('SELECT * FROM signal_performance WHERE times_seen >= 10 ORDER BY win_rate_1w DESC LIMIT 5')
print("  Best 1W Win Rates (n>=10):")
for row in c2.fetchall():
    wr = row['win_rate_1w'] or 0
    name = row['signal_name'][:30]
    print(f"    {name:30} {wr:.0f}% (n={row['times_seen']})")

c2.execute('SELECT * FROM signal_performance WHERE times_seen >= 10 ORDER BY win_rate_1w ASC LIMIT 5')
print("\n  Worst 1W Win Rates (n>=10):")
for row in c2.fetchall():
    wr = row['win_rate_1w'] or 0
    name = row['signal_name'][:30]
    print(f"    {name:30} {wr:.0f}% (n={row['times_seen']})")

# ═══════════════════════════════════════════════════════════════════════
# 5. SYSTEM HEALTH CHECK
# ═══════════════════════════════════════════════════════════════════════
print("\n[5] SYSTEM HEALTH CHECK")
print("-"*50)

issues = []
warnings = []

# Check macro snapshot storage
if has_macro == 0:
    warnings.append("Macro snapshots not being stored with predictions (fixed, will work for new scans)")

# Check news learning readiness
if news_events > 0 and news_with_returns == 0:
    warnings.append(f"{news_events} news events waiting for 7-day returns (data maturing)")

# Check if we have enough scored predictions for ML
if scored_1w < 100:
    warnings.append(f"Only {scored_1w} predictions scored for 1W - need more data for reliable ML")

# Check price history population
history_pct = has_history/total_preds*100
if history_pct < 10:
    warnings.append(f"Only {history_pct:.1f}% have price history - run batch update to populate")

# Check peak data
peak_pct = has_peaks/total_preds*100
if peak_pct < 10:
    warnings.append(f"Only {peak_pct:.1f}% have peak data - run batch update to populate")

# Module imports
try:
    from scout_simple import MLScorer
    scorer = MLScorer()
    if scorer.has_data():
        print("  [OK] MLScorer loaded with patterns")
    else:
        warnings.append("MLScorer has no data loaded")
except Exception as e:
    issues.append(f"MLScorer failed to load: {e}")

try:
    from news_scorer import MacroNewsScorer
    ns = MacroNewsScorer()
    print("  [OK] NewsScorer loaded")
except Exception as e:
    issues.append(f"NewsScorer failed to load: {e}")

try:
    from prediction_tracker import PredictionTracker
    print("  [OK] PredictionTracker module OK")
except Exception as e:
    issues.append(f"PredictionTracker failed: {e}")

try:
    from headless_scanner import HeadlessScanner
    print("  [OK] HeadlessScanner module OK")
except Exception as e:
    issues.append(f"HeadlessScanner failed: {e}")

try:
    from ml_analyzer import MLAnalyzer
    print("  [OK] MLAnalyzer module OK")
except Exception as e:
    issues.append(f"MLAnalyzer failed: {e}")

# Print issues and warnings
if issues:
    print("\n  ISSUES:")
    for i in issues:
        print(f"    [X] {i}")

if warnings:
    print("\n  WARNINGS:")
    for w in warnings:
        print(f"    [!] {w}")

if not issues and not warnings:
    print("  All systems nominal!")

# ═══════════════════════════════════════════════════════════════════════
# 6. RECOMMENDATIONS
# ═══════════════════════════════════════════════════════════════════════
print("\n[6] RECOMMENDATIONS")
print("-"*50)

recommendations = []

if has_history < 500:
    recommendations.append("Run 'Update All Batches' to populate price history for existing predictions")

if has_peaks < 500:
    recommendations.append("Price history update will also populate peak data")

if news_events < 50:
    recommendations.append("Run more scans to capture news data for tracked stocks")

if scored_1m < 50:
    recommendations.append("Wait for predictions to age 30+ days for 1M accuracy data")

if has_macro == 0:
    recommendations.append("New scans will now capture macro snapshots (fixed)")

for i, rec in enumerate(recommendations, 1):
    print(f"  {i}. {rec}")

if not recommendations:
    print("  System operating well - continue scanning and tracking!")

conn.close()
conn2.close()

print("\n" + "="*70)
print("                    DIAGNOSTIC COMPLETE")
print("="*70)
