# Test fresh news capture with improved categorization
from news_scorer import MacroNewsScorer
import sqlite3

scorer = MacroNewsScorer()
print('Fetching and analyzing current news...')
env = scorer.get_current_environment()

print(f'\nEnvironment Analysis:')
print(f'  Overall Sentiment: {env.get("overall_sentiment")}')
print(f'  Fed Stance: {env.get("fed_stance")}')
print(f'  Risk Appetite: {env.get("risk_appetite")}')
print(f'  Headlines Analyzed: {env.get("headlines_analyzed")}')
print(f'  Categories Found: {env.get("category_counts", {})}')

# Check what was captured
conn = sqlite3.connect('ml_insights.db')
c = conn.cursor()
c.execute('SELECT category, headline FROM news_events ORDER BY category')
print('\nNews events captured:')
for row in c.fetchall():
    print(f'  [{row[0]}] {row[1][:80]}')
conn.close()
