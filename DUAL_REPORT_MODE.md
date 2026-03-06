# 📊 DUAL REPORT MODE

## Overview
The stock analyzer now generates **TWO separate reports** with different filtering strategies:

---

## 🎯 MAIN REPORT (Conservative)
**Target:** Quality stocks with strong fundamentals

### Filters:
- ✅ Minimum Market Cap: **$10 Million**
- ✅ Minimum Volume: **10,000 shares/day**
- ✅ Minimum Stock Price: **$0.10**
- ✅ Minimum Score: **50**

### Stock Sources:
- S&P 500 (500 large-cap stocks)
- NASDAQ 100 (100 tech stocks)
- TSX Composite (Canadian stocks)
- **Russell 2000** (2,000 small-cap stocks) ✨ **NOW ENABLED**

### Total Universe: **~2,600 stocks**

---

## 💎 LOW-PRICE REPORT (Aggressive)
**Target:** High-risk/high-reward opportunities under $20

### Relaxed Filters:
- ✅ Minimum Market Cap: **$1 Million** (vs $10M in main)
- ✅ Minimum Volume: **5,000 shares/day** (vs 10k in main)
- ✅ Minimum Stock Price: **$0.10**
- ✅ Minimum Score: **40** (vs 50 in main)
- ✅ **Accepts negative momentum** (catches falling knives with potential)

### Additional Filter:
- 💰 **Price must be under $20**

### Stock Sources:
Same as main report, but includes micro-caps and small-caps that the main report filters out

---

## 🔄 How It Works

1. **First Scan** (Conservative Mode)
   - Scans all ~2,600 stocks with standard filters
   - Generates main report with top 20 stocks
   - This is your "safe" list

2. **Second Scan** (Aggressive Mode for Low-Price Only)
   - Re-scans ONLY stocks priced under $20
   - Uses relaxed market cap ($1M vs $10M)
   - Uses relaxed volume (5k vs 10k)
   - Lower score threshold (40 vs 50)
   - Generates separate low-price report

3. **Output**
   - `stock_report_[date].html` - Main report
   - `stock_report_[date].csv` - Main report (spreadsheet)
   - `stock_report_[date].json` - Main report (data)
   - `low_price_stock_report_[date].html` - Low-price report
   - `low_price_stock_report_[date].csv` - Low-price report (spreadsheet)
   - `low_price_stock_report_[date].json` - Low-price report (data)

---

## 📈 Benefits

### Main Report:
- ✅ Higher quality stocks
- ✅ Better liquidity (easier to trade)
- ✅ Lower risk
- ✅ Established companies

### Low-Price Report:
- ✅ Higher potential returns
- ✅ Includes micro-caps and small-caps
- ✅ Catches early-stage growth companies
- ✅ Penny stock opportunities
- ⚠️ HIGHER RISK (comprehensive warnings included)

---

## ⚙️ Configuration

All settings in `config.py`:

```python
# MAIN REPORT SETTINGS
MIN_MARKET_CAP = 10              # $10M minimum
MIN_AVG_VOLUME = 10000           # 10k shares/day
MIN_SCORE_FOR_REPORT = 50        # Score threshold

# LOW-PRICE REPORT SETTINGS (Aggressive)
LOW_PRICE_MIN_SCORE = 40         # Lower bar (40 vs 50)
LOW_PRICE_MIN_MARKET_CAP = 1     # $1M minimum (vs $10M)
LOW_PRICE_MIN_VOLUME = 5000      # 5k shares/day (vs 10k)
LOW_PRICE_ALLOW_NEGATIVE_MOMENTUM = True

# STOCK SOURCES
STOCK_LISTS = {
    'sp500': True,
    'nasdaq100': True,
    'tsx_composite': True,
    'russell2000': True,  # NOW ENABLED!
}
```

---

## 🎲 Risk Levels

### Main Report Stocks:
- Market cap: Typically $10M - $1T+
- Price range: $0.10 - $500+
- Risk: Low to Medium
- Expected: Steady growth, lower volatility

### Low-Price Report Stocks:
- Market cap: Typically $1M - $100M
- Price range: $0.10 - $19.99
- Risk: **MEDIUM TO EXTREME**
- Expected: High volatility, potential for 10x+ gains OR total loss

---

## 🚀 Running the Scanner

```bash
python main.py
```

The scanner will:
1. ✅ Scan all ~2,600 stocks (takes ~5-10 minutes with Russell 2000)
2. ✅ Generate main report
3. ✅ Re-scan low-price stocks with aggressive filters
4. ✅ Generate low-price report
5. ✅ Open both reports in browser

---

## ⚠️ IMPORTANT WARNINGS

### Low-Price Stocks:
- 🔴 **EXTREME VOLATILITY** - Can gain/lose 50%+ in a day
- 🔴 **LOW LIQUIDITY** - May be hard to buy/sell
- 🔴 **HIGHER FAILURE RATE** - Many go to zero
- 🔴 **MANIPULATION RISK** - Pump-and-dump schemes
- 🔴 **LESS INFORMATION** - Smaller companies = less analyst coverage

### Always:
- ✅ Do your own research
- ✅ Only invest what you can afford to lose
- ✅ Diversify across multiple stocks
- ✅ Use stop-loss orders
- ✅ Read ALL warnings in the report

---

## 📊 Expected Results

### Main Report:
- Typically finds: 10-30 stocks
- Average score: 50-80
- Common stocks: Established small/mid-caps, undervalued large-caps

### Low-Price Report:
- Typically finds: 5-50 stocks (depends on market conditions)
- Average score: 40-65
- Common stocks: Micro-caps, turnaround plays, early-stage growth

---

## 🎯 Investment Strategy Suggestion

1. **70% of portfolio** → Main report stocks (safer, steady growth)
2. **20% of portfolio** → Low-price report stocks (high-risk/high-reward)
3. **10% cash** → Reserve for opportunities

**NEVER invest more than 5% of your portfolio in a single penny stock!**

---

Made with ❤️ by Stock Analyzer
For educational purposes only. Not financial advice.
