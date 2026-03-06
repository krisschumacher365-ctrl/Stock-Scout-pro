# Test ML Scorer with news integration
from scout_simple import MLScorer

scorer = MLScorer()

# Test scoring NVDA (we have news for it)
result = scorer.score_stock(
    ticker='NVDA',
    signals=['Near 52W High', 'Above SMA50', 'Strong RSI'],
    sector='Technology'
)

print('NVDA Score Results:')
print(f'  ML Score: {result["ml_score"]}')
print(f'  Macro News Score: {result["news_score"]}')
print(f'  Stock News Score: {result["stock_news_score"]}')
print(f'  Combined Score: {result["combined_score"]}')
print(f'  Macro Environment: {result["macro_environment"]}')
print(f'  Stock News Sentiment: {result["stock_news_sentiment"]}')
print(f'  Confidence: {result["confidence"]}')

print('\nReasons:')
for r in result['reasons']:
    print(f'  {r}')

print('\nWarnings:')
for w in result['warnings']:
    print(f'  {w}')

# Also test TSLA (has negative news)
print('\n' + '='*60)
result2 = scorer.score_stock(
    ticker='TSLA',
    signals=['Near 52W High', 'High Volume'],
    sector='Consumer Cyclical'
)

print('TSLA Score Results:')
print(f'  ML Score: {result2["ml_score"]}')
print(f'  Stock News Score: {result2["stock_news_score"]}')
print(f'  Combined Score: {result2["combined_score"]}')
print(f'  Stock News Sentiment: {result2["stock_news_sentiment"]}')

print('\nReasons:')
for r in result2['reasons']:
    print(f'  {r}')

print('\nWarnings:')
for w in result2['warnings']:
    print(f'  {w}')
