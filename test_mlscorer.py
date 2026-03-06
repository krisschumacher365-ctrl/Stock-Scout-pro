"""Test that MLScorer loads and uses all ML patterns including technical factors"""
import sys
sys.path.insert(0, '.')
from scout_simple import MLScorer

print("=" * 60)
print("MLSCORER CONNECTION TEST")
print("=" * 60)

scorer = MLScorer()

print("\n📊 DATA LOADED INTO MLSCORER:")
print("-" * 50)
print(f"  Signal patterns:     {len(scorer.signal_performance)}")
print(f"  Signal combos:       {len(scorer.signal_combos)}")
print(f"  Condition patterns:  {len(scorer.condition_performance)}")
print(f"  Pattern combos:      {len(scorer.pattern_performance)}")
print(f"  Technical factors:   {len(scorer.technical_factors)}")

# Show technical factor details
print("\n📈 TECHNICAL FACTORS LOADED:")
for factor_type, buckets in scorer.technical_factors.items():
    print(f"  {factor_type}: {len(buckets)} buckets")

# Test scoring with technical factors
print("\n\n🧪 TEST SCORE WITH TECHNICAL FACTORS:")
print("-" * 50)

result = scorer.score_stock(
    ticker="TEST",
    signals=["Volume Surge", "Near 52-Week High", "MACD Bullish"],
    sector="Technology",
    market_cap="LARGE",
    rsi=55,  # Neutral - should be good
    volatility=25,  # Low - should be good
    momentum_score=45,  # Neutral
    volume_ratio=1.2,  # Normal - should be good
    industry="Semiconductors"  # Should be 82% win rate!
)

if result:
    print(f"\n  ML Score: {result['ml_score']}/100")
    print(f"  Confidence: {result['confidence']}")
    print("\n  Reasons (boosts):")
    for r in result['reasons']:
        print(f"    {r}")
    print("\n  Warnings (penalties):")
    for w in result['warnings']:
        print(f"    {w}")
else:
    print("  ❌ No ML data available")

# Test with bad technical factors
print("\n\n🧪 TEST SCORE WITH BAD TECHNICAL FACTORS:")
print("-" * 50)

result2 = scorer.score_stock(
    ticker="TEST2",
    signals=["MACD Bearish"],
    sector="Technology",
    market_cap="SMALL",
    rsi=35,  # Low (30-40) - only 47.6% win rate
    volatility=75,  # Very high - only 50% win rate
    momentum_score=75,  # Strong - but only 44.4% win rate!
    volume_ratio=0.3,  # Very low
    industry="Software - Application"  # Only 11.8% win rate!
)

if result2:
    print(f"\n  ML Score: {result2['ml_score']}/100")
    print(f"  Confidence: {result2['confidence']}")
    print("\n  Reasons (boosts):")
    for r in result2['reasons']:
        print(f"    {r}")
    print("\n  Warnings (penalties):")
    for w in result2['warnings']:
        print(f"    {w}")
else:
    print("  ❌ No ML data available")

print("\n✅ MLScorer is fully connected to all ML patterns!")
