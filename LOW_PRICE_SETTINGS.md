# 💎 LOW-PRICE STOCK REPORT SETTINGS

## 🎯 TRIPLE AGGRESSIVE MODE - ALL THREE OPTIMIZATIONS ENABLED!

We've implemented **all three strategies** to maximize low-price stock discovery:

---

## ✅ **OPTION 1: RAISED PRICE THRESHOLD**
### From $20 → **$50**

**Before:** Only stocks under $20 qualified  
**Now:** Captures small-caps up to $50

**Impact:** 
- Includes **many more small-cap stocks** (S&P 500, NASDAQ 100, TSX have limited sub-$20 stocks)
- Catches early-stage growth companies
- Still excludes expensive large-caps

**Configuration:**
```python
LOW_PRICE_THRESHOLD = 50  # Under $50 (was $20)
```

---

## ✅ **OPTION 2: LOWERED MINIMUM SCORE**
### From 40 → **25**

**Before:** Low-price stocks needed score ≥40  
**Now:** Accepts any stock scoring ≥25

**Impact:**
- **Much more permissive** - finds hidden gems with potential
- Catches turnaround plays and distressed stocks
- ⚠️ **HIGHER RISK** - more volatility and uncertainty
- Comprehensive warnings will flag all risks

**Configuration:**
```python
LOW_PRICE_MIN_SCORE = 25  # Score 25+ (was 40)
```

---

## ✅ **OPTION 3: KEPT AGGRESSIVE FUNDAMENTALS**
### Already Optimized

**Active Settings:**
- Market Cap: **$1M minimum** (vs $10M in main report)
- Volume: **5,000 shares/day** (vs 10,000 in main report)
- Negative Momentum: **ALLOWED** (catches falling knives)

**Impact:**
- Includes **micro-cap** and **nano-cap** stocks
- Accepts lower liquidity (harder to trade but more opportunity)
- Doesn't reject stocks in temporary downtrends

**Configuration:**
```python
LOW_PRICE_MIN_MARKET_CAP = 1        # $1M (vs $10M)
LOW_PRICE_MIN_VOLUME = 5000         # 5k (vs 10k)
LOW_PRICE_ALLOW_NEGATIVE_MOMENTUM = True
```

---

## 📊 COMPARISON: MAIN vs LOW-PRICE REPORTS

| Setting | Main Report | Low-Price Report | Difference |
|---------|-------------|------------------|------------|
| **Price Filter** | None | Under $50 | Low-price only |
| **Min Score** | 50 | **25** | 🔽 50% lower |
| **Market Cap** | $10M | **$1M** | 🔽 90% lower |
| **Volume** | 10,000 | **5,000** | 🔽 50% lower |
| **Momentum** | Positive preferred | **Any** | More permissive |

---

## 🎲 EXPECTED RESULTS

### Main Report:
- **Typical finds:** 15-30 stocks
- **Price range:** $10 - $500+
- **Market cap:** $10M - $1T+
- **Risk level:** 🟢 Low to Medium
- **Use case:** Core portfolio holdings

### Low-Price Report (TRIPLE AGGRESSIVE):
- **Typical finds:** 20-100+ stocks
- **Price range:** $0.10 - $49.99
- **Market cap:** $1M - $5B
- **Risk level:** 🔴 MEDIUM TO EXTREME
- **Use case:** Speculative plays, high-risk/high-reward

---

## ⚠️ CRITICAL WARNINGS

### With Score ≥25 Threshold:
You WILL see stocks with:
- ❌ **POOR fundamental scores** (20-40 range)
- ❌ **High debt levels** (may be struggling)
- ❌ **Negative earnings** (unprofitable)
- ❌ **Extreme volatility** (50%+ daily swings possible)
- ❌ **Very low liquidity** (hard to buy/sell)
- ❌ **Bankruptcy risk** (some may go to zero)

### These are NOT "safe" investments!

**The report includes comprehensive warnings for:**
- 🔴 Extreme liquidity issues
- 🔴 Penny stock warnings (sub-$1, sub-$5)
- 🔴 Extreme debt levels
- 🔴 Extreme valuation multiples
- 🔴 Extreme volatility
- 🔴 Nano-cap/micro-cap warnings

---

## 💡 INVESTMENT STRATEGY

### Recommended Allocation:
- **70%** → Main report stocks (safe, steady growth)
- **15%** → Low-price report stocks scoring 40+ (moderate risk)
- **10%** → Low-price report stocks scoring 25-39 (high risk)
- **5%** → Cash reserve

### Position Sizing for Low-Price Stocks:
- Score 40+: Max **3-5%** per stock
- Score 30-39: Max **1-2%** per stock  
- Score 25-29: Max **0.5-1%** per stock

**NEVER put more than 25% total portfolio in low-price stocks!**

---

## 🚀 HOW TO RUN

```bash
cd C:\Users\kriss\stocks\stock-analyzer
python main.py
```

**Scan will:**
1. ✅ Analyze all 536 stocks with standard filters → Main report
2. ✅ Re-scan stocks under $50 with aggressive filters → Low-price report
3. ✅ Generate 6 files total (HTML, CSV, JSON for each report)

---

## 🔧 ADJUSTING SETTINGS

If you want to fine-tune, edit `config.py`:

```python
# Make even MORE aggressive (find ANY stock under $50):
LOW_PRICE_MIN_SCORE = 15           # Super permissive
LOW_PRICE_MIN_MARKET_CAP = 0.1     # Sub-million OK
LOW_PRICE_MIN_VOLUME = 1000        # Very low liquidity OK

# Make LESS aggressive (higher quality):
LOW_PRICE_MIN_SCORE = 35           # Better fundamentals
LOW_PRICE_THRESHOLD = 30           # Under $30 instead of $50
LOW_PRICE_MIN_MARKET_CAP = 5       # $5M minimum

# Change price range:
LOW_PRICE_THRESHOLD = 20           # Back to under $20
LOW_PRICE_THRESHOLD = 100          # Capture mid-caps under $100
```

---

## 📈 SUCCESS METRICS

### Good Low-Price Report Should Show:
- ✅ 10-50 stocks found (not empty!)
- ✅ Mix of scores (25-60 range)
- ✅ Variety of sectors/industries
- ✅ Some stocks you've never heard of (hidden gems!)
- ✅ Comprehensive warnings on each stock

### Red Flags in Report:
- 🚩 All stocks score below 30 (might be junk)
- 🚩 All stocks have extreme warnings (too risky)
- 🚩 All stocks in same sector (lack of diversification)

---

## 🎯 REMEMBER

> **"Low price ≠ good value"**
> 
> A $2 stock can be overpriced, and a $200 stock can be a bargain.
> 
> Always read the warnings, check the fundamentals, and do your own research!

---

**Made with ❤️ by Stock Analyzer**  
**Maximum Opportunity Mode** + **Triple Aggressive Low-Price Filter**

For educational purposes only. Not financial advice.
