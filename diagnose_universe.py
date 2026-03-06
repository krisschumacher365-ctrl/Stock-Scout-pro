import sys
sys.path.append('.')
from data_fetcher import DataFetcher
from batch_scanner import BatchScanner

print("Fetching ticker universe...")
fetcher = DataFetcher()
all_tickers = fetcher.get_stock_universe()

print(f"\nTotal tickers: {len(all_tickers)}")

# Check letter distribution
from collections import Counter
first_letters = Counter(ticker[0].upper() for ticker in all_tickers)

print("\nLetter distribution:")
for letter in sorted(first_letters.keys()):
    print(f"  {letter}: {first_letters[letter]} tickers")

# Show batch split
print("\n\nBatch splitting:")
scanner = BatchScanner()
batches = scanner.split_tickers_by_letter(all_tickers, letters_per_batch=5)

for batch_name, ticker_list in batches.items():
    print(f"\n{batch_name}: {len(ticker_list)} tickers")
    if len(ticker_list) > 0:
        print(f"  Sample (first 10): {', '.join(ticker_list[:10])}")
