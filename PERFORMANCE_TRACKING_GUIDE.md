# Performance Tracking System

## Overview

The Performance Tracker **logs every prediction** and validates them against actual market performance. This helps the AI learn what works and what doesn't.

---

## How It Works

### 1. **Automatic Logging**
Every time you run a scan, predictions are automatically logged:
```
performance_logs/
  predictions.json          ← All predictions with scores, signals, reasons
  validation_results.json   ← Validated results with actual returns
  performance_report_*.txt  ← Analysis reports
```

### 2. **Validation**
After 1+ days, run the validator to check actual performance:
```powershell
python performance_tracker.py
```

### 3. **Learning**
The system analyzes:
- ✅ Which predictions were correct
- ❌ Which predictions were wrong
- 📊 Which signals correlated with success
- 🎯 How to adjust scoring for better accuracy

---

## What Gets Tracked

For each prediction, we log:
- **Ticker & Name**
- **Prediction Date**
- **Initial Price**
- **Predicted Return** (e.g., +25%)
- **Predicted Timeframe** (e.g., 3-6 months)
- **All Scores** (total, fundamental, technical, momentum, volume, early growth)
- **Signals** (RSI, MA crossings, volume spikes, etc.)
- **Reasons** (why we think it will rise)
- **Warnings** (risk factors)

---

## Validation Process

After predictions are 1+ days old, the tracker:
1. **Fetches actual price data** from Yahoo Finance
2. **Calculates actual returns** at:
   - 1 day
   - 1 week (5 trading days)
   - 1 month (20 trading days)
   - Current (ongoing)
3. **Compares** predicted vs. actual
4. **Determines accuracy**:
   - ✓ Correct if predicted positive and actual is positive
   - ✗ Wrong if predicted positive but actual is negative
5. **Calculates error**: Difference between predicted and actual return

---

## Performance Report

The report shows:

### Overall Metrics
- **Accuracy Rate**: What % of predictions were correct
- **Average Predicted Return**: What we expected
- **Average Actual Return**: What actually happened (1d, 1w, 1m)
- **Average Error**: How far off we were

### By Report Type
- **Standard Report**: Momentum-based predictions
- **Early Growth Report**: Value/oversold predictions

### Best & Worst
- Top 10 best predictions (highest returns)
- Top 10 worst predictions (biggest losses/errors)

### Signal Effectiveness
- Which signals appear most in correct predictions
- Which signals to trust vs. ignore

### Recommendations
- Adjust scoring weights
- Change filters
- Improve prediction logic

---

## Usage

### Automatic (Recommended)
Predictions are **automatically logged** when you run:
```powershell
python run_batch_scan.py         # Logs standard predictions
python early_growth_detector.py   # Logs early growth predictions
```

### Manual Validation
After 1+ days, validate and generate report:
```powershell
python performance_tracker.py
```

### Custom Timeframes
Validate predictions that are 7+ days old:
```python
from performance_tracker import PerformanceTracker

tracker = PerformanceTracker()
tracker.validate_predictions(days_old=7)  # Validate week-old predictions
tracker.generate_performance_report()
```

---

## Example Output

```
📊 PERFORMANCE SUMMARY
════════════════════════════════════════════════
Accuracy: 67.5% (27/40 correct)
Avg Predicted Return: 22.3%
Avg Actual Return (1-week): 18.7%
Avg Error: 8.4%

📈 STANDARD REPORT PERFORMANCE
Predictions: 25
Accuracy: 64.0%
Avg Actual Return (1w): 12.3%

🌱 EARLY GROWTH REPORT PERFORMANCE
Predictions: 15
Accuracy: 73.3%
Avg Actual Return (1w): 28.5%  ← Early growth doing better!

🏆 BEST PREDICTIONS
1. AVAH: Predicted 30.0%, Actual 45.2% (1w) ✓
2. CPRX: Predicted 35.0%, Actual 38.7% (1w) ✓
3. SD: Predicted 25.0%, Actual 32.1% (1w) ✓

📉 WORST PREDICTIONS
1. BYND: Predicted 20.0%, Actual -15.3% (1w) ✗
2. TXN: Predicted 10.0%, Actual -8.2% (1w) ✗

🔍 SIGNAL EFFECTIVENESS
✓ RSI Oversold (30-45): 12 correct predictions
✓ High Volume: 10 correct predictions
✓ Below 50-day MA: 8 correct predictions
```

---

## Learning Loop

### Week 1
1. Run scans, log predictions
2. Wait 7 days
3. Validate and see results

### Week 2
1. Review performance report
2. Adjust config.py based on findings:
   - If early growth outperforms, increase its weight
   - If certain signals work, increase their scores
   - If certain warnings correlate with failures, add stronger filters
3. Run new scans with adjusted settings
4. Compare Week 2 vs. Week 1 accuracy

### Continuous Improvement
- Track accuracy over time
- Identify patterns in successful predictions
- Refine scoring algorithms
- Build confidence in the system

---

## Files

### Input (Auto-generated)
- `batch_results/*.json` - Scan results with predictions

### Output
- `performance_logs/predictions.json` - All logged predictions
- `performance_logs/validation_results.json` - Validated results
- `performance_logs/performance_report_*.txt` - Analysis reports

---

## Tips

1. **Wait before validating**: Give predictions time to play out (1 week minimum)
2. **Track both report types**: Standard vs. Early Growth - which works better?
3. **Focus on signals**: Which technical indicators actually predict success?
4. **Adjust gradually**: Make small changes based on data, not gut feelings
5. **Keep historical data**: Don't delete old logs - track improvement over months

---

## Advanced: Signal Analysis

To find which signals work best:
```python
from performance_tracker import PerformanceTracker
import json

tracker = PerformanceTracker()

# Get all correct predictions
correct = [r for r in tracker.results if r['prediction_correct']]

# Count signal frequency
signal_counts = {}
for result in correct:
    for signal in result['signals']:
        key = signal.split(':')[0]
        signal_counts[key] = signal_counts.get(key, 0) + 1

# Print top signals
for signal, count in sorted(signal_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
    print(f"{signal}: {count} successful predictions")
```

---

## Troubleshooting

**"No predictions to validate"**
- You need to wait at least 1 day after logging predictions
- Make sure you ran a scan with the updated code

**"Error validating ticker"**
- Stock may have been delisted
- Yahoo Finance API may be down
- Just skip it and continue

**"Low accuracy rate"**
- Normal in first few weeks as the system learns
- Market conditions may have changed
- Consider adjusting timeframes (validate at 1 month instead of 1 week)

---

**The system gets smarter over time as you validate more predictions!** 📈
