"""ML System Health Check - Identify areas for improvement"""
import sqlite3
from collections import Counter

conn = sqlite3.connect('predictions.db')
c = conn.cursor()

print('='*60)
print('ML SYSTEM HEALTH CHECK')
print('='*60)

# Total predictions
c.execute('SELECT COUNT(*) FROM predictions')
total = c.fetchone()[0]

# With outcomes
c.execute('SELECT COUNT(*) FROM predictions WHERE correct_1w IS NOT NULL')
with_outcomes = c.fetchone()[0]

# Win rate
c.execute('SELECT AVG(correct_1w) FROM predictions WHERE correct_1w IS NOT NULL')
win_rate = c.fetchone()[0]

print(f'\nTotal predictions: {total}')
print(f'With outcomes tracked: {with_outcomes}')
if win_rate:
    print(f'1-Week Win Rate: {win_rate*100:.1f}%')

# By verdict
print('\n' + '='*60)
print('PERFORMANCE BY VERDICT')
print('='*60)
c.execute('''
    SELECT verdict, COUNT(*), AVG(correct_1w), AVG(max_gain_1w)
    FROM predictions 
    WHERE correct_1w IS NOT NULL
    GROUP BY verdict
''')
for row in c.fetchall():
    verdict, cnt, wr, gain = row
    wr = wr or 0
    gain = gain or 0
    print(f'{verdict:12s}: {cnt:4d} predictions, {wr*100:.0f}% win rate, {gain:.1f}% avg gain')

# By sector
print('\n' + '='*60)
print('PERFORMANCE BY SECTOR')
print('='*60)
c.execute('''
    SELECT sector, COUNT(*), AVG(correct_1w), AVG(max_gain_1w)
    FROM predictions 
    WHERE correct_1w IS NOT NULL AND sector IS NOT NULL
    GROUP BY sector
    HAVING COUNT(*) >= 5
    ORDER BY AVG(correct_1w) DESC
''')
for row in c.fetchall():
    sector, cnt, wr, gain = row
    wr = wr or 0
    gain = gain or 0
    print(f'{sector[:20]:20s}: {cnt:3d} preds, {wr*100:.0f}% win, {gain:.1f}% gain')

# ML picks vs random
print('\n' + '='*60)
print('ML PICKS vs NON-ML PICKS')
print('='*60)
c.execute('''
    SELECT ml_pick, COUNT(*), AVG(correct_1w), AVG(max_gain_1w)
    FROM predictions 
    WHERE correct_1w IS NOT NULL
    GROUP BY ml_pick
''')
for row in c.fetchall():
    ml, cnt, wr, gain = row
    wr = wr or 0
    gain = gain or 0
    label = "ML Picked" if ml else "Not ML Picked"
    print(f'{label:15s}: {cnt:4d} predictions, {wr*100:.0f}% win rate, {gain:.1f}% avg gain')

# Data gaps
print('\n' + '='*60)
print('DATA GAPS (missing info)')
print('='*60)
c.execute('SELECT COUNT(*) FROM predictions WHERE sector IS NULL')
no_sector = c.fetchone()[0]
c.execute('SELECT COUNT(*) FROM predictions WHERE market_cap IS NULL')
no_mcap = c.fetchone()[0]
c.execute('SELECT COUNT(*) FROM predictions WHERE rsi IS NULL')
no_rsi = c.fetchone()[0]
c.execute('SELECT COUNT(*) FROM predictions WHERE vix_level IS NULL')
no_vix = c.fetchone()[0]

print(f'Missing sector: {no_sector}')
print(f'Missing market cap: {no_mcap}')
print(f'Missing RSI: {no_rsi}')
print(f'Missing VIX: {no_vix}')

conn.close()

print('\n' + '='*60)
print('IMPROVEMENT PRIORITIES')
print('='*60)
print('''
1. MORE DATA VOLUME
   - Only {0} predictions with outcomes
   - Need 1000+ for reliable patterns
   - Run more scans!

2. SIGNAL DIVERSITY
   - Check which signals are never triggering
   - Add new high-value signals (insider buying, earnings surprise)

3. SECTOR COVERAGE
   - Some sectors have very few predictions
   - May miss sector rotation opportunities

4. FEATURE ENGINEERING
   - Add: days since IPO, short interest, options flow
   - Add: relative strength vs sector

5. MARKET CONTEXT
   - VIX levels at prediction time
   - SPY trend (bull/bear market)
'''.format(with_outcomes))
