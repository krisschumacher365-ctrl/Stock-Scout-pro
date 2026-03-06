from data_fetcher import DataFetcher

df = DataFetcher()
tickers = df.get_stock_universe()

print(f'Total stocks: {len(tickers)}')
print()

# Find where A stocks end
a_count = 0
first_b_pos = None
for i, ticker in enumerate(tickers):
    if ticker[0] == 'A':
        a_count += 1
    elif ticker[0] == 'B' and first_b_pos is None:
        first_b_pos = i
        print(f'Last "A" stock: Position {i-1} = {tickers[i-1]}')
        print(f'First "B" stock: Position {i} = {tickers[i]}')
        break

print()
print(f'Total "A" stocks: {a_count}')
print(f'Percentage of universe: {a_count/len(tickers)*100:.1f}%')
print()
print('First 5 "B" stocks:')
for i in range(first_b_pos, min(first_b_pos + 5, len(tickers))):
    print(f'  Position {i}: {tickers[i]}')
