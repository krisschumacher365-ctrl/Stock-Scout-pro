"""Quick check of ML stock data"""
import sqlite3

conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()

# Count
c.execute('SELECT COUNT(*) FROM imported_predictions')
print(f"Total imported: {c.fetchone()[0]}")

c.execute('SELECT COUNT(*) FROM imported_predictions WHERE current_price IS NOT NULL')
print(f"With prices: {c.fetchone()[0]}")

# Top performers
print("\n=== TOP 15 PERFORMERS ===")
c.execute('''SELECT ticker, scan_date, scan_price, current_price, return_pct, is_win 
             FROM imported_predictions 
             WHERE current_price IS NOT NULL 
             ORDER BY return_pct DESC LIMIT 15''')
for r in c.fetchall():
    win = "✓ WIN" if r[5] else "✗ LOSS"
    print(f"{r[0]:6} | {r[1]} | ${r[2]:7.2f} -> ${r[3]:7.2f} | {r[4]:+6.1f}% | {win}")

# Worst performers
print("\n=== WORST 10 PERFORMERS ===")
c.execute('''SELECT ticker, scan_date, scan_price, current_price, return_pct, is_win 
             FROM imported_predictions 
             WHERE current_price IS NOT NULL 
             ORDER BY return_pct ASC LIMIT 10''')
for r in c.fetchall():
    win = "✓ WIN" if r[5] else "✗ LOSS"
    print(f"{r[0]:6} | {r[1]} | ${r[2]:7.2f} -> ${r[3]:7.2f} | {r[4]:+6.1f}% | {win}")

conn.close()
