# Automated Stock Analyzer Application

## Overview
This application provides automated stock scanning with a GUI dashboard and background scheduler.

## 🚀 Quick Start

### Option 1: GUI Dashboard (Recommended)
```bash
python dashboard.py
```

The dashboard provides:
- **Quick Actions Tab**: Run scans manually with one click
- **Latest Results Tab**: View recent scan results
- **Automation Settings Tab**: Configure schedule times
- **Performance Tab**: Track prediction accuracy

### Option 2: Background Automation
```bash
python automated_scanner.py
```

Runs scans automatically on schedule without GUI (can run in background).

## 📋 Features

### 1. **Automated Scanning**
- Runs batch scans during market hours (default: 9:45 AM)
- Runs early growth analysis after market close (default: 5:30 PM)
- Weekly performance validation (default: Monday 8:00 AM)

### 2. **GUI Dashboard**
- One-click manual scans
- View latest results in clean interface
- Configure automation schedule
- Track performance statistics
- View HTML reports in browser

### 3. **Performance Tracking**
- Automatic prediction logging
- Accuracy validation after 1+ days
- Performance statistics and trends
- Identifies which signals work best

## ⚙️ Configuration

### Automation Schedule
Edit via dashboard or manually edit `automation_config.json`:

```json
{
  "morning_scan_time": "09:45",
  "evening_analysis_time": "17:30",
  "weekly_validation_day": "Monday",
  "weekly_validation_time": "08:00",
  "enabled": true,
  "email_notifications": false,
  "email_address": null
}
```

### Scanner Settings
Edit `config.py` to adjust filters:
- Minimum market cap
- Minimum volume
- Price ranges
- Technical indicator thresholds

## 📊 Output Files

### Reports (reports/)
- `qualified_stocks_*.html` - Visual report (open in browser)
- `qualified_stocks_*.csv` - Spreadsheet format
- `qualified_stocks_*.json` - Raw data

### Batch Results (batch_results/)
- `batch_*_results_*.json` - Individual batch results
- `merged_results_*.json` - Combined results

### Performance Logs (performance_logs/)
- `predictions.json` - All predictions with validation status
- `validation_report_*.txt` - Weekly validation reports

### Automation Logs (automation_logs/)
- `scheduler.log` - Automation activity log

## 🔄 Workflow

### Daily Workflow (Automated)
1. **9:45 AM** - Batch scan runs (during market hours)
   - Fetches 2,600+ stocks
   - Filters qualified candidates
   - Generates reports
   - Logs predictions

2. **5:30 PM** - Early growth analysis runs (after market close)
   - Analyzes batch results
   - Finds pre-breakout opportunities
   - Logs early growth predictions

3. **Monday 8:00 AM** - Weekly validation runs
   - Validates all pending predictions
   - Calculates accuracy
   - Generates performance report

### Manual Workflow (Dashboard)
1. Open dashboard: `python dashboard.py`
2. Go to "Quick Actions" tab
3. Click "Run Batch Scan" (during market hours 9:30 AM - 4:00 PM EST)
4. Click "Run Early Growth Analysis" (anytime)
5. Click "View Latest Report" to see results
6. After 1+ day, click "Run Performance Validation"
7. Check "Performance" tab for accuracy stats

## 🎯 Use Cases

### For Active Trading
1. Run batch scan in morning
2. Review top picks in HTML report
3. Research selected stocks
4. Place trades

### For Long-Term Tracking
1. Enable automation
2. Let it run daily in background
3. Review weekly validation reports
4. Track accuracy over time
5. Refine strategy based on results

### For Research
1. Run batch scan
2. Export CSV for analysis
3. Use JSON for custom processing
4. Track signals that work best

## 🛠️ Advanced Setup

### Windows Task Scheduler (Auto-start on boot)
1. Open Task Scheduler
2. Create Task
3. Trigger: At system startup
4. Action: Start program
   - Program: `C:\Users\kriss\AppData\Local\Programs\Python\Python313\python.exe`
   - Arguments: `automated_scanner.py`
   - Start in: `C:\Users\kriss\stocks\stock-analyzer`
5. Run whether user is logged on or not

### Email Notifications (Future)
Currently logs only. To add email:
1. Edit `automated_scanner.py`
2. Implement `send_notification()` method
3. Use `smtplib` for email sending
4. Enable in `automation_config.json`

## 📈 Performance Optimization

### Scan Speed
- Batch scanning: ~2-5 minutes (with cache)
- Early growth analysis: ~10-30 seconds (uses cache)
- Validation: ~2-5 minutes (depends on predictions)

### Resource Usage
- CPU: Low during scans, minimal in background
- Memory: ~100-200 MB
- Network: Moderate during scans, none after hours
- Disk: ~10-50 MB per day (logs + results)

## 🐛 Troubleshooting

### Scan Returns 0 Results
- **Cause**: Running after market hours
- **Solution**: Run during 9:30 AM - 4:00 PM EST or use cached data

### Dashboard Won't Start
- **Cause**: Missing tkinter
- **Solution**: Install: `pip install tk`

### Automation Not Running
- **Cause**: Config disabled
- **Solution**: Check `automation_config.json` - set `"enabled": true`

### No Predictions in Performance Tab
- **Cause**: Haven't run any scans yet
- **Solution**: Run a batch scan or early growth analysis first

## 📝 Tips

### Best Practices
1. **Run morning scans during market hours** (9:45 AM EST)
2. **Run evening analysis after close** (5:30 PM EST)
3. **Wait 1 week before validating** predictions
4. **Review performance monthly** to refine strategy
5. **Keep automation running** for consistent data

### Interpreting Results
- **Score 60+**: Strong buy signal
- **Score 50-59**: Moderate opportunity
- **Score 40-49**: Watch list
- **Score <40**: Low confidence

### Risk Management
- System provides signals, not financial advice
- Always do your own research
- Diversify investments
- Use stop losses
- Start with paper trading to validate

## 📚 Related Files
- `BATCH_SCANNING_GUIDE.md` - Batch scanning details
- `EARLY_GROWTH_GUIDE.md` - Early growth strategy
- `PERFORMANCE_TRACKING_GUIDE.md` - Validation system
- `SYSTEM_SUMMARY.md` - Complete system overview

## 🆘 Support
Check logs for errors:
- Scanner errors: Console output
- Automation errors: `automation_logs/scheduler.log`
- Validation errors: `performance_logs/validation_report_*.txt`
