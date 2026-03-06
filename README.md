# Stock Scout Pro

**AI-Powered Stock Analysis Suite -- 45,000+ Lines of Python**

A full-featured desktop application for discovering breakout stocks, tracking predictions, backtesting strategies, and training machine learning models that learn from your trading history. Scans thousands of tickers across NYSE, NASDAQ, AMEX, TSX, and OTC markets using multi-source data validation.

---

## Architecture Overview

Stock Scout Pro is a modular system built around a **unified tabbed launcher** (`stock_scout_pro.py`) that lazy-loads six major modules on demand:

| Module | File | Lines | Purpose |
|--------|------|-------|---------|
| **Scanner** | `scout_simple.py` | 8,909 | Main scanning engine with GUI -- quick scan, pre-breakout detection, watchlist |
| **ML Analyzer** | `ml_analyzer.py` | 4,244 | Signal correlation analysis, pattern detection, win-rate tracking |
| **Prediction Tracker** | `prediction_tracker.py` | 1,942 | Log predictions, track accuracy per batch, performance metrics |
| **News Scorer** | `news_scorer.py` | 1,752 | Macro news event tracking, sector impact analysis, news-based scoring (0-100) |
| **Headless Scanner** | `headless_scanner.py` | 1,571 | CLI automation -- run scans without GUI, auto-log to tracker |
| **Backtester** | `backtester.py` | 651 | Test prediction logic against historical price data |
| **Breakout Hunter** | `breakout_hunter.py` | 620 | Discover obscure small-caps with catalyst-driven breakout potential |
| **AI Analyst** | `ai_analyst.py` | 519 | Query GPT-4o / local LLMs with cached stock data for insights |
| **Performance Dashboard** | `performance_dashboard.py` | 516 | Visual ML and prediction performance tracking |
| **Automation UI** | `automation_ui.py` | 823 | Schedule and manage automated scan pipelines |

**Total: 125 Python files -- 45,361 lines of code**

---

## Key Features

### Multi-Source Data Pipeline

Data is fetched, cross-validated, and confidence-scored from multiple providers:

- **Yahoo Finance** -- Price, volume, fundamentals (primary, free)
- **Polygon.io** -- Real-time market data (free tier)
- **Finviz** -- Screener data, short interest, analyst ratings (web scraping)
- **OpenInsider** -- Insider buying/selling activity
- **Alpha Vantage** -- Cross-validation source (free API)
- **IEX Cloud** -- Additional fundamental data
- **Financial Modeling Prep** -- Alternative financial data
- **Russell 2000 / OTC Markets** -- Small-cap and penny stock universes

All sources are abstracted in the `data_sources/` package with toggle switches in `config.py`.

### Data Validation System

The `validators/` package cross-checks data between sources:

- **PriceValidator** -- Compares prices across sources (2% tolerance)
- **FundamentalValidator** -- Cross-validates financial metrics (10% tolerance)
- **ConfidenceScorer** -- Weighted confidence score (0-100) based on price accuracy, fundamental accuracy, and data completeness

### Machine Learning Pipeline

A four-layer ML system that learns from your prediction history:

1. **Signal Normalization** -- 40+ raw signals normalized to pattern categories (e.g., "Institutional Buying", "Volume Surge", "Earnings Catalyst")
2. **Correlation Analysis** -- Tests 400+ 2-signal and 3-signal combinations against historical outcomes
3. **Win-Rate Scoring** -- Calculates win rate, average return, and sample size per pattern
4. **Live Scoring** -- New scans are scored in real-time using learned pattern weights

Outcomes use configurable thresholds: >+3% = WIN, <-3% = LOSS, between = EVEN.

### Technical Analysis Engine

- RSI, MACD, Bollinger Bands, SMA/EMA (20/50/200-day)
- Volume surge detection (configurable multiplier)
- Support/resistance level identification
- Momentum scoring with weighted components
- 52-week high/low proximity analysis

### Scanning Modes

- **Quick Scan** -- Enter any ticker(s) for instant multi-source analysis
- **Pre-Breakout Scanner** -- Full market scan for consolidating setups
- **Breakout Hunter** -- Find obscure small-caps via Finviz screener, recent IPOs, and cached data
- **Batch Scanner** -- Alphabetical batch scanning (A-E, F-J, etc.) for full market coverage
- **Headless Scanner** -- CLI mode for scheduled/automated scanning without GUI

### Prediction Tracking

- Log any scanned stock as a prediction with one click
- Multiple batches per day -- each scan creates a separate trackable batch
- Auto-fetch current prices to calculate returns
- Batch-level and aggregate performance metrics
- Matplotlib charts for visual performance tracking

### Automation and Scheduling

- Headless scanner supports cron/Task Scheduler integration
- ML pipeline automation (train -> scan -> log -> learn)
- Price updater for batch result tracking
- Configurable scan schedules via automation UI

### Scoring System

Weighted composite scoring with configurable weights:

```
Technical Score:    35%    (RSI, MACD, MAs, Bollinger)
Fundamental Score:  25%    (P/E, debt, liquidity, growth)
Volume Score:       15%    (surge detection, average volume)
Momentum Score:     10%    (1W/1M price change)
Data Confidence:     5%    (multi-source validation)
Insider Activity:    5%    (buy/sell ratio)
Short Interest:      5%    (squeeze potential)
```

---

## Project Structure

```
stock-analyzer/
|
|-- stock_scout_pro.py       # Unified tabbed launcher (entry point)
|-- scout_simple.py          # Main scanner engine + GUI (8,909 lines)
|-- scout_gui.py             # Alternative GUI wrapper
|-- launcher.py              # Simple CLI launcher
|-- main.py                  # Batch analysis pipeline (no GUI)
|-- config.py                # All scanner settings and thresholds
|-- ui_theme.py              # Unified dark theme (colors, fonts, padding)
|
|-- ml_analyzer.py           # ML signal analysis and pattern detection
|-- prediction_tracker.py    # Prediction logging and accuracy tracking
|-- news_scorer.py           # Macro news impact scoring
|-- backtester.py            # Historical strategy backtesting
|-- breakout_hunter.py       # Obscure stock discovery engine
|-- ai_analyst.py            # LLM-powered stock analysis
|-- performance_dashboard.py # Visual performance tracking
|-- performance_tracker.py   # Performance data management
|-- automation_ui.py         # Scan scheduling interface
|
|-- scorer.py                # Stock scoring engine
|-- data_fetcher.py          # Multi-source data fetching
|-- technical_analyzer.py    # Technical indicator calculations
|-- fundamental_filter.py    # Fundamental quality filtering
|-- comparison_analyzer.py   # Day-over-day scan comparison
|-- early_growth_detector.py # Early-stage growth signal detection
|-- batch_scanner.py         # Alphabetical batch scanning
|-- reporter.py              # HTML/CSV/JSON report generation
|-- stock_universe.py        # Stock list management
|-- cache_updater.py         # Data cache refresh engine
|
|-- headless_scanner.py      # CLI scanner for automation
|-- headless_ml_pipeline.py  # CLI ML training pipeline
|-- headless_price_updater.py# CLI price update for predictions
|-- automated_scanner.py     # Automated scan runner
|
|-- data_sources/            # Multi-source data package
|   |-- alpha_vantage.py     # Alpha Vantage API client
|   |-- polygon_api.py       # Polygon.io API client
|   |-- fmp_api.py           # Financial Modeling Prep client
|   |-- iex_cloud.py         # IEX Cloud API client
|   |-- finviz_scraper.py    # Finviz web scraper
|   |-- insider_trading.py   # OpenInsider scraper
|   |-- short_interest.py    # Short interest data
|   |-- otc_markets.py       # OTC Markets data
|   |-- russell_2000.py      # Russell 2000 index fetcher
|
|-- validators/              # Data cross-validation package
|   |-- price_validator.py   # Multi-source price validation
|   |-- fundamental_validator.py # Fundamental data validation
|   |-- confidence_scorer.py # Composite confidence scoring
|
|-- requirements.txt
|-- README.md
```

---

## Installation

### Prerequisites

- Python 3.10+
- pip

### Setup

```bash
# Clone the repo
git clone https://github.com/krisschumacher365-ctrl/Stock-Scout-Pro.git
cd Stock-Scout-Pro

# Create virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate    # Windows
source .venv/bin/activate # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

### Optional API Keys

Set as environment variables for enhanced data coverage:

```bash
set POLYGON_API_KEY=your_key        # Polygon.io (recommended, free tier)
set ALPHA_VANTAGE_API_KEY=your_key  # Alpha Vantage
set IEX_API_KEY=your_key            # IEX Cloud
set FMP_API_KEY=your_key            # Financial Modeling Prep
set OPENAI_API_KEY=your_key         # For AI Analyst module
```

---

## Usage

### Launch the Full Suite

```bash
python stock_scout_pro.py
```

Opens the unified tabbed interface with lazy-loaded modules.

### Launch Scanner Only

```bash
python scout_simple.py
```

### Run Headless Scan (Automation)

```bash
python headless_scanner.py --scan prebreakout
python headless_scanner.py --scan breakout
python headless_scanner.py --scan both
```

### Run Full Market Analysis (CLI)

```bash
python main.py
```

Scans entire stock universe, generates HTML/CSV/JSON reports with day-over-day comparison.

---

## ML Workflow

```
SCAN           Find stocks with technical signals
     |
PREDICT        Log predictions to tracker with one click
     |
WAIT           Let time pass (1+ weeks)
     |
IMPORT         Import batch results into ML Analyzer
     |
FETCH PRICES   Get current prices for outcome calculation
     |
ANALYZE        ML learns which signal combos lead to wins
     |
SCORE          Future scans scored using learned patterns
```

---

## Configuration

All settings live in `config.py`:

```python
# Scanner filters
MIN_MARKET_CAP = 10        # $10M minimum
MIN_AVG_VOLUME = 10000     # Include micro-caps
MIN_STOCK_PRICE = 0.10     # Include penny stocks

# Technical thresholds
RSI_MIN, RSI_MAX = 40, 75
VOLUME_SURGE_MULTIPLIER = 1.2

# Data source toggles
ENABLE_POLYGON = True
ENABLE_YAHOO_FINANCE = True
ENABLE_FINVIZ = True
ENABLE_RUSSELL2000 = True
ENABLE_OTC_MARKETS = True

# Performance
MAX_WORKERS = 10            # Parallel analysis threads
```

---

## Tech Stack

| Category | Technology |
|----------|-----------|
| Language | Python 3.10+ |
| GUI | Tkinter + ttkbootstrap |
| Charts | Matplotlib (TkAgg backend) |
| Finance Data | yfinance, Polygon.io, Alpha Vantage, IEX Cloud, FMP |
| Web Scraping | requests, BeautifulSoup4, lxml |
| Database | SQLite3 (predictions.db, ml_insights.db) |
| AI Integration | OpenAI GPT-4o (optional) |
| Concurrency | ThreadPoolExecutor, threading |
| Data | pandas, numpy |

---

## Disclaimer

This software is for educational and research purposes only. Stock trading involves significant risk of loss. Past performance of the ML system does not guarantee future results. Always do your own research before making investment decisions.

---

## License

Personal / Educational Use
