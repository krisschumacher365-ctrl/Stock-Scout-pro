import yfinance as yf
import pandas as pd

# Oct 29 predictions
oct29_picks = [
    {'ticker': 'AEP', 'price': 122.11, 'predicted': 20, 'timeframe': '3-6 weeks'},
    {'ticker': 'AGYS', 'price': 133.43, 'predicted': 30, 'timeframe': '2-4 weeks'},
    {'ticker': 'ALNT', 'price': 56.69, 'predicted': 15, 'timeframe': '2-4 weeks'},
    {'ticker': 'ACNB', 'price': 48.04, 'predicted': 35, 'timeframe': '2-4 weeks'},
    {'ticker': 'AMG', 'price': 168.94, 'predicted': 15, 'timeframe': '3-6 weeks'},
    {'ticker': 'ALEX', 'price': 15.52, 'predicted': 25, 'timeframe': '1-3 weeks'},
    {'ticker': 'AHCO', 'price': 9.61, 'predicted': 20, 'timeframe': '1-3 weeks'},
    {'ticker': 'AIG', 'price': 77.11, 'predicted': 30, 'timeframe': '1-3 weeks'},
    {'ticker': 'ABX.TO', 'price': 52.89, 'predicted': 30, 'timeframe': '2-4 weeks'},
    {'ticker': 'ALRS', 'price': 22.22, 'predicted': 40, 'timeframe': '2-4 weeks'}
]

results = []
print("Comparing Oct 29 predictions with Dec 11 prices...\n")

for stock in oct29_picks:
    ticker = stock['ticker']
    try:
        data = yf.download(ticker, start='2025-12-10', end='2025-12-12', progress=False)
        if not data.empty:
            dec11_price = float(data['Close'].iloc[-1])
            oct29_price = float(stock['price'])
            actual_return = ((dec11_price - oct29_price) / oct29_price) * 100
            predicted = stock['predicted']
            hit = actual_return >= predicted
            
            results.append({
                'Ticker': ticker,
                'Oct 29': f"${oct29_price:.2f}",
                'Dec 11': f"${dec11_price:.2f}",
                'Predicted': f"{predicted}%",
                'Actual': f"{actual_return:.1f}%",
                'Hit?': 'YES' if hit else 'NO',
                'Timeframe': stock['timeframe']
            })
            
            status = 'HIT' if hit else 'MISS'
            print(f"{ticker:6} ${oct29_price:7.2f} -> ${dec11_price:7.2f} = {actual_return:+6.1f}% (pred: {predicted:+3}%)  [{status}]")
    except Exception as e:
        print(f"{ticker}: Error - {e}")

print(f"\n{'='*90}")
print("SUMMARY: Oct 29 -> Dec 11, 2025 (43 days / 6 weeks)")
print(f"{'='*90}\n")

df = pd.DataFrame(results)
print(df.to_string(index=False))

if results:
    hits = sum(1 for r in results if r['Hit?'] == 'YES')
    total = len(results)

    print(f"\n{'='*90}")
    print(f"Hits: {hits}/{total} ({hits/total*100:.0f}%)")
    print(f"Misses: {total-hits}/{total}")

    avg_pred = sum(s['predicted'] for s in oct29_picks) / len(oct29_picks)
    avg_actual = sum(float(r['Actual'].rstrip('%')) for r in results) / len(results)

    print(f"\nAverage Predicted Return: {avg_pred:.1f}%")
    print(f"Average Actual Return: {avg_actual:.1f}%")
    print(f"Prediction Accuracy: {avg_actual/avg_pred*100:.0f}%")
else:
    print("\nNo data retrieved. Possible rate limiting from Yahoo Finance.")
