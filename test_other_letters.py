import sys
sys.path.insert(0, '.')
import config
config.DEBUG_MODE = False

from data_fetcher import DataFetcher
from scorer import Scorer

df = DataFetcher()
scorer = Scorer()

test_tickers = ['MSFT', 'GOOGL', 'TSLA', 'NVDA', 'META', 'NFLX', 'BA', 'CAT', 'DIS', 'IBM']
print('Testing well-known non-A stocks:')
print()

for ticker in test_tickers:
    data = df.fetch_stock_data(ticker)
    if data:
        score_data = scorer.calculate_score(data, {}, {}, {})
        if score_data['passed_filter']:
            score = score_data['total_score']
            print(f'{ticker:6s}: Score = {score:5.1f} {"✅ QUALIFIED" if score >= 40 else "❌ Too Low"}')
        else:
            reasons = score_data.get('rejection_reasons', ['Unknown'])
            print(f'{ticker:6s}: FAILED - {reasons[0]}')
    else:
        print(f'{ticker:6s}: NO DATA')
