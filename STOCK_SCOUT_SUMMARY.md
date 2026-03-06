# 🦅 Stock Scout - Complete Summary
## Last Updated: January 27, 2026

---

## 🎯 Overview

**Stock Scout** is a Tkinter-based stock scanning application that identifies breakout opportunities and tracks prediction accuracy over time. Built for personal use with a God Emperor of Dune theme.

---

## 📁 Main Files

| File | Lines | Purpose |
|------|-------|---------|
| `scout_simple.py` | ~3,370 | Main Stock Scout GUI application |
| `prediction_tracker.py` | ~1,280 | Tracks prediction accuracy over time |
| `predictions.db` | SQLite | Database storing all predictions |
| `watchlist.json` | JSON | Saved watchlist stocks |

---

## 🖥️ Application Flow

```
┌─────────────────────────────────────────────────┐
│  1. COVER PAGE (🏜️)                             │
│     └── Random God Emperor of Dune quote        │
│     └── Click "Proceed" to continue             │
├─────────────────────────────────────────────────┤
│  2. WIZARD TAB (🔐)                             │
│     └── Password: "gandalf" (secret!)           │
│     └── LOTR Easter eggs for wrong guesses      │
├─────────────────────────────────────────────────┤
│  3. MAIN TABS (after login):                    │
│     ├── 🔍 Scan - Analyze individual stocks     │
│     ├── ⭐ Watchlist - Track saved stocks       │
│     ├── 🔥 Breakouts - Already breaking out     │
│     ├── 🎯 Pre-Breakout - ABOUT to break out    │
│     ├── 🔎 Discover - Search any ticker         │
│     └── 📖 How It Works - Scoring explanation   │
└─────────────────────────────────────────────────┘
```

---

## 🔥 Breakout Scanner

**Purpose:** Find stocks CURRENTLY showing breakout signals

### Signals Scored:
| Signal | Points | Description |
|--------|--------|-------------|
| 📊 Volume Surge | +25 | 1.5x+ average volume |
| 📈 Near 52-Week High | +20 | Within 10% of high |
| 🔥 Strong Momentum | +25 | +10% in 2 weeks |
| ↗️ Bullish MA Cross | +15 | MA20 > MA50 |
| 🟢 Insider Buying | +30 | Recent insider purchases |
| 🚀 Short Squeeze | +25 | High short interest |
| 📉 RSI Bounce | +15 | Oversold recovery |
| 🎯 Analyst Target | +15 | +20% upside target |
| 🏦 Institutional Buying | +20 | Big money flowing in |

### Data Sources:
- **Yahoo Finance** - Price, volume, fundamentals
- **OpenInsider** - Insider trading activity
- **Finviz** - Analyst ratings, short interest, RSI
- **StockTwits** - Social sentiment
- **News Headlines** - Sentiment analysis

---

## 🎯 Pre-Breakout Scanner

**Purpose:** Find stocks SETTING UP for breakout (before the move happens!)

### Signals Scored:
| Signal | Points | Description |
|--------|--------|-------------|
| 📊 Tight Range | +15 | <8% range in 10 days |
| 🔧 Range Contracting | +10 | Range narrowing over time |
| 🤫 Quiet Volume | +15 | <60% of average volume |
| 📈 Near 52w High | +15 | 5-15% below high |
| 📐 Higher Lows | +15 | Pattern of rising bottoms |
| ⚖️ RSI Neutral | +10 | RSI between 40-60 |
| 🎯 Bollinger Squeeze | +15 | Bands tightening |
| ↗️ MAs Converging | +10 | Moving averages coming together |
| 🟢 Insider Buying | +15 | Quiet accumulation |
| 📅 Upcoming Earnings | +10 | Earnings within 30 days |
| 🏦 Institutional Acc. | +12 | 1-3% increase in inst. ownership |

---

## 🔎 Discover Tab

### Features:
- **Search Any Ticker** - Works for:
  - US stocks (AAPL, NVDA, TSLA)
  - Canadian stocks (.TO, .V suffix)
  - Crypto (-USD suffix: BTC-USD, ETH-USD)

- **Quick Links** (opens in browser):
  - Yahoo Finance, Finviz, TradingView
  - SEC Edgar, OpenInsider
  - MarketWatch, Seeking Alpha, Stock Analysis

- **Stock Directory** (pre-built lists):
  - Blue Chip Mega-caps
  - AI & Tech, Semiconductors
  - Electric Vehicles
  - Biotech, Healthcare
  - Energy, Financials
  - REITs, Retail
  - Canadian stocks
  - Crypto currencies

---

## 📊 Prediction Tracker

**Purpose:** Track whether predictions were correct over time

### Checkpoints:
| Period | Days | Column |
|--------|------|--------|
| 1 Week | 7 | price_1w, correct_1w |
| 1 Month | 30 | price_1m, correct_1m |
| 3 Months | 90 | price_3m, correct_3m |
| 6 Months | 180 | price_6m, correct_6m |

### Correct Threshold: **≥ 2% gain**
(Changed from >0% - too many false positives)

### Features:
- **Batch System** - Multiple scans per day tracked separately
- **Source Tracking** - BREAKOUT vs PRE-BREAKOUT vs SCAN
- **Stock Journey Popup** - Double-click to see full price history
- **Manual Update** - "Update Prices" fetches current prices

### Database Schema:
```sql
-- batches table
id, batch_name, scan_datetime, scan_date
stock_count, avg_breakout_score, avg_risk_score
source_type (BREAKOUT/PRE-BREAKOUT/SCAN)

-- predictions table
id, batch_id, ticker, name, scan_date, scan_price
verdict, breakout_score, risk_score, source, signals
price_1w, price_1m, price_3m, price_6m, current_price
correct_1w, correct_1m, correct_3m, correct_6m
last_updated
```

---

## 🧙 Wizard Easter Eggs

**Correct Password:** `gandalf`

### Wrong Password Responses:
| Input | Response |
|-------|----------|
| frodo, bilbo, hobbit | "A hobbit! But not the password..." |
| sauron, mordor, ring | "DARKNESS! Begone!" |
| mellon | "That's for doors, not wizards!" |
| aragorn, strider | "A king, but not a wizard!" |
| gimli, dwarf | "AND MY AXE! ...but wrong answer" |
| saruman, white | "The WRONG wizard! Try the grey one!" |
| boromir | "One does not simply guess passwords" |
| sam, samwise | "PO-TAY-TOES! But not the answer" |
| stonks, stocks, money | "SIR this is a WIZARD tab!" |
| password, 123456, admin | "Really? REALLY?!" |
| help, hint | "Grey wizard... big beard... fireworks..." |

---

## 🏜️ Cover Page Quotes

Random quote from **God Emperor of Dune** displays on each launch:

1. *"The truth always carries the ambiguity of the words used to express it."*

2. *"This wise man observed that wealth is a tool of freedom. But the pursuit of wealth is the way to slavery."*

3. *"It is difficult to live in the present, pointless to live in the future and impossible to live in the past."*

4. *"When I need to identify rebels, I look for men with principles."*

5. *"Most men go through life unchallenged, except at the final moment."*

6. *"Caution is the path to mediocrity. Gliding, passionless mediocrity is all that most people think they can achieve."*

7. *"Enemies strengthen you. Allies weaken."*

---

## 📅 Backup Files

| Backup | Date | Notes |
|--------|------|-------|
| `scout_simple_backup_20260126.py` | Jan 26 | Before pre-breakout scanner |
| `scout_simple_backup_20260127.py` | Jan 27 | Full featured version |
| `prediction_tracker_backup_20260127.py` | Jan 27 | With 6-month tracking |

---

## 🚀 How to Run

```bash
# Main application
python scout_simple.py

# Prediction Tracker (separate window)
python prediction_tracker.py
```

---

## 🛠️ Dependencies

```
yfinance       # Stock data from Yahoo Finance
beautifulsoup4 # Web scraping
requests       # HTTP requests
pandas         # Data manipulation
tkinter        # GUI (built into Python)
sqlite3        # Database (built into Python)
pyttsx3        # Text-to-speech (optional)
```

---

## 📝 Future Ideas

- [ ] Automatic daily scans (Windows Task Scheduler)
- [ ] AI analysis of top picks (LLM integration)
- [ ] Full NASDAQ/TSX stock lists
- [ ] Cloud sync for predictions
- [ ] Email/Discord alerts for breakouts
- [ ] More Dune quotes

---

## 🔧 Key Code Locations

### scout_simple.py:
```python
# Cover page with quotes
def build_cover_tab(self)          # Line ~200

# Wizard password logic
def check_password(self)           # Line ~400

# Breakout scanner
def hunt_breakouts(self)           # Line ~1500
def analyze_stock(self, ticker)    # Line ~1800

# Pre-Breakout scanner
def hunt_prebreakouts(self)        # Line ~2300
def analyze_prebreakout_stock()    # Line ~2500

# Discover tab
def build_discover_tab(self)       # Line ~2900
def search_ticker(self)            # Line ~3000
```

### prediction_tracker.py:
```python
# Price updates
def update_prices(self)            # Line ~600

# Stock journey popup
def show_stock_journey()           # Line ~900

# Database migration
def migrate_database()             # Line ~200
```

---

*Generated: January 27, 2026*
*Password: 🧙 (it's the grey one)*
