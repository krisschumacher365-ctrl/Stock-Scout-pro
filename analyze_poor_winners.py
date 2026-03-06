"""Deep analysis: What did POOR-rated winners have that the rating system missed?"""
import sqlite3
from collections import Counter

conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()

print("=" * 80)
print("🔬 DEEP DIVE: What POOR-Rated Winners Had In Common")
print("=" * 80)

# Get all POOR-rated stocks that returned > 20%
c.execute('''SELECT ticker, return_pct, signals, sector, market_cap_category, total_score
             FROM imported_predictions 
             WHERE rating = 'POOR' AND return_pct > 20 AND current_price IS NOT NULL
             GROUP BY ticker
             ORDER BY return_pct DESC''')

poor_winners = c.fetchall()

# Get POOR-rated losers for comparison
c.execute('''SELECT ticker, return_pct, signals, sector, market_cap_category, total_score
             FROM imported_predictions 
             WHERE rating = 'POOR' AND return_pct < -20 AND current_price IS NOT NULL
             GROUP BY ticker
             ORDER BY return_pct ASC''')

poor_losers = c.fetchall()

print(f"\n📊 POOR-Rated Stocks Analysis:")
print(f"   Winners (>20% gain): {len(poor_winners)}")
print(f"   Losers (<-20% loss): {len(poor_losers)}")

# Analyze signals in winners
print("\n" + "=" * 80)
print("🏆 SIGNALS IN POOR-RATED WINNERS (>20% gain)")
print("=" * 80)

winner_signals = []
winner_sectors = []
winner_caps = []
winner_scores = []

for ticker, ret, signals, sector, cap, score in poor_winners:
    if signals:
        for sig in signals.split('|'):
            if sig.strip():
                winner_signals.append(sig.strip())
    if sector:
        winner_sectors.append(sector)
    if cap:
        winner_caps.append(cap)
    if score:
        winner_scores.append(score)

print("\n📍 MOST COMMON SIGNALS:")
for sig, count in Counter(winner_signals).most_common(15):
    pct = count / len(poor_winners) * 100
    bar = "█" * int(pct / 3)
    print(f"   {sig:<40} {count:>3}x ({pct:>5.1f}%) {bar}")

print("\n📁 SECTORS:")
for sector, count in Counter(winner_sectors).most_common():
    pct = count / len(poor_winners) * 100
    print(f"   {sector:<30} {count:>3}x ({pct:>5.1f}%)")

print("\n📏 MARKET CAP:")
for cap, count in Counter(winner_caps).most_common():
    pct = count / len(poor_winners) * 100
    print(f"   {cap:<20} {count:>3}x ({pct:>5.1f}%)")

if winner_scores:
    print(f"\n📈 SCORE RANGE: {min(winner_scores):.0f} - {max(winner_scores):.0f} (avg: {sum(winner_scores)/len(winner_scores):.0f})")

# Now compare with losers
print("\n" + "=" * 80)
print("💔 SIGNALS IN POOR-RATED LOSERS (<-20% loss) - What to AVOID")
print("=" * 80)

loser_signals = []
loser_sectors = []
loser_caps = []
loser_scores = []

for ticker, ret, signals, sector, cap, score in poor_losers:
    if signals:
        for sig in signals.split('|'):
            if sig.strip():
                loser_signals.append(sig.strip())
    if sector:
        loser_sectors.append(sector)
    if cap:
        loser_caps.append(cap)
    if score:
        loser_scores.append(score)

print("\n📍 MOST COMMON SIGNALS IN LOSERS:")
for sig, count in Counter(loser_signals).most_common(15):
    pct = count / len(poor_losers) * 100 if poor_losers else 0
    bar = "█" * int(pct / 3)
    print(f"   {sig:<40} {count:>3}x ({pct:>5.1f}%) {bar}")

print("\n📁 LOSER SECTORS:")
for sector, count in Counter(loser_sectors).most_common():
    pct = count / len(poor_losers) * 100 if poor_losers else 0
    print(f"   {sector:<30} {count:>3}x ({pct:>5.1f}%)")

print("\n📏 LOSER MARKET CAP:")
for cap, count in Counter(loser_caps).most_common():
    pct = count / len(poor_losers) * 100 if poor_losers else 0
    print(f"   {cap:<20} {count:>3}x ({pct:>5.1f}%)")

if loser_scores:
    print(f"\n📈 LOSER SCORE RANGE: {min(loser_scores):.0f} - {max(loser_scores):.0f} (avg: {sum(loser_scores)/len(loser_scores):.0f})")

# Find signals UNIQUE to winners
print("\n" + "=" * 80)
print("💡 KEY DIFFERENCES: Winners vs Losers")
print("=" * 80)

winner_signal_set = set(winner_signals)
loser_signal_set = set(loser_signals)

winner_only = winner_signal_set - loser_signal_set
loser_only = loser_signal_set - winner_signal_set

print("\n✅ SIGNALS MORE COMMON IN WINNERS:")
winner_counts = Counter(winner_signals)
loser_counts = Counter(loser_signals)

for sig in winner_signal_set:
    w_pct = winner_counts[sig] / len(poor_winners) * 100 if poor_winners else 0
    l_pct = loser_counts.get(sig, 0) / len(poor_losers) * 100 if poor_losers else 0
    diff = w_pct - l_pct
    if diff > 10:  # Signal is 10%+ more common in winners
        print(f"   {sig:<40} Winners: {w_pct:>5.1f}%  Losers: {l_pct:>5.1f}%  (+{diff:.1f}%)")

print("\n🚫 SIGNALS MORE COMMON IN LOSERS (WARNING SIGNS):")
for sig in loser_signal_set:
    w_pct = winner_counts.get(sig, 0) / len(poor_winners) * 100 if poor_winners else 0
    l_pct = loser_counts[sig] / len(poor_losers) * 100 if poor_losers else 0
    diff = l_pct - w_pct
    if diff > 10:  # Signal is 10%+ more common in losers
        print(f"   {sig:<40} Winners: {w_pct:>5.1f}%  Losers: {l_pct:>5.1f}%  (⚠️ +{diff:.1f}% in losers)")

# Sector comparison
print("\n📊 SECTOR COMPARISON:")
winner_sector_counts = Counter(winner_sectors)
loser_sector_counts = Counter(loser_sectors)

all_sectors = set(winner_sectors) | set(loser_sectors)
for sector in all_sectors:
    w_pct = winner_sector_counts.get(sector, 0) / len(poor_winners) * 100 if poor_winners else 0
    l_pct = loser_sector_counts.get(sector, 0) / len(poor_losers) * 100 if poor_losers else 0
    if w_pct > l_pct + 5:
        print(f"   ✅ {sector:<25} Winners: {w_pct:>5.1f}%  Losers: {l_pct:>5.1f}%")
    elif l_pct > w_pct + 5:
        print(f"   ⚠️ {sector:<25} Winners: {w_pct:>5.1f}%  Losers: {l_pct:>5.1f}%")

print("\n" + "=" * 80)
print("🎯 ACTIONABLE INSIGHTS")
print("=" * 80)
print("""
Based on this analysis, when you see a "POOR" rated stock, check for:

BULLISH signs (look for these):
""")

# Print top 3 winner signals
for sig, count in Counter(winner_signals).most_common(3):
    print(f"   ✓ {sig}")

print("""
BEARISH signs (avoid these):
""")

# Print top 3 loser-heavy signals
for sig, count in Counter(loser_signals).most_common(3):
    if sig not in [s[0] for s in Counter(winner_signals).most_common(5)]:
        print(f"   ✗ {sig}")

conn.close()
