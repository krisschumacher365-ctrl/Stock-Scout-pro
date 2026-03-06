"""Debug specific headline"""
import re

headline = "Tech stocks today: Nvidia stock rises as guidance signals AI boom alive and well"
headline_lower = headline.lower()

keywords = ['nvidia rises', 'ai boom']

for kw in keywords:
    pattern = r'\b' + re.escape(kw) + r'\b'
    match = re.search(pattern, headline_lower)
    print(f"'{kw}' in '{headline_lower[:50]}...'")
    print(f"  Pattern: {pattern}")
    print(f"  Match: {match}")
