"""Test the updated ML Scorer"""
import sys
sys.path.insert(0, '.')
from scout_simple import MLScorer

ml = MLScorer()
print('=' * 60)
print('UPDATED ML SCORER TEST')
print('=' * 60)

# Test 1: Best signals
r1 = ml.score_stock('GOOD', ['MACD Bullish', 'Volume Surge', 'Breakout Pattern'])
print(f'\n🔥 GOOD Stock (MACD Bullish + Volume Surge + Breakout):')
print(f'   Score: {r1["ml_score"]:.1f}')
print(f'   Reasons: {r1["reasons"]}')
print(f'   Warnings: {r1["warnings"]}')

# Test 2: Worst signals  
r2 = ml.score_stock('BAD', ['MACD Bearish', 'RSI Overbought'])
print(f'\n💀 BAD Stock (MACD Bearish + RSI Overbought):')
print(f'   Score: {r2["ml_score"]:.1f}')
print(f'   Reasons: {r2["reasons"]}')
print(f'   Warnings: {r2["warnings"]}')

# Test 3: Middle signals
r3 = ml.score_stock('MID', ['Strong Momentum', 'Near 52-Week High'])
print(f'\n🔸 MIDDLE Stock (Strong Momentum + Near 52-Week High):')
print(f'   Score: {r3["ml_score"]:.1f}')
print(f'   Reasons: {r3["reasons"]}')
print(f'   Warnings: {r3["warnings"]}')

# Test 4: Mix of good and bad
r4 = ml.score_stock('MIXED', ['MACD Bullish', 'RSI Overbought', 'Volume Surge'])
print(f'\n⚖️ MIXED Stock (MACD Bullish + RSI Overbought + Volume Surge):')
print(f'   Score: {r4["ml_score"]:.1f}')
print(f'   Reasons: {r4["reasons"]}')
print(f'   Warnings: {r4["warnings"]}')

print('\n' + '=' * 60)
print('INTERPRETATION:')
print('  Score > 60 = Strong BUY candidate')
print('  Score 50-60 = Moderate confidence')
print('  Score < 50 = Caution / Weak')
print('=' * 60)
