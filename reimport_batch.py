"""Re-import all batch results and show progress"""
import sqlite3
import json
from pathlib import Path
from datetime import datetime

db_path = Path(__file__).parent / "ml_insights.db"
batch_dir = Path(__file__).parent.parent / "batch_results"

print(f"Database: {db_path}")
print(f"Batch dir: {batch_dir}")
print(f"Batch dir exists: {batch_dir.exists()}")

json_files = list(batch_dir.glob('*.json'))
print(f"Found {len(json_files)} JSON files")

conn = sqlite3.connect(db_path)
c = conn.cursor()

imported = 0
skipped = 0

for json_file in sorted(json_files):
    print(f"\nProcessing: {json_file.name}")
    
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    # Parse date from filename
    parts = json_file.stem.split('_')
    scan_date = parts[2] if len(parts) >= 3 else datetime.now().strftime('%Y-%m-%d')
    
    stocks = data.get('stocks', [])
    passed = [s for s in stocks if s.get('passed_filter', False)]
    
    print(f"  Total stocks: {len(stocks)}, Passed filter: {len(passed)}")
    
    file_imported = 0
    for stock in passed:
        ticker = stock.get('ticker', '')
        if not ticker:
            continue
        
        # Get signals
        signals_list = stock.get('signals', [])
        signal_names = []
        for sig in signals_list:
            if isinstance(sig, dict):
                signal_names.append(sig.get('name', ''))
            else:
                signal_names.append(str(sig))
        signals_str = '|'.join(signal_names)
        
        # Market cap category
        cap = stock.get('market_cap', 0)
        if cap >= 200e9: cap_cat = 'MEGA'
        elif cap >= 10e9: cap_cat = 'LARGE'
        elif cap >= 2e9: cap_cat = 'MID'
        elif cap >= 300e6: cap_cat = 'SMALL'
        else: cap_cat = 'MICRO'
        
        try:
            c.execute('''
                INSERT OR IGNORE INTO imported_predictions 
                (ticker, scan_date, scan_price, signals, sector, 
                 market_cap_value, market_cap_category, total_score, 
                 rating, source_file, imported_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                ticker, scan_date, stock.get('current_price'),
                signals_str, stock.get('sector', 'Unknown'),
                cap, cap_cat, stock.get('total_score'),
                stock.get('rating', 'N/A'), json_file.name,
                datetime.now().isoformat()
            ))
            if c.rowcount > 0:
                imported += 1
                file_imported += 1
            else:
                skipped += 1
        except Exception as e:
            print(f"  Error on {ticker}: {e}")
    
    print(f"  Imported from this file: {file_imported}")

conn.commit()
conn.close()

print(f"\n{'='*50}")
print(f"TOTAL IMPORTED: {imported}")
print(f"SKIPPED (duplicates): {skipped}")

# Check distribution
conn = sqlite3.connect(db_path)
c = conn.cursor()
c.execute('SELECT SUBSTR(ticker, 1, 1) as letter, COUNT(*) FROM imported_predictions GROUP BY letter ORDER BY letter')
print(f"\nStocks by first letter:")
for r in c.fetchall():
    print(f"  {r[0]}: {r[1]}")
conn.close()
