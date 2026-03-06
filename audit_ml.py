"""Audit ML insights database - READ ONLY"""
import sqlite3

conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()

# Tables
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in c.fetchall()]
print('TABLES:', tables)
print()

# Signal performance
c.execute('SELECT signal_name, win_rate_1w, win_rate_1m, avg_return_1w, times_seen FROM signal_performance ORDER BY times_seen DESC LIMIT 20')
print('=== TOP SIGNAL PERFORMANCE (by sample size) ===')
for r in c.fetchall():
    print(f'  {r[0]}: WR_1w={r[1]}%, WR_1m={r[2]}%, Ret_1w={r[3]}%, seen={r[4]}x')

print()

# ALL signals including low sample
c.execute('SELECT signal_name, win_rate_1w, avg_return_1w, times_seen FROM signal_performance ORDER BY win_rate_1w DESC')
print('=== ALL SIGNALS BY WIN RATE ===')
for r in c.fetchall():
    print(f'  {r[0]}: WR_1w={r[1]}%, Ret={r[2]}%, seen={r[3]}x')

print()

# Signal combos
try:
    c.execute('SELECT combo_key, win_rate, avg_return, times_seen FROM signal_combos ORDER BY times_seen DESC LIMIT 15')
    print('=== TOP SIGNAL COMBOS ===')
    for r in c.fetchall():
        print(f'  {r[0]}: WR={r[1]}%, Ret={r[2]}%, seen={r[3]}x')
except:
    print('No signal_combos table')

print()

# Technical factor performance
try:
    c.execute('SELECT factor_type, factor_bucket, win_rate, avg_return, times_seen FROM technical_factor_performance ORDER BY times_seen DESC LIMIT 20')
    print('=== TOP TECHNICAL FACTORS ===')
    for r in c.fetchall():
        print(f'  {r[0]}/{r[1]}: WR={r[2]}%, Ret={r[3]}%, seen={r[4]}x')
except:
    print('No technical_factor_performance table')

print()

# Market condition performance
try:
    c.execute('SELECT condition_type, condition_value, win_rate, times_seen FROM market_condition_performance ORDER BY times_seen DESC LIMIT 20')
    print('=== MARKET CONDITIONS ===')
    for r in c.fetchall():
        print(f'  {r[0]}:{r[1]} = WR={r[2]}%, seen={r[3]}x')
except:
    print('No market_condition_performance table')

print()

# Signal timing
try:
    c.execute('SELECT signal_name, times_analyzed, avg_days_to_5pct, pct_hit_5pct_in_7d, avg_peak_return, avg_max_drawdown FROM signal_timing ORDER BY times_analyzed DESC LIMIT 15')
    print('=== SIGNAL TIMING ===')
    for r in c.fetchall():
        print(f'  {r[0]}: analyzed={r[1]}x, days_to_5%={r[2]}, hit_5%_7d={r[3]}%, peak={r[4]}%, drawdown={r[5]}%')
except:
    print('No signal_timing table')

print()

# Total data volume
c.execute('SELECT COUNT(*) FROM signal_performance')
sig_count = c.fetchone()[0]
try:
    c.execute('SELECT COUNT(*) FROM signal_combos')
    combo_count = c.fetchone()[0]
except:
    combo_count = 0
try:
    c.execute('SELECT COUNT(*) FROM technical_factor_performance')
    tf_count = c.fetchone()[0]
except:
    tf_count = 0
try:
    c.execute('SELECT COUNT(*) FROM market_condition_performance')
    mc_count = c.fetchone()[0]
except:
    mc_count = 0

print(f'=== DATA VOLUME ===')
print(f'  Signals: {sig_count}')
print(f'  Combos: {combo_count}')
print(f'  Technical Factors: {tf_count}')
print(f'  Market Conditions: {mc_count}')

# Min threshold check
print()
print('=== THRESHOLD ANALYSIS ===')
c.execute('SELECT COUNT(*) FROM signal_performance WHERE times_seen >= 2')
sig_gte2 = c.fetchone()[0]
c.execute('SELECT COUNT(*) FROM signal_performance WHERE times_seen >= 3')
sig_gte3 = c.fetchone()[0]
c.execute('SELECT COUNT(*) FROM signal_performance WHERE times_seen >= 5')
sig_gte5 = c.fetchone()[0]
c.execute('SELECT COUNT(*) FROM signal_performance WHERE times_seen >= 10')
sig_gte10 = c.fetchone()[0]
print(f'  Signals with >=2 samples: {sig_gte2}/{sig_count}')
print(f'  Signals with >=3 samples: {sig_gte3}/{sig_count}')
print(f'  Signals with >=5 samples: {sig_gte5}/{sig_count}')
print(f'  Signals with >=10 samples: {sig_gte10}/{sig_count}')

# Score simulation: what does a typical stock get?
print()
print('=== SCORE RANGE ANALYSIS ===')
print('MLScorer starts at 50, max theoretical swing:')
c.execute('SELECT signal_name, win_rate_1w, times_seen FROM signal_performance WHERE times_seen >= 2')
signals = c.fetchall()
max_boost = 0
max_penalty = 0
for s in signals:
    wr = s[1]
    if wr is None:
        continue
    if wr >= 65:
        boost = min(15, (wr - 50) / 2)
        max_boost += boost
    elif wr >= 60:
        boost = min(10, (wr - 50) / 2)
        max_boost += boost
    elif wr >= 55:
        max_boost += 2
    elif wr < 55:
        penalty = max(3, (55 - wr))
        max_penalty += penalty

print(f'  Max possible boost from signals: +{max_boost:.0f}')
print(f'  Max possible penalty from signals: -{max_penalty:.0f}')
print(f'  Sector/Cap/Trend can add: +/- ~13')
print(f'  Combos can add: +/- ~25')
print(f'  Technical factors can add: +/- ~15')
print(f'  Realistic range: ~{max(0, 50-max_penalty-20)}-{min(100, 50+max_boost+20)}')

conn.close()
