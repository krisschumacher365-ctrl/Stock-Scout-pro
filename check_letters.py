import pandas as pd

df = pd.read_csv('reports/stock_report_2025-12-11_07-19-43.csv')
print(f'Total stocks: {len(df)}')
print('\nBreakdown by letter group:')

letter_groups = {
    'A-E': 'ABCDE',
    'F-J': 'FGHIJ',
    'K-O': 'KLMNO',
    'P-T': 'PQRST',
    'U-Z': 'UVWXYZ'
}

for group_name, letters in letter_groups.items():
    stocks = df[df['Ticker'].str[0].isin(list(letters))]
    if len(stocks) > 0:
        print(f'\n{group_name}: {len(stocks)} stocks')
        print(f'  Top 3:')
        for idx, row in stocks.head(3).iterrows():
            print(f'    {row["Ticker"]}: {row["Total_Score"]:.1f}')
