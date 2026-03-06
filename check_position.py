from data_fetcher import DataFetcher

df = DataFetcher()
tickers = df.get_stock_universe()

print(f'Total stocks: {len(tickers)}')
print()

# Check key positions from the scan
print('Position 450 (402 qualified, 89% pass rate):')
print(f'  Ticker at 450: {tickers[449]}')
print()

print('Position 500-550 (402 qualified - STOPPED increasing):')
for i in range(500, 551, 10):
    print(f'  Position {i}: {tickers[i-1]}')
print()

print('Position 1000 (442 qualified - started increasing again):')
print(f'  Ticker at 1000: {tickers[999]}')
print()

# Find transitions
print('First stock of each letter (A-D):')
current_letter = ''
for i, ticker in enumerate(tickers[:600]):
    if ticker[0] != current_letter:
        current_letter = ticker[0]
        print(f'  {current_letter}: Position {i+1} - {ticker}')
        if current_letter == 'D':
            break
