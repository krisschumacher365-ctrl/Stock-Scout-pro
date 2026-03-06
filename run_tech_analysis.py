"""Run technical factor analysis to populate the new table"""
import sys
sys.path.insert(0, '.')
from ml_analyzer import MLAnalyzer

print("=" * 60)
print("RUNNING TECHNICAL FACTOR ANALYSIS")
print("=" * 60)

analyzer = MLAnalyzer()

# Run technical factor analysis
print("\n📊 Analyzing technical factors (RSI, volatility, momentum)...")
result = analyzer.analyze_technical_factors()

if 'error' in result:
    print(f"❌ Error: {result['error']}")
else:
    print("\n✅ Technical factors analyzed!")
    for factor_type, buckets in result.items():
        print(f"\n  {factor_type}:")
        for bucket, stats in buckets.items():
            wr = stats['win_rate']
            n = stats['times_seen']
            status = "🟢" if wr >= 55 else ("🔴" if wr < 45 else "⚪")
            print(f"    {status} {bucket:25} WR={wr:5.1f}%  n={n}")

# Count total patterns
total_patterns = sum(len(v) for v in result.values()) if isinstance(result, dict) else 0
print(f"\n✅ Total technical patterns learned: {total_patterns}")
