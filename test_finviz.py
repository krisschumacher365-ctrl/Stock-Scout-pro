"""Test Finviz data scraping with new fields"""
from scout_simple import FinvizData

f = FinvizData()
data = f.get_data('AAPL')

print("AAPL Finviz Data:")
print(f"  P/E: {data.get('pe')}")
print(f"  Forward P/E: {data.get('forward_pe')}")
print(f"  PEG: {data.get('peg')}")
print(f"  Short Float: {data.get('short_float')}")
print(f"  Rating: {data.get('rating')}")
print(f"  Profit Margin: {data.get('profit_margin')}")
print(f"  Target: {data.get('target')}")
