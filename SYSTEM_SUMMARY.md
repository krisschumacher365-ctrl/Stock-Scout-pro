# Stock Analyzer - Complete System Summary

## 🎯 Mission
Daily scan all stocks available on Wealthsimple to identify opportunities with high probability of rising, before they rise.

---

## 📦 Three Core Tools

### 1. **Batch Scanner** (`run_batch_scan.py`)
- Scans ALL stocks A-Z (2,644 tickers)
- Finds stocks with strong momentum (already rising)
- Good for trending/momentum plays
- **Run during market hours** (9:30 AM - 4:00 PM EST)
- Time: ~2 minutes with cache, ~30-50 minutes fresh

**Use when:** You want to ride existing trends

### 2. **Early Growth Detector** (`early_growth_detector.py`)
- Analyzes existing scan results
- Finds stocks BEFORE they rise (oversold, undervalued)
- Good for value investing & better entry prices
- **Works anytime** (offline, after market close)
- Time: ~30 seconds

**Use when:** You want to buy before the crowd

### 3. **Performance Tracker** (`performance_tracker.py`)
- Logs every prediction automatically
- Validates against actual results
- Shows what works & what doesn't
- Helps AI learn and improve
- **Run after 1+ days** to validate

**Use when:** You want to verify accuracy and improve the system

---

## 📊 Daily Workflow

### Morning (Market Hours)
```powershell
# 1. Run comprehensive scan
python run_batch_scan.py

# This will:
# - Scan all 2,644 stocks
# - Generate HTML/CSV/JSON reports
# - Auto-log predictions for tracking
```

### Evening (After Market Close)
```powershell
# 2. Find early opportunities
python early_growth_detector.py

# This will:
# - Analyze morning's scan results
# - Find oversold/undervalued stocks
# - Generate early growth report
# - Auto-log predictions for tracking
```

### Weekly (After 7+ Days)
```powershell
# 3. Validate predictions
python performance_tracker.py

# This will:
# - Check actual performance vs. predictions
# - Calculate accuracy metrics
# - Generate performance report
# - Identify which strategies work best
```

---

## 📁 File Structure

```
stock-analyzer/
│
├── Core Scripts
│   ├── main.py                      # Single scan (legacy)
│   ├── run_batch_scan.py            # ⭐ Batch scanner (use this)
│   ├── early_growth_detector.py     # ⭐ Find pre-breakouts
│   └── performance_tracker.py       # ⭐ Validate & learn
│
├── Modules
│   ├── batch_scanner.py             # Batch management
│   ├── data_fetcher.py              # Multi-source data
│   ├── scorer.py                    # Stock scoring logic
│   ├── technical_analyzer.py        # Technical indicators
│   ├── fundamental_filter.py        # Financial health checks
│   ├── reporter.py                  # Report generation
│   └── comparison_analyzer.py       # Day-over-day tracking
│
├── Data Sources
│   └── data_sources/
│       ├── finviz_scraper.py
│       ├── russell_2000.py
│       ├── otc_markets.py
│       ├── alpha_vantage.py         # ✅ API key configured
│       └── ...
│
├── Configuration
│   ├── config.py                    # All settings (adjust here)
│   └── requirements.txt             # Python dependencies
│
├── Outputs
│   ├── reports/                     # HTML/CSV/JSON reports
│   ├── batch_results/               # Intermediate batch data
│   ├── performance_logs/            # Prediction tracking
│   └── cache/                       # Cached data
│
└── Documentation
    ├── README.md                    # Project overview
    ├── BATCH_SCANNING_GUIDE.md      # How to use batch scanner
    ├── EARLY_GROWTH_GUIDE.md        # How to find pre-breakouts
    ├── PERFORMANCE_TRACKING_GUIDE.md # How to validate predictions
    ├── PROGRAM_GOALS_CHECKLIST.md   # Project goals
    └── ESSENTIAL_FILES.md           # What to keep
```

---

## 🔧 Configuration (`config.py`)

### Key Settings You Can Adjust

**Scanning Scope:**
```python
MIN_MARKET_CAP = 10              # $10M minimum (includes micro-caps)
MIN_AVG_VOLUME = 10000           # 10k shares/day minimum
MIN_STOCK_PRICE = 0.10           # $0.10 minimum (penny stocks included)
MAX_STOCK_PRICE = None           # No limit
```

**Filtering:**
```python
REQUIRE_PROFITABLE = False       # Allow unprofitable growth stocks
MAX_DEBT_TO_EQUITY = None        # No hard limit (just warnings)
MIN_CURRENT_RATIO = None         # No liquidity requirement
```

**Technical Analysis:**
```python
RSI_MIN = 40                     # RSI range for bullish signals
RSI_MAX = 75
MA_SHORT = 20                    # Moving average periods
MA_MEDIUM = 50
MA_LONG = 200
```

**Performance:**
```python
MAX_WORKERS = 10                 # Parallel processing threads
API_DELAY = 0.1                  # Delay between API calls
CACHE_EXPIRY = 3600              # 1 hour cache
```

---

## 📈 Understanding Scores

### Standard Report Scoring (0-100)
- **Fundamental Score** (25%): Financial health, growth, profitability
- **Technical Score** (30%): Chart patterns, indicators, support/resistance
- **Momentum Score** (25%): Price movement, trend strength
- **Volume Score** (20%): Trading activity, liquidity

**Rating Scale:**
- 70-100: EXCELLENT
- 60-69: GOOD  
- 50-59: FAIR
- 0-49: POOR (not shown in reports)

### Early Growth Scoring (0-100)
- **Oversold** (20 pts): Low RSI (30-45 range)
- **Undervalued** (20 pts): Below moving averages
- **Accumulation** (15 pts): Dipping with high volume
- **Strong Foundation** (25 pts): Good fundamentals despite low price
- **Value Metrics** (20 pts): Low P/E, P/B ratios
- **Penalty** (-20 pts): Already overbought

**Minimum to qualify:** 40/100

---

## 🎯 Strategy Guide

### Momentum Strategy (Standard Report)
- **Best for:** Short-term trades (days to weeks)
- **Entry:** Buy stocks with high technical scores
- **Exit:** Sell when technical score drops or hits resistance
- **Risk:** Medium (already proven trend)

### Value Strategy (Early Growth Report)
- **Best for:** Medium-term holds (weeks to months)
- **Entry:** Buy oversold stocks with strong fundamentals
- **Exit:** Sell when they appear in standard report (momentum confirmed)
- **Risk:** Higher (unproven turnaround)

### Combined Strategy (Recommended)
1. **Scout** with Early Growth Detector (find undervalued)
2. **Monitor** until price stabilizes
3. **Enter** on first signs of reversal
4. **Confirm** when it appears in Standard Report
5. **Hold** while momentum continues
6. **Exit** when momentum fades

---

## ⚠️ Risk Management

**The system does NOT:**
- ❌ Provide financial advice
- ❌ Guarantee returns
- ❌ Account for news/events
- ❌ Replace your own research

**You MUST:**
- ✅ Do your own due diligence
- ✅ Check news and catalysts
- ✅ Verify fundamentals are sound
- ✅ Use stop losses
- ✅ Diversify your portfolio
- ✅ Never invest more than you can afford to lose

---

## 🔄 Continuous Improvement

### Week 1-4: Data Collection
- Run scans daily
- Build prediction history
- Track which picks work

### Month 2: First Analysis
- Review performance reports
- Identify successful patterns
- Adjust `config.py` settings

### Month 3+: Optimization
- Fine-tune scoring weights
- Add/remove filters
- Improve accuracy over time

**Target Goals:**
- 60%+ accuracy rate (realistic)
- 70%+ accuracy (excellent)
- 15%+ average returns on winners

---

## 🆘 Troubleshooting

**"Scan stopped early / only A-B stocks"**
- Market is closed or API rate limited
- Use existing reports from morning scan
- Increase `API_DELAY` in config.py

**"No early growth candidates found"**
- Need successful batch results first
- Run `run_batch_scan.py` during market hours
- Check that batch_results/ has recent files

**"HTTP 401 errors"**
- Yahoo Finance rate limiting
- Wait 30+ minutes between scans
- Run during market hours only

**"No predictions to validate"**
- Need to wait 1+ days after logging
- Run scans first to build prediction history

---

## 📚 Documentation

- **BATCH_SCANNING_GUIDE.md** - How batch scanning works
- **EARLY_GROWTH_GUIDE.md** - Finding pre-breakout stocks  
- **PERFORMANCE_TRACKING_GUIDE.md** - Validation system
- **PROGRAM_GOALS_CHECKLIST.md** - Project objectives
- **ESSENTIAL_FILES.md** - File management

---

## 🚀 Quick Start

```powershell
# 1. Install dependencies (first time only)
pip install -r requirements.txt

# 2. Morning scan (during market hours)
python run_batch_scan.py

# 3. Evening analysis (anytime)
python early_growth_detector.py

# 4. Weekly validation (after 7+ days)
python performance_tracker.py

# 5. View reports
# Open: reports/stock_report_*.html (standard)
# Open: reports/early_growth_opportunities_*.txt (early growth)
# Open: performance_logs/performance_report_*.txt (validation)
```

---

## 💡 Pro Tips

1. **Run scans in the morning** (market hours) for best data
2. **Use early growth detector in the evening** to research picks
3. **Validate weekly** to track accuracy and improve
4. **Cross-reference both reports** - if a stock appears in both, strong signal!
5. **Check news** before buying any recommendation
6. **Start small** - test the system with paper trading first
7. **Keep logs** - performance tracking makes the AI smarter over time

---

## 🎓 Learning Resources

- Yahoo Finance: News & fundamentals
- TradingView: Charts & technical analysis
- Wealthsimple: Your trading platform
- This system: Screening & early detection

**Remember:** This is a tool, not a crystal ball. Always do your own research!

---

**Questions? Check the guides in the documentation folder or review the code comments.**

Good luck and happy trading! 📈🚀
