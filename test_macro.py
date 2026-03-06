"""Debug macro scoring"""
from news_scorer import MacroNewsScorer

scorer = MacroNewsScorer()
env = scorer.get_current_environment()

print('=== CURRENT ENVIRONMENT ===')
for k, v in env.items():
    print(f'{k}: {v}')

# Test scoring
result = scorer.score_stock('AAPL', 'Technology')
print()
print('=== AAPL SCORE ===')
print(f'Score: {result["news_score"]}')
print(f'Environment: {result["environment"]}')
print(f'Reasons: {result["reasons"]}')
print(f'Warnings: {result["warnings"]}')

# Test non-tech
result2 = scorer.score_stock('XOM', 'Energy')
print()
print('=== XOM (Energy) SCORE ===')
print(f'Score: {result2["news_score"]}')
print(f'Reasons: {result2["reasons"]}')
print(f'Warnings: {result2["warnings"]}')
