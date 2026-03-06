"""Check what ratings the big winners had when picked"""
import sqlite3

conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()

print("=" * 70)
print("RATINGS AT TIME OF SCAN (October 2025) - Not Current!")
print("=" * 70)

# Top winners
c.execute('''SELECT ticker, scan_date, rating, total_score, return_pct, signals, sector
             FROM imported_predictions 
             WHERE return_pct > 50
             ORDER BY return_pct DESC''')

print(f"\n{'Ticker':<8} {'Scan Date':<12} {'Rating':<15} {'Score':<8} {'Return':<10} {'Sector'}")
print("-" * 70)

for r in c.fetchall():
    ticker, scan_date, rating, score, ret, signals, sector = r
    score_str = f"{score:.0f}" if score else "N/A"
    print(f"{ticker:<8} {scan_date:<12} {rating or 'N/A':<15} {score_str:<8} {ret:>+7.1f}%   {sector or 'Unknown'}")

print("\n" + "=" * 70)
print("KEY INSIGHT: These ratings are from WHEN THEY WERE PICKED")
print("A 'FAIR' rating that returned +500% tells us the rating system")
print("might be missing something the market sees!")
print("=" * 70)

conn.close()
