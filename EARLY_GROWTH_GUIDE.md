# Early Growth Detection - Find Stocks BEFORE They Rise

## Quick Start
```powershell
python early_growth_detector.py
```

---

## What This Does

**Regular Scanner:** Finds stocks that are ALREADY rising  
**Early Growth Detector:** Finds stocks ABOUT TO rise

---

## How It Works

### Inverted Scoring Logic

| Traditional Scanner | Early Growth Detector |
|---------------------|----------------------|
| High RSI (60-75) = Good | **Low RSI (30-45) = OVERSOLD** ✅ |
| Above moving averages = Good | **Below moving averages = UNDERVALUED** ✅ |
| Strong momentum = Good | **Weak momentum + volume = ACCUMULATION** ✅ |
| High technical score = Good | **Low technical + strong fundamentals = VALUE PLAY** ✅ |

---

## Early Growth Signals

The detector looks for:

1. **🟢 OVERSOLD CONDITIONS**
   - RSI 30-45 (ready to bounce)
   - Recently beaten down
   - Below normal trading range

2. **🟢 UNDERVALUED**
   - Trading below multiple moving averages
   - Low P/E ratio (5-15)
   - Strong fundamentals despite low price

3. **🟢 ACCUMULATION PHASE**
   - Price dipping with high volume
   - Smart money buying the dip
   - Negative short-term momentum (temporary)

4. **🟢 STRONG FOUNDATION**
   - High fundamental score (60+)
   - Solid company metrics
   - Just temporarily out of favor

5. **🟢 VALUE PLAYS**
   - Low price entry point
   - Good P/E and P/B ratios
   - High potential return vs. risk

---

## Example Output

```
#1 - XYZ - Example Corp Inc.
─────────────────────────────────────────
Current Price: $12.45
Early Growth Score: 85/100
Original Score: 45.2/100 (for reference)

🎯 EARLY GROWTH SIGNALS:
   🟢 OVERSOLD: RSI 35 - Ready to bounce
   🟢 UNDERVALUED: Trading below 2 moving averages
   🟢 ACCUMULATION: Dipping with high volume - potential bottom
   🟢 SOLID FOUNDATION: Strong fundamentals (Score: 68)
   🟢 MID ENTRY: Reasonable entry at $12.45
   🟢 VALUE PLAY: Low P/E of 12.3
```

---

## When to Use

✅ **Works ANYTIME** (even after market close)  
✅ Uses existing batch results  
✅ No API calls needed  
✅ Perfect for evening research  

**Best Practice:**
1. Run batch scan during market hours (9:30 AM - 4:00 PM)
2. Run early growth detector anytime after
3. Compare both reports to find your strategy

---

## Strategy

### Traditional Report
- Shows what's HOT now
- Good for momentum trades
- Already moving up

### Early Growth Report  
- Shows what will be HOT soon
- Good for value investing
- Hasn't moved yet = better entry

**Pro Tip:** Use early growth detector to find entries, then watch for them to appear in the traditional scanner as they start rising!

---

## Report Location

```
reports/early_growth_opportunities_2025-10-22_20-45-30.txt
```

---

## Configuration

The detector scores based on:
- **20 pts** - Oversold RSI (30-40 range)
- **20 pts** - Below moving averages (undervalued)
- **15 pts** - Recent dip with volume (accumulation)
- **25 pts** - Strong fundamentals despite low price
- **20 pts** - Value metrics (low P/E, P/B)
- **-20 pts** - Already overbought (penalty)

Minimum score to qualify: **40/100**

---

## Advanced: Combine with News

The detector works offline, but you can enhance it by:
1. Check Yahoo Finance news for each top pick
2. Look for catalysts (earnings, partnerships, FDA approvals)
3. Verify the "dip" is temporary, not fundamental decline

---

## Differences from Regular Scan

| Feature | Regular Scan | Early Growth |
|---------|-------------|--------------|
| Works offline | ❌ | ✅ |
| Finds rising stocks | ✅ | ❌ |
| Finds pre-breakout stocks | ❌ | ✅ |
| Good for momentum | ✅ | ❌ |
| Good for value investing | ❌ | ✅ |
| Higher risk | ❌ | ✅ |
| Higher potential return | ❌ | ✅ |

---

## Risk Warning

⚠️ **Early growth stocks are RISKIER** than momentum stocks because:
- They haven't proven themselves yet
- The "dip" might continue
- Turnaround might take longer than expected

✅ **But they offer HIGHER REWARDS** because:
- Better entry price
- More upside potential
- You're buying before the crowd

**Always do your own research and risk management!**

---

## Questions?

- "Why is this stock oversold?" → Check news, fundamentals, sector trends
- "When will it bounce?" → Nobody knows, but early signals suggest soon
- "Should I buy?" → This is a screener, not advice. Do your own analysis!

---

**Next Steps:**
1. Run `python early_growth_detector.py`
2. Review the report
3. Cross-reference with news and charts
4. Make your own informed decisions
