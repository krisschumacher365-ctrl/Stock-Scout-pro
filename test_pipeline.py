"""
Test script to diagnose why stocks are failing filters
"""
import config

config.TEST_MODE = True
config.TEST_STOCK_COUNT = 5
config.DEBUG_MODE = True

from data_fetcher import DataFetcher
from fundamental_filter import FundamentalFilter
from technical_analyzer import TechnicalAnalyzer

df = DataFetcher()
tickers = df.get_stock_universe()[:5]
print(f'Testing first 5 stocks: {tickers}')
print()

ff = FundamentalFilter()
ta = TechnicalAnalyzer()

for ticker in tickers:
    print(f'--- {ticker} ---')
    data = df.fetch_stock_data(ticker)
    if data:
        print(f'  Price: ${data.get("current_price")}')
        print(f'  Market Cap: ${data.get("market_cap"):,.0f}' if data.get("market_cap") else '  Market Cap: None')
        hist = data.get("history")
        print(f'  History: {len(hist) if hist is not None and not hist.empty else 0} days')
        
        passed, reasons = ff.passes_filters(data)
        print(f'  Fundamental Filter: {"PASS" if passed else "FAIL"}')
        if not passed:
            print(f'    Reasons: {reasons}')
        
        tech = ta.analyze(data)
        print(f'  Technical Analysis: {"PASS" if tech else "FAIL - insufficient history"}')
    else:
        print(f'  FAILED TO FETCH DATA')
    print()
