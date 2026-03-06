import json, os

files = sorted(
    [f for f in os.listdir('batch_results') if f.startswith('scan_') and f.endswith('.json')],
    key=lambda f: os.path.getmtime(f'batch_results/{f}'), reverse=True
)[:6]

for fname in files:
    data = json.load(open(f'batch_results/{fname}'))
    ml = [d.get('ml_score') for d in data if d.get('ml_score')]
    top_ml = sorted(ml, reverse=True)[:5] if ml else []
    above60 = len([s for s in ml if s >= 60])
    scan_type = 'PRE-BREAKOUT' if 'prebreakout' in fname else 'BREAKOUT'
    ts_first = data[0].get('timestamp', '')[:19] if data else ''
    ts_last = data[-1].get('timestamp', '')[:19] if data else ''
    
    print(f"{scan_type}: {len(data)} stocks | ML: {min(ml):.0f}-{max(ml):.0f} | Above 60: {above60}")
    print(f"  File: {fname}")
    print(f"  Time: {ts_first} -> {ts_last}")
    print(f"  Top ML: {top_ml}")
    print()
