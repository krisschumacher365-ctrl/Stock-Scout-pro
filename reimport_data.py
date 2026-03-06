"""Re-import batch data to capture enhanced fields"""
import sys
sys.path.insert(0, '.')
from ml_analyzer import MLAnalyzer

print("=" * 50)
print("RE-IMPORTING BATCH DATA WITH ENHANCED FIELDS")
print("=" * 50)

analyzer = MLAnalyzer()

def progress(msg, pct):
    print(f"  {msg}")

result = analyzer.import_batch_results(progress_callback=progress)

print("\n" + "=" * 50)
print("IMPORT RESULTS")
print("=" * 50)
for key, value in result.items():
    print(f"  {key}: {value}")

print("\n✅ Re-import complete! Now run check_data.py to verify.")
