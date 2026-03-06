"""Test signal translation patterns"""

# Sample signals from today's scan (realistic)
test_signals = [
    "📊 Vol surge 2.1x average",
    "⚖️ RSI neutral (55)",
    "📊 RSI balanced (48)",
    "🎯 Near 52-week high",
    "📊 Strong momentum +15%",
    "📈 Above 50-day MA",
    "🔥 Breaking resistance",
    "📊 RSI in sweet spot",
    "📈 MACD bullish crossover",
    "⚠️ RSI overbought (78)",
    "📉 RSI oversold (25)",
    "🚀 Breakout imminent",
    "📊 RSI 40-70 range",
    "📈 Higher lows pattern"
]

def translate_signals(signals):
    """Translate raw signals to ML signal names - UPDATED VERSION"""
    ml_signals = []
    for s in signals:
        s_lower = s.lower()
        if 'vol' in s_lower or 'volume' in s_lower:
            ml_signals.append('Volume Surge')
        if '52w' in s_lower or '52-week' in s_lower or 'high' in s_lower:
            ml_signals.append('Near 52-Week High')
        if 'momentum' in s_lower or '2 weeks' in s_lower:
            ml_signals.append('Strong Momentum')
        if 'ma cross' in s_lower or 'bullish ma' in s_lower or 'above' in s_lower or 'higher lows' in s_lower:
            ml_signals.append('Above Moving Averages')
        if 'rsi oversold' in s_lower:
            ml_signals.append('RSI Oversold')
        elif 'rsi overbought' in s_lower:
            ml_signals.append('RSI Overbought')
        elif 'rsi' in s_lower and ('sweet' in s_lower or '40-70' in s_lower or 'healthy' in s_lower or 'neutral' in s_lower or 'balanced' in s_lower):
            ml_signals.append('RSI in Sweet Spot')
        if 'breakout' in s_lower or 'breaking' in s_lower or 'resistance' in s_lower:
            ml_signals.append('Breakout Pattern')
    return ml_signals

print("=== SIGNAL TRANSLATION TEST ===\n")
for signal in test_signals:
    translated = translate_signals([signal])
    status = "✅" if translated else "❌"
    print(f"{status} '{signal}' → {translated if translated else 'NO MATCH'}")

print("\n=== SUMMARY ===")
all_translated = []
for s in test_signals:
    all_translated.extend(translate_signals([s]))

from collections import Counter
counts = Counter(all_translated)
for sig, count in counts.most_common():
    print(f"  {sig}: {count}x")
