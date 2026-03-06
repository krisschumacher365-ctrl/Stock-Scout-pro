# 📊 COMPLETE STOCK SCANNER DATA FLOW & SOURCES

## 🌐 **DATA SOURCES - Where We Get Stock Information**

### **1. STOCK UNIVERSES (Ticker Lists)**

#### **Wikipedia** (via `data_fetcher.py`)
```python
# S&P 500 Stocks
URL: https://en.wikipedia.org/wiki/List_of_S%26P_500_companies
Method: pandas.read_html() with user-agent headers
Columns Used: 'Symbol' column
Count: ~503 stocks
Type: Large-cap US stocks
```

```python
# NASDAQ 100 Stocks
URL: https://en.wikipedia.org/wiki/NASDAQ-100
Method: pandas.read_html() with user-agent headers  
Columns Used: 'Ticker' column
Count: ~101 stocks
Type: Tech-heavy large-cap US stocks
```

```python
# TSX Composite (Canadian)
URL: https://en.wikipedia.org/wiki/S%26P/TSX_Composite_Index
Method: pandas.read_html() with user-agent headers
Columns Used: 'Symbol' column (adds .TO suffix)
Count: ~20 major stocks
Type: Large-cap Canadian stocks
```

```python
# Russell 2000 (Small-caps) - NOT IMPLEMENTED YET
URL: Would require paid data or screen scraping
Status: Placeholder exists, shows warning
Count: Would add ~2,000 small-cap stocks
Type: Small-cap US stocks
```

**Fallback List** (if Wikipedia fails):
```python
['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'BRK.B', 
 'LLY', 'V', 'UNH', 'JPM', 'WMT', 'XOM', 'MA', 'PG', 'JNJ', 'HD', 
 'COST', 'ABBV']
```

---

### **2. STOCK DATA (Yahoo Finance via yfinance library)**

#### **Price & Volume Data** (`fetch_stock_data()`)
```python
Source: yfinance.Ticker(ticker)
API: Yahoo Finance free API

# Current Price
info.get('currentPrice')
info.get('regularMarketPrice')  # Fallback

# Historical Prices (6 months)
ticker.history(period='6mo')
Columns: Open, High, Low, Close, Volume
Used for: Technical analysis, moving averages, momentum
```

#### **Fundamental Data** (from Yahoo Finance `info`)
```python
# Company Information
'longName' - Full company name
'sector' - Business sector (Technology, Healthcare, etc.)
'industry' - Specific industry
'country' - Country of operation

# Market Data
'marketCap' - Total market capitalization ($$)
'averageVolume' - Average daily trading volume
'fiftyTwoWeekHigh' - Highest price in 52 weeks
'fiftyTwoWeekLow' - Lowest price in 52 weeks

# Valuation Metrics
'forwardPE' or 'trailingPE' - Price-to-Earnings ratio
'priceToBook' - Price-to-Book ratio
'enterpriseValue' - Total enterprise value

# Financial Health
'debtToEquity' - Debt-to-Equity ratio (leverage)
'currentRatio' - Current assets / Current liabilities
'returnOnEquity' - Return on Equity (ROE)
'profitMargins' - Net profit margin
'operatingMargins' - Operating profit margin

# Growth Metrics
'revenueGrowth' - Year-over-year revenue growth
'earningsGrowth' - Year-over-year earnings growth
'earningsQuarterlyGrowth' - Quarterly earnings growth

# Dividend Info (if applicable)
'dividendYield' - Annual dividend yield %
'payoutRatio' - Dividend payout ratio
```

---

## 🔍 **FILTERING PIPELINE - How Stocks Get Filtered**

### **STAGE 1: Data Fetch** (`data_fetcher.py`)
```
START: 536 tickers (S&P 500 + NASDAQ 100 + TSX)
  ↓
Fetch from Yahoo Finance API
  ↓
Check: Does stock data exist?
  → NO: Skip (ticker delisted, invalid, etc.)
  → YES: Continue
  ↓
Check: Do we have price history?
  → NO: Skip (can't do technical analysis)
  → YES: Continue
  ↓
RESULT: ~450-500 stocks with valid data
```

---

### **STAGE 2: Fundamental Filters** (`fundamental_filter.py`)

#### **Filter 1: Market Cap**
```python
# Main Report
MIN_MARKET_CAP = $10,000,000 ($10M)
Rejects: Nano-caps under $10M

# Low-Price Report (Aggressive Mode)
LOW_PRICE_MIN_MARKET_CAP = $1,000,000 ($1M)
Rejects: Stocks under $1M (extreme nano-caps)

Purpose: Avoid extremely illiquid micro stocks
Data Source: Yahoo Finance 'marketCap'
```

#### **Filter 2: Stock Price Range**
```python
# Main Report
MIN_STOCK_PRICE = $0.10
MAX_STOCK_PRICE = None (no max)
Rejects: Sub-penny stocks (<$0.10)

# Low-Price Report
Same minimums, but only includes stocks < LOW_PRICE_THRESHOLD ($50)

Purpose: Avoid non-tradeable penny stocks
Data Source: Yahoo Finance 'currentPrice'
```

#### **Filter 3: Trading Volume**
```python
# Main Report
MIN_AVG_VOLUME = 10,000 shares/day
Rejects: Ultra-low volume stocks

# Low-Price Report (Aggressive Mode)
LOW_PRICE_MIN_VOLUME = 5,000 shares/day
Rejects: Extremely illiquid stocks

Purpose: Ensure you can actually buy/sell shares
Data Source: Yahoo Finance 'averageVolume'
```

#### **Filter 4: Debt Levels** (DISABLED by default)
```python
MAX_DEBT_TO_EQUITY = None (no filtering)
If enabled: Rejects stocks with D/E > threshold

Purpose: Currently reports as WARNING instead
Data Source: Yahoo Finance 'debtToEquity'
```

#### **Filter 5: Liquidity** (DISABLED by default)
```python
MIN_CURRENT_RATIO = None (no filtering)
If enabled: Rejects stocks with current ratio < threshold

Purpose: Currently reports as WARNING instead
Data Source: Yahoo Finance 'currentRatio'
```

#### **Filter 6: Profitability** (DISABLED)
```python
REQUIRE_PROFITABLE = False
If enabled: Rejects unprofitable companies

Purpose: Allow growth stocks that aren't profitable yet
Data Source: Yahoo Finance 'profitMargins', 'forwardPE'
```

#### **Filter 7: Data Quality** (ALWAYS ON)
```python
Required Fields:
- Current price (must exist)
- Historical price data (must have 6mo history)
- Market cap OR volume (at least one)

Purpose: Ensure we have enough data to analyze
Data Source: All Yahoo Finance data
```

---

### **STAGE 3: Technical Analysis** (`technical_analyzer.py`)

#### **Moving Averages** (from price history)
```python
# Short-term MA
SMA_20 = Average of last 20 days closing prices
Purpose: Short-term trend (1 month)

# Medium-term MA  
SMA_50 = Average of last 50 days closing prices
Purpose: Medium-term trend (2.5 months)

# Long-term MA
SMA_200 = Average of last 200 days closing prices
Purpose: Long-term trend (1 year)

Signals Generated:
- Price above all MAs = Bullish (uptrend)
- Golden Cross (50 > 200) = Very bullish
- Death Cross (50 < 200) = Bearish
```

#### **RSI - Relative Strength Index**
```python
Period: 14 days
Formula: RSI = 100 - (100 / (1 + RS))
  where RS = Average Gain / Average Loss

Interpretation:
- RSI < 30 = Oversold (may bounce)
- RSI 40-75 = Sweet spot (momentum without overbought)
- RSI > 70 = Overbought (may pull back)
- RSI > 80 = Extremely overbought

Data Source: Calculated from 6mo price history
```

#### **MACD - Moving Average Convergence Divergence**
```python
MACD Line = 12-day EMA - 26-day EMA
Signal Line = 9-day EMA of MACD Line
Histogram = MACD - Signal

Signals:
- MACD > Signal = Bullish (buy signal)
- MACD < Signal = Bearish (sell signal)
- Histogram growing = Momentum increasing

Data Source: Calculated from price history
```

#### **Volume Analysis**
```python
Volume Ratio = Current Volume / Average Volume

Interpretation:
- Ratio > 1.5 = High volume surge (interest!)
- Ratio > 2.0 = Extreme volume (big move coming)
- Ratio < 0.5 = Low volume (lack of interest)

VOLUME_SURGE_MULTIPLIER = 1.2 (20% above average)
Data Source: Yahoo Finance current + average volume
```

#### **Price Momentum**
```python
# 1-Week Change
Change_1W = (Current - Price_7_days_ago) / Price_7_days_ago * 100

# 1-Month Change
Change_1M = (Current - Price_20_days_ago) / Price_20_days_ago * 100

# 3-Month Change
Change_3M = (Current - Price_60_days_ago) / Price_60_days_ago * 100

Thresholds:
MIN_PRICE_CHANGE_1W = -5% (not down >5% this week)
MIN_PRICE_CHANGE_1M = 0% (positive month)

Data Source: Historical price data
```

#### **Volatility**
```python
Daily Volatility = Standard Deviation of daily returns

Calculation:
- Calculate daily % changes
- Get standard deviation
- Annualize if needed

Interpretation:
- Volatility < 2% = Low volatility (stable)
- Volatility 2-5% = Normal
- Volatility 5-10% = High (risky)
- Volatility > 10% = Extreme (very risky)

Data Source: 6mo price history
```

---

### **STAGE 4: Scoring System** (`scorer.py`)

#### **Component Scores (0-100 each)**

##### **1. Fundamental Score (30% weight)**
```python
Components:
- Profitability (30 points max)
  - Profit margin > 20% = 30pts
  - Profit margin > 10% = 20pts
  - Profit margin > 5% = 10pts

- Growth (25 points max)
  - Revenue growth > 20% = 15pts
  - Revenue growth > 10% = 10pts
  - Earnings growth > 20% = 10pts

- Valuation (20 points max)
  - P/E < 15 = 20pts (cheap)
  - P/E < 25 = 15pts (reasonable)
  - P/E < 35 = 10pts (fair)

- Financial Health (25 points max)
  - Low debt (D/E < 0.5) = 10pts
  - Good liquidity (Current ratio > 2.0) = 8pts
  - Strong ROE (> 20%) = 7pts

Data Sources: All Yahoo Finance fundamentals
```

##### **2. Technical Score (40% weight)**
```python
Components:
- Moving Average Signals
  - Price > SMA_20, SMA_50, SMA_200 = Points
  - Golden Cross = Bonus points
  
- RSI Position
  - RSI 40-75 = Max points
  - RSI < 30 or > 80 = Penalties

- MACD Signals
  - MACD > Signal = Bullish points
  - Histogram positive = Momentum points

- Chart Patterns (basic)
  - Breakouts, support/resistance

Data Sources: Calculated technical indicators
```

##### **3. Momentum Score (15% weight)**
```python
Components:
- Recent price changes
  - 1-week momentum
  - 1-month momentum  
  - 3-month momentum

- Acceleration
  - Is momentum increasing?

- Relative strength
  - Outperforming market?

Data Sources: Price history comparisons
```

##### **4. Volume Score (15% weight)**
```python
Components:
- Volume ratio vs average
  - Higher = more points

- Volume trend
  - Increasing = more points

- Volume spikes
  - Recent surge = bonus

Data Sources: Yahoo Finance volume data
```

#### **Total Score Calculation**
```python
Total Score = (Fundamental × 0.30) + 
              (Technical × 0.40) + 
              (Momentum × 0.15) + 
              (Volume × 0.15)

Range: 0-100
Ratings:
- 80+ = EXCELLENT
- 70-79 = GOOD
- 60-69 = FAIR
- 50-59 = POOR
- < 50 = Not included in main report
```

---

### **STAGE 5: Thresholds for Reports**

#### **Main Report**
```python
MIN_SCORE_FOR_REPORT = 50
Only stocks scoring 50+ are included
Typically finds: 15-30 stocks

TOP_STOCKS_COUNT = 20
Show top 20 in report (even if more qualify)
```

#### **Low-Price Report (Aggressive)**
```python
LOW_PRICE_THRESHOLD = 50 (under $50)
LOW_PRICE_MIN_SCORE = 25 (much lower bar!)
Typically finds: 0-50 stocks depending on market

TOP_STOCKS_COUNT = 20
Show top 20 low-price stocks
```

---

## 🎯 **POTENTIAL RETURN ESTIMATION**

### **How We Predict Returns**
```python
Based on combination of:

1. Technical Setup Strength (40% weight)
   - Strong breakout = Higher potential
   - Consolidation = Moderate potential
   - Weak setup = Lower potential

2. Fundamental Quality (30% weight)
   - Strong growth = Higher potential
   - Stable company = Moderate potential
   - Weak fundamentals = Lower potential

3. Momentum (20% weight)
   - Strong momentum = Near-term potential
   - Moderate momentum = Medium-term
   - Weak momentum = Long-term only

4. Market Conditions (10% weight)
   - Sector strength
   - Overall market trend

Formula:
Potential Return = Base_Return × Score_Multiplier × Momentum_Factor

Typical Ranges:
- Excellent stocks (80+): 30-50%
- Good stocks (70-79): 20-40%
- Fair stocks (60-69): 15-30%
- Poor stocks (50-59): 10-25%
```

### **Confidence Level**
```python
Based on:
- Data completeness (more data = higher confidence)
- Score consistency (all components agree = higher)
- Historical accuracy
- Volatility (lower vol = higher confidence)

Ranges:
- 70-90% = High confidence (strong signals)
- 50-69% = Moderate confidence  
- 30-49% = Low confidence (speculative)
```

### **Timeframe Estimation**
```python
Based on:
- Momentum strength (high = shorter timeframe)
- Technical setup (breakout = 1-3 weeks)
- Fundamental changes (growth = 2-6 months)

Typical Timeframes:
- 1-3 weeks: Strong momentum, breakout
- 2-4 weeks: Good technical setup
- 3-6 weeks: Moderate setup
- 6-12 weeks: Fundamental play
```

---

## ⚠️ **WARNING GENERATION**

### **Risk Warning Thresholds** (`config.py`)
```python
# Liquidity Warnings
WARN_LOW_VOLUME = 50,000
WARN_VERY_LOW_VOLUME = 10,000

# Penny Stock Warnings
SUB_DOLLAR = $1.00 (extreme warning)
SUB_FIVE = $5.00 (penny stock warning)

# Debt Warnings
WARN_HIGH_DEBT = 2.0 D/E
WARN_VERY_HIGH_DEBT = 5.0 D/E

# Liquidity Warnings
WARN_LOW_LIQUIDITY = 1.0 current ratio
WARN_VERY_LOW_LIQUIDITY = 0.5 current ratio

# Volatility Warnings
WARN_HIGH_VOLATILITY = 5%
WARN_EXTREME_VOLATILITY = 10%

# Valuation Warnings
WARN_HIGH_PE = 50
WARN_EXTREME_PE = 100

# Market Cap Warnings
NANO_CAP = $50M
MICRO_CAP = $300M
```

### **Warning Categories Generated** (`scorer.py`)
```python
1. LIQUIDITY WARNINGS
   - "EXTREME LOW VOLUME (< 10k)" 🔴
   - "Low volume (< 50k)" ⚠️

2. PRICE WARNINGS
   - "SUB-DOLLAR PENNY STOCK" 🔴
   - "Penny stock (< $5)" ⚠️

3. DEBT WARNINGS
   - "EXTREME DEBT (D/E > 5.0)" 🔴
   - "High debt (D/E > 2.0)" ⚠️

4. LIQUIDITY/SOLVENCY WARNINGS
   - "CRITICAL LIQUIDITY (< 0.5)" 🔴
   - "Low liquidity (< 1.0)" ⚠️

5. PROFITABILITY WARNINGS
   - "Unprofitable (negative margin)" ⚠️

6. VALUATION WARNINGS
   - "EXTREME VALUATION (P/E > 100)" 🔴
   - "High valuation (P/E > 50)" ⚠️

7. TECHNICAL WARNINGS
   - "SEVERELY OVERBOUGHT (RSI > 80)" ⚠️
   - "Falling knife (downtrend)" ⚠️

8. VOLATILITY WARNINGS
   - "EXTREME VOLATILITY (> 10%)" 🔴
   - "High volatility (> 5%)" ⚠️

9. MARKET CAP WARNINGS
   - "NANO-CAP (< $50M)" 🔴
   - "Micro-cap (< $300M)" ⚠️
```

---

## 📁 **DATA CACHING**

### **Cache System** (`data_fetcher.py`)
```python
Location: In-memory dictionary
Duration: 1 hour (CACHE_HOURS = 1)

Purpose:
- Avoid redundant API calls
- Speed up multiple scans per day
- Respect Yahoo Finance rate limits

Cache Keys: Ticker symbol
Cache Values: Complete stock data dict

Cache is cleared:
- After 1 hour
- On program restart
- Can be disabled by setting CACHE_HOURS = 0
```

---

## 🔄 **COMPLETE DATA FLOW DIAGRAM**

```
┌─────────────────────────────────────────────────────────────┐
│ STEP 1: GET STOCK UNIVERSE                                  │
├─────────────────────────────────────────────────────────────┤
│ Wikipedia → S&P 500 tickers (503)                           │
│ Wikipedia → NASDAQ 100 tickers (101)                        │
│ Wikipedia → TSX tickers (20)                                │
│ ────────────────────────────                                │
│ TOTAL: 536 unique tickers                                   │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 2: FETCH STOCK DATA (Parallel, 10 workers)            │
├─────────────────────────────────────────────────────────────┤
│ For each ticker:                                            │
│   Yahoo Finance API → Current price                         │
│   Yahoo Finance API → 6mo price history                     │
│   Yahoo Finance API → Fundamentals (P/E, ROE, debt, etc.)   │
│   Yahoo Finance API → Company info (sector, industry)       │
│ ────────────────────────────                                │
│ RESULT: ~450-500 stocks with complete data                  │
│ FILTERED OUT: ~50-80 (no data, delisted, errors)           │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 3: FUNDAMENTAL FILTERING                               │
├─────────────────────────────────────────────────────────────┤
│ ✓ Market cap >= $10M (main) or $1M (low-price)            │
│ ✓ Price >= $0.10                                           │
│ ✓ Volume >= 10k (main) or 5k (low-price)                  │
│ ✓ Has sufficient price history                             │
│ ────────────────────────────                                │
│ RESULT: ~370-450 stocks pass filters                        │
│ FILTERED OUT: ~50-130 (too small, no volume, no data)      │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 4: TECHNICAL ANALYSIS (for each stock)                │
├─────────────────────────────────────────────────────────────┤
│ Calculate:                                                  │
│   • SMA_20, SMA_50, SMA_200 (moving averages)              │
│   • RSI (14-period)                                         │
│   • MACD + Signal Line + Histogram                          │
│   • Volume ratio (current vs average)                       │
│   • Price changes (1W, 1M, 3M)                              │
│   • Volatility (standard deviation)                         │
│ ────────────────────────────                                │
│ RESULT: Technical indicators for all stocks                 │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 5: SCORING (0-100 scale)                              │
├─────────────────────────────────────────────────────────────┤
│ For each stock:                                             │
│   Fundamental Score (0-100) × 30% weight                    │
│   Technical Score (0-100) × 40% weight                      │
│   Momentum Score (0-100) × 15% weight                       │
│   Volume Score (0-100) × 15% weight                         │
│   ────────────                                              │
│   Total Score = Weighted average                            │
│ ────────────────────────────                                │
│ RESULT: All stocks have scores 0-100                        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 6: FILTER BY SCORE                                    │
├─────────────────────────────────────────────────────────────┤
│ Main Report: Keep stocks with score >= 50                  │
│ Low-Price Report: Keep stocks < $50 with score >= 25       │
│ ────────────────────────────                                │
│ RESULT: 15-30 stocks for main, 0-50 for low-price         │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 7: RANK & SELECT TOP 20                               │
├─────────────────────────────────────────────────────────────┤
│ Sort by: Total Score (descending)                          │
│ Select: Top 20 stocks                                       │
│ ────────────────────────────                                │
│ RESULT: Final list of 20 best opportunities                │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 8: GENERATE WARNINGS                                  │
├─────────────────────────────────────────────────────────────┤
│ For each stock, check:                                      │
│   • Liquidity (volume, current ratio)                       │
│   • Price level (penny stock?)                              │
│   • Debt levels                                             │
│   • Profitability                                           │
│   • Valuation (P/E ratio)                                   │
│   • Volatility                                              │
│   • Market cap size                                         │
│   • Technical warnings (overbought, etc.)                   │
│ ────────────────────────────                                │
│ RESULT: List of warnings for each stock                     │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ STEP 9: GENERATE REPORTS                                   │
├─────────────────────────────────────────────────────────────┤
│ For each report:                                            │
│   • HTML (with Quick Nav, styling, warnings)               │
│   • CSV (spreadsheet format)                                │
│   • JSON (data format)                                      │
│ ────────────────────────────                                │
│ OUTPUT FILES:                                               │
│   stock_report_YYYY-MM-DD_HH-MM-SS.html/csv/json           │
│   low_price_stock_report_YYYY-MM-DD_HH-MM-SS.html/csv/json │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 **SUMMARY: WHAT AFFECTS YOUR RESULTS**

### **Main Report Stocks Are:**
✅ From S&P 500, NASDAQ 100, TSX  
✅ Market cap >= $10M  
✅ Volume >= 10k shares/day  
✅ Score >= 50 points  
✅ Any price  
✅ Complete fundamental & technical data  

### **Low-Price Report Stocks Are:**
✅ From same universe (S&P 500, NASDAQ 100, TSX)  
✅ **Price < $50** (new threshold)  
✅ Market cap >= $1M (more permissive)  
✅ Volume >= 5k shares/day (more permissive)  
✅ Score >= 25 points (very permissive)  
✅ May have weaker fundamentals (reported in warnings)  

---

## 🎛️ **CONFIGURATION OPTIONS**

All settings can be adjusted in `config.py`:

### **What You Can Change:**
- Stock universes (enable Russell 2000, add custom lists)
- Minimum thresholds (price, volume, market cap)
- Score requirements (main vs low-price)
- Price threshold for low-price report
- Technical indicator periods (MA lengths, RSI period)
- Scoring weights (fundamental vs technical vs momentum)
- Warning thresholds (what triggers warnings)
- Report formatting options

### **What's Hardcoded:**
- Yahoo Finance as data source
- Wikipedia for ticker lists
- 6-month price history period
- Core scoring formulas
- Technical indicator calculations

---

**This is the complete picture of how your scanner works! Every filter, every data source, every calculation. 🎯**
