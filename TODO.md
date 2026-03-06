# Stock Scout Pro - Development Roadmap
## Updated: March 1, 2026

---

## 🚨 PRIORITY FIXES (Mar 1)

- [x] **FIX: Stock News not logging to ML predictions** ✅ DONE Mar 1, 2026
  - auto_log_scan_to_tracker wasn't fetching stock news per ticker
  - Was using result.get('stock_news_score') which was always None
  - Fixed to call news_scorer.get_stock_news_score(ticker) for each stock
  - Now captures: stock_news_score, stock_news_sentiment, stock_news_count

- [x] **FIX: Binary Tags Macro Integration** ✅ DONE Mar 1, 2026
  - Added 42 Entity+Action binary tags (fed_hawkish, mideast_conflict, etc.)
  - Dual gate filter: Gate A (financial keywords) OR Gate B (crisis + scale)
  - macro_snapshots table stores: binary_tags, tagged_headlines, untagged_headlines
  - GUI displays: Binary Tags by category, Tagged Headlines, Untagged Queue
  - predictions table stores macro_tags JSON with each scan

- [ ] **TEST: Scan with live market data** (Monday)
  - Verify stock news captures in real predictions
  - Confirm macro_tags logged correctly

- [ ] **FIX: Add weekend skip to scheduler**
  - Prevent automation from running on Saturday/Sunday
  - Market closed = 0 qualifying stocks = wasted scan

- [ ] **FEATURE: Wire up news learning**
  - Create news_score.db with sector_news_correlation table
  - Call learn_from_outcome during price updates
  - Correlate news sentiment → stock outcomes

- [ ] **FEATURE: Earnings timing analysis**
  - Track days_to_earnings at scan time
  - Correlate optimal entry timing (5 days before vs 1 day before)
  - Learn which earnings timing produces best outcomes

- [x] **FIX: 52-Week High Signal Bug** ✅ DONE Feb 26, 2026
  - Was using 3-month max instead of actual 52-week high from API
  - Fixed to use `info.get('fiftyTwoWeekHigh')` & `fiftyTwoWeekLow`
  - Cleared 1,365 bad predictions with buggy signal
  - Updated cache_updater.py to store 52w high/low

- [x] **FIX: Headless scanner out of sync with scout_simple** ✅ DONE Feb 26, 2026
  - Thresholds were inconsistent (tight range 10% vs 8%, volume 70% vs 60%)
  - Synced both `analyze_stock_unified()` and `analyze_from_cache()`
  - Added missing signals: range contracting, higher lows, BB squeeze
  - Synced verdict thresholds (net >= 35 for BUY)

- [x] **FIX: ML Top Picks showing AVOID/CAUTION stocks** ✅ DONE Feb 26, 2026
  - High ML score + AVOID verdict was confusing
  - Filtered AVOID/CAUTION from ML Top Picks in all 3 locations
  - ML picks now only show where ML and technicals agree

- [x] **FIX: Data capture missing fields** ✅ DONE Feb 26, 2026
  - headless_scanner INSERT now captures: sector, rsi, volume_ratio, market_cap, vix_level, industry
  - New scans log complete data

- [ ] **FIX: Backfill RSI/volume/industry for old predictions**
  - RSI/volume_ratio only 37% filled, industry only 4%
  - Need backfill script to enrich existing 1,347 predictions
  - ML can't learn from data it doesn't have

- [ ] **FIX: Outcome tracker running too infrequently**
  - Only 57/1,347 have 1-month outcomes (should be ~400+)
  - 1-week: 403 tracked, but 1-month lagging
  - Need more frequent/automatic outcome updates

- [ ] **FIX: ML reasons too generic**
  - Every stock shows same "Above Moving Averages: 63%" reason
  - Need more granular/differentiated ML features
  - ML should learn per-sector, per-signal-combo patterns

- [ ] **FIX: Macro snapshots not visible in ML Analyzer**
  - Automation captures macro with each scan
  - Macro stored in JSON files + tracker
  - ML Analyzer doesn't display/use the macro data
  - Need: Show macro context in ML analysis UI
  - Need: ML learning to correlate macro → outcomes

- [ ] **FIX: Tab resizing issues**
  - Some tabs don't resize properly with window
  - Content gets cut off or doesn't expand
  - Need: Review pack/grid settings for all tabs
  - Tabs affected: (TBD - user to specify)

---

## 🔴 PHASE 1: CORE ML IMPROVEMENTS

- [x] **1. Win/Loss/Even Boundaries** ✅ DONE Feb 3, 2026
  - WIN > +3%, LOSS < -3%, EVEN = -3% to +3%
  - Updated ml_analyzer.py with thresholds
  - Recalculated 1058 existing outcomes
  - Result: 393 WIN, 313 LOSS, 352 EVEN

- [x] **1b. Scan Type Tracking** ✅ DONE Feb 3, 2026
  - Added scan_type column (batch, scan, prebreakout, breakout)
  - Backfilled 1068 records: batch (500), scan (538), prebreakout (30)
  - ML now knows which scanner found each stock

- [x] **1c. Criteria Tracking** ✅ DONE Feb 3, 2026
  - Added criteria_met column (JSON list of exact criteria)
  - Pre-breakout tracks: tight_range, range_contracting, quiet_volume, 
    near_52w_high, higher_lows, rsi_neutral, bollinger_squeeze, etc.
  - Breakout tracks: volume_surge, momentum_2w, ma_bullish_cross,
    insider_buying, analyst_upside, rsi_oversold, etc.
  - New ML methods: analyze_criteria_performance(), get_best_criteria_for_scan_type()
  - ML can now learn which criteria combos work best

- [ ] **2. ML Timing Prediction**
  - Track days to reach +5%, +10%
  - Track days to peak price
  - Learn which signals move faster
  - Display "Expected: 3-5 days to target"

- [ ] **3. Performance Dashboard**
  - Overall accuracy % over time
  - Rolling 30-day performance
  - Best/worst performing periods
  - Visual charts/graphs

- [ ] **4. Stop Loss Suggestions**
  - ML learns typical drawdown before recovery
  - Suggest stop loss levels per signal combo
  - Risk/reward ratios
  - Show average drawdown before recovery for each signal

- [x] **5. Confidence Scoring** ✅ DONE Feb 9, 2026
  - Based on sample size + number of factors matched
  - Shows "🟢 HIGH (75%)" vs "🟠 LOW (25%)" 
  - Displays avg samples and factors matched
  - Visible in scan results AND Full Report
  - Sample size indicator (80% from 878 samples vs 5 samples)

- [x] **5b. Verdict Threshold Optimization** ✅ DONE Feb 26, 2026
  - Discovered higher net scores actually underperform (net >= 60 = 28% WR)
  - ML sweet spot: scores 50-65 have 55% win rate
  - Updated verdicts: net >= 35 for BUY (was 20), removed easy STRONG BUY
  - ML 50-65 range can upgrade BUY → STRONG BUY
  - Applied to both scout_simple.py and headless_scanner.py

- [ ] **6. Fix ML Insights for Foreign/Thin Stocks**
  - Root cause: NoneType error when signals contain None values
  - Foreign stocks (e.g., PNG.V) fail ML analysis
  - Need robust null handling throughout signal processing
  - Currently shows "No ML insights available" as fallback
  - Should properly handle: Canadian (.TO, .V), international exchanges
  - Consider: separate ML models for different exchanges?

- [ ] **7. Penny Stock Scanner**
  - Different criteria than regular breakout
  - Volume spike detection (5x+ avg)
  - Low float filter
  - Momentum plays (not consolidation)
  - Higher risk tolerance thresholds
  - Social media mentions integration?

---

## 🟡 PHASE 2: AUTOMATION

- [ ] **5. Raspberry Pi Server Setup**
  - Install OS headless
  - Copy project, install dependencies
  - Set up SSH access
  - Configure cron jobs

- [ ] **6. Auto-Scan 8000 Stocks**
  - Get complete NYSE/NASDAQ ticker list
  - Break into batches
  - Run overnight scans
  - Store results in database

- [ ] **7. Auto Price Updates**
  - Daily refresh without manual click
  - Update outcomes automatically
  - Recalculate ML stats

- [ ] **8. Windows Notifications**
  - Alert when high-scoring stocks found
  - Configurable threshold (ML score > 70)
  - Sound + popup

---

## 🟢 PHASE 3: TRACKING & REPORTING

- [ ] **9. Portfolio Tracker**
  - Log actual trades (entry price, date, shares)
  - Track real P&L
  - Compare ML predictions vs actual results

- [ ] **10. Watchlist Alerts**
  - Set price/signal alerts on specific stocks
  - Notify when criteria met

- [ ] **11. Export to CSV/PDF**
  - Export scan results
  - Export ML performance reports
  - Shareable format

- [ ] **12. Web Interface**
  - Check results from phone/browser
  - Simple Flask/FastAPI dashboard
  - Accessible anywhere

---

## 🔵 PHASE 4: ADVANCED ANALYSIS

- [ ] **13. Sector Rotation Detection**
  - Which sectors are hot now
  - Money flow between sectors
  - Sector-based scoring

- [ ] **14. Sector-Specific Learning**
  - Tech signals ≠ Biotech signals
  - Industry-adjusted win rates

- [ ] **15. Market Condition Weighting**
  - Bull market vs bear market adjustments
  - VIX integration
  - SPY trend awareness

- [x] **15b. Macro Snapshot Capture** ✅ DONE Feb 3-4, 2026
  - Captures daily macro data at each scan
  - Tracks: SPY, VIX, 10 sector ETFs, commodities (gold/silver/oil), global indices
  - Stores in `macro_snapshots` table in ml_insights.db
  - 🌍 Macro tab added to view historical snapshots
  - ✅ **Phase 1:** Basic capture - DONE
  - ✅ **Phase 2:** Link predictions to macro_date - DONE Feb 3
  - ✅ **Phase 3:** Actual headlines by topic (not raw keywords) - DONE Feb 4
    - Headlines grouped by: Geopolitical, Fed, China, Inflation, etc.
    - Shows actual news: "Russia launches drone attack..." not just "war, war, war"
  - **TODO Phase 4:** ML learns which macro conditions help/hurt win rates
  - **TODO Phase 5:** Score adjustment based on current macro (e.g., silver miner + SLV down = reduce score)

- [ ] **15c. Dual Macro Tracking (Entry + Outcome)**
  - Add `outcome_macro_date` column to predictions table
  - When marking WIN/LOSS/EVEN, capture that day's macro snapshot
  - Ensure daily price updates trigger macro snapshot if none exists
  - ML learns patterns like:
    - "Stocks picked during low VIX that won during VIX spikes"
    - "Tech stocks picked when XLK down, recovered when Fed cut rates"
    - "Entry vs Outcome sector rotation patterns"
  - Enables causality analysis: what macro CHANGES led to wins?

- [ ] **16. Signal Decay Analysis**
  - Do signals work better fresh or aged?
  - How long does a signal stay valid?

- [ ] **17. Rolling Performance**
  - Last 7/30/90 days vs all-time
  - Identify if ML is improving

---

## ⚪ PHASE 5: DATA IMPROVEMENTS

- [ ] **18. More Social Sentiment**
  - Reddit trending stocks
  - Twitter/X mentions
  - StockTwits improvements

- [ ] **19. Institutional Holdings**
  - 13F filings analysis
  - Whale watching
  - Fund accumulation/distribution

- [ ] **20. Insider Transaction Details**
  - Dollar amounts, not just counts
  - Insider buy timing
  - Cluster buying detection

- [ ] **21. Options Unusual Activity**
  - Big money options bets
  - Call/put ratios
  - Unusual volume

- [ ] **22. Earnings Estimates**
  - Expected EPS vs historical beat rate
  - Whisper numbers

- [ ] **23. News Aggregation**
  - Multiple sources
  - Better headline scoring

---

## 🟣 PHASE 6: ADVANCED FEATURES

- [ ] **24. Backtesting Engine**
  - Test strategies on historical data
  - "What if I followed ML for past 6 months?"

- [ ] **25. Chart Integration**
  - Show price charts with signals
  - Entry/exit points marked

- [ ] **26. Pattern Recognition**
  - Cup & handle, head & shoulders
  - Flag/pennant patterns
  - Support/resistance levels

- [ ] **27. Multi-Timeframe Analysis**
  - Daily + weekly + monthly signals
  - Timeframe alignment

- [ ] **28. Economic Calendar**
  - Fed meetings, jobs reports
  - CPI, earnings season timing

- [ ] **29. Correlation Analysis**
  - Which stocks move together
  - Pair trading opportunities

- [ ] **30. Position Sizing**
  - ML suggests how much to buy
  - Based on confidence + portfolio size

- [ ] **31. Pre-market/After-hours Scanner**
  - Catch early movers
  - Gap detection

---

## 🟠 IDEAS & FUTURE ENHANCEMENTS

- [ ] Automated Data Quality Checks
  - Detect and alert on missing, stale, or obviously bad data (e.g., zero volume, outlier prices).
  - Add a dashboard or log for data integrity issues.

- [ ] Backtest Engine for Criteria Combos
  - Allow users to select any combination of criteria and run a historical backtest to see win/loss rates and average returns.
  - Visualize which combos worked best over time.

- [ ] User-Defined Custom Scans
  - Let users define and save their own scan criteria (via GUI or config file).
  - Run custom scans alongside built-in ones.

- [ ] Alert System
  - Email, SMS, or desktop notifications for new high-confidence picks, big moves, or when a scan completes.

- [ ] Sector/Industry Heatmaps
  - Visualize which sectors or industries are producing the most winners/losers in recent scans.

- [ ] Model Explainability
  - For each ML prediction, show which criteria contributed most to the score (feature importance).

- [ ] API for External Access
  - REST API to fetch scan results, ML stats, or trigger scans from other tools.

- [ ] Automated Report Generation
  - Generate daily/weekly PDF or HTML reports summarizing scan results, ML performance, and market trends.

- [ ] Cloud Sync/Backup
  - Option to sync results and settings to the cloud for backup and multi-device access.

- [ ] User Feedback Loop
  - Allow users to mark predictions as “good” or “bad” after the fact, and use this feedback to improve the ML model.

---

## 📊 PROGRESS TRACKER

| Phase | Tasks | Completed | Progress |
|-------|-------|-----------|----------|
| Priority Fixes | 11 | 6 | 🟩🟩🟩🟩🟩🟩⬜⬜⬜⬜⬜ |
| Phase 1 - ML Core | 7 | 4 | 🟩🟩🟩🟩⬜⬜⬜ |
| Phase 2 - Automation | 4 | 0 | ⬜⬜⬜⬜ |
| Phase 3 - Tracking | 4 | 0 | ⬜⬜⬜⬜ |
| Phase 4 - Advanced Analysis | 6 | 1 | 🟩⬜⬜⬜⬜⬜ |
| Phase 5 - Data | 6 | 0 | ⬜⬜⬜⬜⬜⬜ |
| Phase 6 - Advanced Features | 8 | 0 | ⬜⬜⬜⬜⬜⬜⬜⬜ |
| **TOTAL** | **46** | **11** | **24%** |

---

## 🎯 THIS WEEK'S PRIORITY

1. Test stock news + macro tags with live Monday scan
2. Add weekend skip to automation scheduler
3. Backfill RSI/volume/industry data for old predictions
4. Fix outcome tracker — get 1-month outcomes caught up
5. Make ML reasons more granular (per-sector, per-combo)

---

*Last Updated: March 1, 2026*
