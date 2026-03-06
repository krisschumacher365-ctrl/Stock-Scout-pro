# Batch Scanning Guide

## Problem Solved
The original scanner would timeout or stop early when scanning thousands of stocks, resulting in only A-B stocks being analyzed. 

**Batch scanning** solves this by:
- Splitting all stocks into 5 alphabetical batches (A-E, F-J, K-O, P-T, U-Z)
- Scanning each batch separately
- Merging all results into one comprehensive report

---

## Quick Start

### Option 1: PowerShell Script (Easiest)
```powershell
.\run_batch_scan.ps1
```

### Option 2: Python Command
```powershell
python run_batch_scan.py
```

### Option 3: Regular Scan (Single Batch)
```powershell
python main.py
```

---

## How It Works

1. **Split Phase**: All tickers are divided into 5 batches by first letter
2. **Scan Phase**: Each batch is scanned independently (takes 5-10 min per batch)
3. **Merge Phase**: All batch results are combined
4. **Report Phase**: One comprehensive HTML/CSV/JSON report is generated

---

## Batch Results Location

Batch scan results are saved to:
```
batch_results/
  batch_A-E_2025-10-22_10-30-15.json
  batch_F-J_2025-10-22_10-40-22.json
  batch_K-O_2025-10-22_10-50-18.json
  batch_P-T_2025-10-22_11-00-45.json
  batch_U-Z_2025-10-22_11-10-33.json
```

Final reports are saved to:
```
reports/
  stock_report_2025-10-22_11-15-00.html
  stock_report_2025-10-22_11-15-00.csv
  stock_report_2025-10-22_11-15-00.json
```

---

## Expected Timeline

| Batch | Tickers | Estimated Time |
|-------|---------|----------------|
| A-E   | ~800    | 8-12 minutes   |
| F-J   | ~400    | 5-8 minutes    |
| K-O   | ~500    | 6-10 minutes   |
| P-T   | ~700    | 8-12 minutes   |
| U-Z   | ~245    | 3-5 minutes    |
| **Total** | **~2,645** | **30-47 minutes** |

*Times vary based on internet speed and API rate limits*

---

## Configuration

### Adjust Batch Size
Edit `run_batch_scan.py` line 29:
```python
batches = batch_scanner.split_tickers_by_letter(all_tickers, letters_per_batch=5)
```

Options:
- `letters_per_batch=5` → 5 batches (A-E, F-J, K-O, P-T, U-Z) ← **Recommended**
- `letters_per_batch=3` → 9 batches (A-C, D-F, G-I, ...)
- `letters_per_batch=1` → 26 batches (A, B, C, ...)

### Parallel Workers
Edit `config.py`:
```python
MAX_WORKERS = 10  # More workers = faster, but more API calls
```

---

## Troubleshooting

### "Scan stopped at batch F-J"
- One batch failed. Check the error message.
- Partial results are still saved and can be merged manually.

### "No batch results to merge"
- All batches failed. Check your internet connection and API keys.
- Try running a single batch manually for debugging.

### "Only seeing A-E stocks in report"
- You may have run the regular scanner instead of batch scanner.
- Use `run_batch_scan.py` or `run_batch_scan.ps1` instead of `main.py`.

---

## Advanced: Manual Batch Control

### Run a Single Batch
```python
from main import StockAnalyzer
from data_fetcher import DataFetcher

# Get tickers
fetcher = DataFetcher()
all_tickers = fetcher.get_stock_universe()

# Filter for A-E only
batch_tickers = [t for t in all_tickers if t[0] in 'ABCDE']

# Run analyzer
analyzer = StockAnalyzer(batch_mode=True, batch_name='A-E')
analyzer.data_fetcher.get_stock_universe = lambda: batch_tickers
analyzer.run()
```

### Merge Existing Batches
```python
from batch_scanner import BatchScanner
from reporter import Reporter

scanner = BatchScanner()
merged_stocks, merged_stats = scanner.merge_batch_results()

reporter = Reporter()
reports = reporter.generate_reports(merged_stocks, merged_stats)
print(f"Reports generated: {reports}")
```

---

## Daily Automation (Future)

To run automatically every day:
1. Create a Windows Task Scheduler task
2. Action: `C:\...\python.exe run_batch_scan.py`
3. Trigger: Daily at 9:00 AM (after market open)

---

## Notes

- Batch mode saves intermediate results, so if the scan crashes, you don't lose everything
- Each batch is independent, so you can run them in parallel if needed
- The merger removes duplicates and sorts by score
- All existing filtering and scoring logic remains the same

---

**Questions?** Check `PROGRAM_GOALS_CHECKLIST.md` or review the code in:
- `batch_scanner.py` - Batch management
- `run_batch_scan.py` - Main batch runner
- `main.py` - Updated to support batch mode
