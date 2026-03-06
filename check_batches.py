import json
from pathlib import Path

batch_dir = Path('batch_results')
files = [
    'batch_A-E_2025-12-11_07-17-37.json',
    'batch_F-J_2025-12-11_07-18-04.json',
    'batch_K-O_2025-12-11_07-18-39.json',
    'batch_P-T_2025-12-11_07-19-24.json',
    'batch_U-Z_2025-12-11_07-19-41.json'
]

for file in files:
    filepath = batch_dir / file
    with open(filepath) as f:
        data = json.load(f)
    stocks = data['stocks']
    print(f"\n{file}:")
    print(f"  Count: {len(stocks)}")
    if stocks:
        print(f"  Tickers: {', '.join([s['ticker'] for s in stocks])}")
        print(f"  Top score: {stocks[0]['total_score']:.1f}")
