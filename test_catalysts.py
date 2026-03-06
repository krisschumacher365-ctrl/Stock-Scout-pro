#!/usr/bin/env python3
"""Quick test of catalyst detection across stocks"""
import sys
sys.path.insert(0, '.')
from scout_simple import NewsSentiment, FinvizData
import time

news = NewsSentiment()
finviz = FinvizData()

tickers = ['GME', 'MRNA', 'NVDA', 'TSLA', 'SMCI', 'AMC', 'PLTR', 'SOFI', 'ARM', 'IONQ', 'COIN', 'HOOD']

print('CATALYST SCAN')
print('='*60)

found = 0
for t in tickers:
    try:
        fv = finviz.get_data(t)
        yh = news.get_yahoo_news(t)
        all_news = (fv.get('news', []) or []) + yh
        cats = news.detect_catalysts(all_news)
        if cats:
            for c in cats:
                found += 1
                s = '+' if c['is_positive'] else '-'
                print(f"[{s}] {t:5} | {c['type']:20} | {c['headline'][:40]}...")
    except Exception as e:
        print(f"Error on {t}: {e}")
    time.sleep(0.2)

print(f'\nFound {found} catalysts across {len(tickers)} stocks')
