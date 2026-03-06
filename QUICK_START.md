# Quick Start Guide - Multi-Source Stock Scanner

## ✅ Implementation Complete! 

Your stock scanner has been upgraded from 536 stocks (2 sources) to **2,500-4,000 stocks (7+ sources)** with cross-validation!

---

## 🚀 Run Your First Scan (No Setup Required)

```bash
cd stock-analyzer
python main.py
```

**That's it!** The scanner will:
- Fetch from 7 data sources
- Cross-validate prices and fundamentals
- Add insider trading signals
- Calculate short squeeze potential
- Generate HTML + CSV reports

**Expected runtime:** 3-6 hours for full scan (2,500-4,000 stocks)

---

## 🧪 Quick Test First? (Recommended)

Edit `config.py`:
```python
TEST_MODE = True
TEST_STOCK_COUNT = 50  # Start with just 50 stocks
```

Run: `python main.py`

**Expected:** ~5-10 minutes, verify everything works

---

## 🔑 Optional: Add API Keys (Better Data Quality)

### Why?
- Cross-validates prices across 3 sources (vs 1)
- Cross-validates fundamentals across 2 sources (vs 1)
- Higher confidence scores
- Detects data anomalies

### Free API Keys:

**1. IEX Cloud** (500k messages/month free)
- Go to: https://iexcloud.io/cloud-login#/register
- Sign up (free)
- Copy your publishable API key (starts with `pk_`)

**2. Financial Modeling Prep** (250 calls/day free)
- Go to: https://site.financialmodelingprep.com/developer/docs
- Sign up (free)
- Copy your API key

### Configure in `config.py`:
```python
# Line ~124
IEX_API_KEY = "pk_your_key_here"  # Paste your IEX key
FMP_API_KEY = "your_key_here"      # Paste your FMP key

# Enable the sources
ENABLE_IEX_CLOUD = True
ENABLE_FMP_API = True
```

---

## 📊 What You'll Get

### Two Reports:

**1. Main Report** (`reports/stock_analysis_YYYY-MM-DD_HHMMSS.html`)
- Top 20 stocks with score ≥50
- All 7 component scores
- Data confidence grades
- Insider signals
- Short interest analysis

**2. Low-Price Report** (`reports/low_price_stocks_YYYY-MM-DD_HHMMSS.html`)
- Stocks under $50 with score ≥25
- More aggressive thresholds
- Penny stock opportunities

### Plus CSV Exports:
- `stock_analysis_YYYY-MM-DD_HHMMSS.csv`
- `low_price_stocks_YYYY-MM-DD_HHMMSS.csv`

---

## 🎯 New Features You Have Now

### 1. **Expanded Stock Universe**
- ✅ S&P 500 (~500 stocks)
- ✅ NASDAQ 100 (~100 stocks)
- ✅ TSX (~25 stocks)
- ✅ **Russell 2000** (~2,000 small-caps) ⭐ NEW
- ✅ **Finviz** (~1,000+ penny stocks) ⭐ NEW
- ✅ **OTC Markets** (~500+ OTC stocks) ⭐ NEW

**Total: 2,500-4,000 stocks** (was 536)

### 2. **Data Cross-Validation**
- Prices validated across Yahoo + IEX + FMP
- Fundamentals validated across Yahoo + FMP
- Confidence scores (A+ to F)
- Variance warnings

### 3. **Insider Trading Signals**
- Tracks last 30 days of insider activity
- Bullish: Recent insider buying
- Bearish: Heavy insider selling
- Score: 0-100 (50=neutral)

### 4. **Short Interest Analysis**
- Short % of float
- Short squeeze potential
- Combines with fundamental strength
- Signals: HIGH_SQUEEZE, MODERATE_SQUEEZE, BEARISH

### 5. **Enhanced Scoring**
- 7 components (was 4)
- Data confidence: 5%
- Insider activity: 5%
- Short interest: 5%
- More accurate stock ranking

---

## 🎛️ Customize Settings

### Stock Universe (Enable/Disable Sources):
```python
# In config.py (~line 130)
ENABLE_YAHOO_FINANCE = True      # Keep this True
ENABLE_FINVIZ = True             # Penny stocks & small-caps
ENABLE_RUSSELL2000 = True        # Russell 2000 index
ENABLE_OTC_MARKETS = True        # OTC penny stocks
ENABLE_INSIDER_TRADING = True    # Insider signals
ENABLE_SHORT_INTEREST = True     # Short data
```

### Score Weights (Must Total 100):
```python
# In config.py (~line 95)
WEIGHTS = {
    'technical_score': 35,       # Chart patterns
    'fundamental_score': 25,     # Financial health
    'volume_score': 15,          # Trading activity
    'momentum_score': 10,        # Price trends
    'data_confidence': 5,        # Data quality ⭐ NEW
    'insider_activity': 5,       # Insider signals ⭐ NEW
    'short_interest': 5          # Squeeze potential ⭐ NEW
}
```

### Minimum Thresholds:
```python
# In config.py
MIN_SCORE_FOR_REPORT = 50        # Main report threshold
LOW_PRICE_MIN_SCORE = 25         # Low-price report threshold
LOW_PRICE_THRESHOLD = 50         # Max price for "low-price"
```

---

## 📈 Reading the Reports

### Component Scores (Each 0-100):

**Traditional Scores:**
- **Fundamental (25%):** P/E, ROE, margins, debt, growth
- **Technical (35%):** RSI, moving averages, chart patterns
- **Momentum (10%):** Recent price trends
- **Volume (15%):** Trading activity vs average

**NEW Scores:**
- **Data Confidence (5%):** Quality of data from cross-validation
  - 90-100: Excellent (A+/A)
  - 70-89: Good (B+/B)
  - 50-69: Fair (C+/C)
  - <50: Poor (D/F)

- **Insider Activity (5%):** Insider buying/selling signals
  - 65-100: BULLISH (recent insider buying)
  - 35-65: NEUTRAL (no significant activity)
  - 0-35: BEARISH (heavy insider selling)

- **Short Interest (5%):** Short squeeze potential
  - High score + high short % = SQUEEZE POTENTIAL
  - High score + low short % = Low short interest (neutral)
  - Low score + high short % = Justified bearishness

---

## 🔍 Example: Reading a Stock Card

```
TICKER: XYZ | Price: $25.50 | Market Cap: $500M
Score: 78.5 | Rating: GOOD | Potential: 25% in 2-4 weeks

Component Scores:
Fundamental: 70 | Technical: 85 | Momentum: 75 | Volume: 80
🎯 Data Confidence: 90 | 📊 Insider: 75 | 🔥 Short Interest: 65

Reasons:
✓ Strong fundamentals (score: 70/100)
✓ Bullish technical setup (score: 85/100)
✓ Recent insider buying ($500k net)
✓ 15% short interest + strong fundamentals = squeeze potential

Warnings:
⚠️ Micro-cap ($500M) - Higher risk
```

**What this means:**
- Overall strong stock (78.5/100)
- Good data quality (90% confidence)
- Insiders are buying (75 = bullish)
- Short squeeze possible (65 score + 15% short interest)
- Higher risk due to small size

---

## ⚙️ Performance Tuning

### Faster Scanning:
```python
# In config.py
MAX_WORKERS = 20          # More parallel workers (was 10)
API_DELAY = 0.05          # Faster API calls (was 0.1)
```

### Slower/Safer:
```python
MAX_WORKERS = 5           # Fewer workers
API_DELAY = 0.2           # Slower API calls
```

---

## 🛠️ Troubleshooting

### "Only found 536 stocks" (not 2,500-4,000)
**Check:** `config.py` → ENABLE_FINVIZ, ENABLE_RUSSELL2000, ENABLE_OTC_MARKETS all = True

### "ImportError: No module named 'data_sources'"
**Fix:** Make sure `data_sources/__init__.py` exists

### "Low confidence scores"
**Solution:** Add IEX and FMP API keys for cross-validation

### "Web scraping failed"
**Info:** Normal - fallback data will be used automatically

### "Too slow"
**Fix:** Increase MAX_WORKERS or enable TEST_MODE for smaller scan

---

## 📁 File Structure

```
stock-analyzer/
├── main.py                          # Run this!
├── config.py                        # Customize settings here
├── data_fetcher.py                  # Orchestrates all sources
├── scorer.py                        # Calculates 7 scores
├── reporter.py                      # Generates HTML reports
│
├── data_sources/                    # NEW: 7 data sources
│   ├── __init__.py
│   ├── finviz_scraper.py           # Penny stocks
│   ├── russell_2000.py             # Small-caps
│   ├── otc_markets.py              # OTC stocks
│   ├── iex_cloud.py                # Price validation
│   ├── fmp_api.py                  # Fundamental validation
│   ├── insider_trading.py          # Insider signals
│   └── short_interest.py           # Short data
│
├── validators/                      # NEW: Cross-validation
│   ├── __init__.py
│   ├── price_validator.py          # Price cross-check
│   ├── fundamental_validator.py    # Fundamental cross-check
│   └── confidence_scorer.py        # Data quality scoring
│
└── reports/                         # Generated reports
    ├── stock_analysis_*.html
    ├── stock_analysis_*.csv
    ├── low_price_stocks_*.html
    └── low_price_stocks_*.csv
```

---

## 🎓 Learn More

- **MULTI_SOURCE_COMPLETE.md** - Full technical documentation
- **MULTI_SOURCE_STRATEGY.md** - Original expansion plan
- **COMPLETED_DATA_SOURCES.md** - Data source analysis
- **TRIPLE_AGGRESSIVE_SUCCESS.md** - Settings guide

---

## ✨ You Now Have:

✅ 4-7x more stocks (2,500-4,000 vs 536)  
✅ 7 data sources (was 2)  
✅ Cross-validated prices (3 sources)  
✅ Cross-validated fundamentals (2 sources)  
✅ Insider trading signals  
✅ Short squeeze analysis  
✅ Data confidence scoring  
✅ 7 scoring components (was 4)  

**Ready to find your next stock opportunity!** 🚀

---

**Got questions?** Check the troubleshooting section above or review the detailed docs.

**Happy Scanning!** 📊💰
