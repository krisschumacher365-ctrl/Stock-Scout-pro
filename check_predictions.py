"""Check what prediction data is available for ML"""
from ml_analyzer import MLAnalyzer

analyzer = MLAnalyzer()
preds = analyzer.get_predictions_with_outcomes()
print(f"Total predictions with outcomes: {len(preds)}")

# Check sources
imported = [p for p in preds if p.get('source') == 'imported']
tracker = [p for p in preds if p.get('source') != 'imported']
print(f"\nSources:")
print(f"  From batch imports: {len(imported)}")
print(f"  From predictions.db: {len(tracker)}")

# Check date range
dates = sorted(set(p.get('scan_date', 'N/A') for p in preds))
print(f"\nDate range: {dates[0]} to {dates[-1]}")
print(f"All dates: {dates}")

# Check if recent data has outcomes
recent = [p for p in tracker if p.get('scan_date', '') >= '2026-01-25']
with_outcomes = [p for p in recent if p.get('correct_1m') is not None or p.get('correct_1w') is not None]
print(f"\nRecent predictions (Jan 25+): {len(recent)}")
print(f"  With outcomes (price data): {len(with_outcomes)}")
