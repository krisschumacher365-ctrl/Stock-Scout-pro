# 🚀 QUICK START GUIDE

## Get Started in 3 Minutes!

### Step 1: Install Python Packages
Open your terminal/command prompt in this folder and run:

```bash
pip install -r requirements.txt
```

Wait for installation to complete (~30 seconds).

### Step 2: Run Your First Scan
```bash
python main.py
```

**First run will take 5-15 minutes** as it downloads stock data.

### Step 3: View Your Report
1. Wait for scan to complete
2. Look in the `reports/` folder
3. Open the HTML file in your browser
4. See your top stock picks!

---

## What to Expect

### Console Output
```
📈 STOCK ANALYZER 📈
================================================================

🔍 STEP 1: Gathering stock list...
  ✓ S&P 500: 503 stocks
  ✓ NASDAQ 100: 100 stocks
  ✓ TSX: 20 major stocks
📊 Stock universe: 623 tickers

📊 STEP 2: Fetching and analyzing stock data...
This may take several minutes...

Progress: 50/623 (8.0%) - Qualified: 12
Progress: 100/623 (16.1%) - Qualified: 24
...

🏆 STEP 3: Ranking stocks...
✓ Found 20 qualified opportunities

📄 STEP 4: Generating reports...
✓ HTML report generated: reports/stock_report_2025-10-15_14-30-45.html
✓ CSV report generated: reports/stock_report_2025-10-15_14-30-45.csv
✓ JSON report generated: reports/stock_report_2025-10-15_14-30-45.json

✅ SCAN COMPLETE!
```

### Your Report Will Show:
- **Top 20 stocks** ranked by potential
- **Score** (0-100) for each stock
- **Reasons** why each was selected
- **Potential return estimate** (e.g., "25%")
- **Confidence level** (e.g., "75%")
- **Timeframe** (e.g., "2-4 weeks")
- **Risk warnings** for each stock
- **Technical signals** (Golden Cross, RSI, etc.)
- **Key metrics** (P/E, RSI, growth rates, etc.)

---

## Quick Tips

### Run Daily
```bash
# Run every morning before market opens
python main.py
```

### Test Mode (Faster)
To test quickly, edit `config.py`:
```python
TEST_MODE = True
TEST_STOCK_COUNT = 50
```
This scans only 50 stocks (~1-2 minutes).

### Customize Settings
Edit `config.py` to:
- Change minimum market cap
- Adjust RSI ranges
- Modify scoring weights
- Enable/disable stock lists
- Set top stocks count

### Common First-Time Issues

**Problem**: Missing packages
```bash
pip install pandas numpy yfinance
```

**Problem**: Takes too long
- First run is slower (downloads data)
- Subsequent runs faster (uses cache)
- Or enable TEST_MODE

**Problem**: Empty report
- Lower MIN_SCORE_FOR_REPORT in config
- Market might be down (fewer opportunities)
- Try again later

---

## Next Steps

1. ✅ Run your first scan
2. ✅ Review the HTML report
3. ✅ Pick 3-5 stocks that interest you
4. ✅ Research those stocks manually (news, company website)
5. ✅ Make informed decisions

---

## Important Reminder

⚠️ **This tool finds potential opportunities, but:**
- You must do your own research
- Check recent news for each stock
- Understand what you're buying
- Never invest more than you can afford to lose
- This is NOT financial advice

---

## Daily Workflow

```
Morning:
1. Run: python main.py
2. Review: Open HTML report
3. Research: Top 3-5 stocks
4. Decide: Based on your analysis

Repeat daily to catch new opportunities!
```

---

**Questions?** Read the full README.md

**Ready?** Run `python main.py` now! 🚀
