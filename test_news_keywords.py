# Test what's triggering false positives in news categorization
import re

headlines = [
    "One Of Warren Buffett's Last Moves as CEO of Berkshire Hathaway Was Selling",
    "Shopify Inc's (SHOP) Target Price Lowered Amid Lower Software Valuation Concerns",
    "Howmet Aerospace (HWM) Positioned to Benefit from Increasing Demand",
    "40% of adults worry they won't have enough for retirement or fear they won't be able to retire",
    # Real macro headlines that SHOULD match
    "Fed signals rate cut may come in September meeting",
    "Russia-Ukraine war escalates as tensions rise",
    "Stock market correction fears grip Wall Street",
]

keywords = {
    'geopolitical_risk': ['war', 'invasion', 'conflict', 'sanctions', 'tariffs', 'trade war', 'military', 'attack', 'missile', 'escalation', 'tensions'],
    'fed_dovish': ['rate cut', 'dovish', 'pivot', 'pause', 'easing', 'fed lowers', 'rate decrease', 'quantitative easing', 'soft landing'],
    'risk_off': ['sell-off', 'crash', 'bear market', 'correction', 'fear', 'vix spikes', 'panic', 'flight to safety'],
}

print("Testing WITH word boundary regex (should NOT match false positives):")
print("=" * 80)
for headline in headlines:
    hl = headline.lower()
    for cat, kws in keywords.items():
        for kw in kws:
            # Word boundary regex
            pattern = r'\b' + re.escape(kw) + r'\b'
            if re.search(pattern, hl):
                print(f'MATCH: "{kw}" in "{headline[:60]}..." -> {cat}')
