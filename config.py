"""
Configuration file for Stock Analyzer
Adjust these settings to customize the scanner behavior
"""

# ============================================================
# SCANNING SETTINGS - CAST A WIDE NET
# ============================================================
# Philosophy: Include everything with potential, report risks in warnings

# Minimum market cap (in millions) to consider
MIN_MARKET_CAP = 10  # $10M minimum (includes micro and nano-caps)

# Minimum average daily volume
# Low threshold to catch early-stage opportunities
MIN_AVG_VOLUME = 10000  # 10k shares/day minimum (very permissive)

# Volume levels that trigger warnings (for risk reporting)
WARN_LOW_VOLUME = 50000  # Warn if < 50k (harder to trade)
WARN_VERY_LOW_VOLUME = 10000  # Warn strongly if < 10k (very illiquid)

# Maximum price per share (None = no limit)
MAX_STOCK_PRICE = None  # Allow any price

# Minimum stock price - INCLUDES PENNY STOCKS
MIN_STOCK_PRICE = 0.10  # $0.10 minimum (sub-penny stocks allowed)
# Note: Sub-$1 stocks have highest risk AND highest potential

# ============================================================
# FUNDAMENTAL FILTERS - ONLY BASIC QUALITY CHECKS
# ============================================================
# Philosophy: Find opportunities, report risks, let USER decide

# Maximum debt-to-equity ratio (None = no limit)
# Set to None to allow high-debt turnaround plays
MAX_DEBT_TO_EQUITY = None  # Report debt in warnings, don't filter

# Minimum current ratio (liquidity)
# Set to None to allow all stocks
MIN_CURRENT_RATIO = None  # Report liquidity issues, don't filter

# Require positive earnings (profit)?
REQUIRE_PROFITABLE = False  # Many high-growth stocks aren't profitable yet

# ============================================================
# RISK REPORTING (Not filtering - just flagging)
# ============================================================
# These thresholds determine what shows up as WARNINGS in reports

# Debt levels that trigger warnings
WARN_HIGH_DEBT = 2.0  # Warn if D/E > 2.0
WARN_VERY_HIGH_DEBT = 5.0  # Warn strongly if D/E > 5.0

# Liquidity levels that trigger warnings
WARN_LOW_LIQUIDITY = 1.0  # Warn if current ratio < 1.0
WARN_VERY_LOW_LIQUIDITY = 0.5  # Warn strongly if < 0.5

# Volatility warnings
WARN_HIGH_VOLATILITY = 0.05  # Warn if daily volatility > 5%
WARN_EXTREME_VOLATILITY = 0.10  # Warn strongly if > 10%

# Valuation warnings
WARN_HIGH_PE = 50  # Warn if P/E > 50
WARN_EXTREME_PE = 100  # Warn strongly if P/E > 100

# ============================================================
# TECHNICAL ANALYSIS SETTINGS
# ============================================================

# RSI (Relative Strength Index) range for bullish signals
# 30-70 is the sweet spot (not oversold, not overbought)
RSI_MIN = 40  # Above oversold
RSI_MAX = 75  # Below extreme overbought

# Moving Average periods (in days)
MA_SHORT = 20   # Short-term trend (about 1 month)
MA_MEDIUM = 50  # Medium-term trend (about 2.5 months)
MA_LONG = 200   # Long-term trend (about 1 year)

# Volume surge threshold
# Stock should have higher than average volume (indicates interest)
VOLUME_SURGE_MULTIPLIER = 1.2  # 20% above average

# Minimum price change percentage (recent momentum)
# Looking for stocks already moving
MIN_PRICE_CHANGE_1W = -5   # Max 5% down in past week
MIN_PRICE_CHANGE_1M = 0    # Positive momentum over month

# ============================================================
# SCORING WEIGHTS (must add up to 100)
# ============================================================

WEIGHTS = {
    'technical_score': 35,      # Technical momentum signals (reduced from 40)
    'fundamental_score': 25,    # Financial health (reduced from 30)
    'volume_score': 15,         # Trading activity (unchanged)
    'momentum_score': 10,       # Price momentum (reduced from 15)
    'data_confidence': 5,       # Data quality/validation (NEW)
    'insider_activity': 5,      # Insider buying/selling (NEW)
    'short_interest': 5         # Short squeeze potential (NEW)
}

# ============================================================
# REPORT SETTINGS
# ============================================================

# Number of top stocks to include in report
TOP_STOCKS_COUNT = 20

# Report output directory
REPORT_DIR = "reports"

# Report formats to generate
GENERATE_HTML = True
GENERATE_CSV = True
GENERATE_JSON = True

# ============================================================
# DATA SOURCES
# ============================================================

# API Keys (optional - improves data quality with cross-validation)
# Get free API keys:
# - Polygon.io: https://polygon.io/ (FREE tier: unlimited stocks, 5 API calls/min) ⭐ PRIMARY RECOMMENDED
# - Alpha Vantage: https://www.alphavantage.co/support/#api-key (25 calls/day, 500/month free)
# - IEX Cloud: https://iexcloud.io/ (500k msgs/month free)
# - Financial Modeling Prep: https://site.financialmodelingprep.com/developer/docs (250 calls/day free)
import os
POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")  # Set via environment variable
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY")  # Set via environment variable ✅ SECURE
IEX_API_KEY = os.getenv("IEX_API_KEY")  # Set via environment variable
FMP_API_KEY = os.getenv("FMP_API_KEY")  # Set via environment variable

# Enable/Disable Data Sources (toggle to control which sources are used)
ENABLE_POLYGON = True             # Polygon.io API ⭐ PRIMARY DATA SOURCE
ENABLE_YAHOO_FINANCE = True       # Fallback source (free, no API key needed)
ENABLE_FINVIZ = True              # Web scraping for penny stocks and small-caps
ENABLE_RUSSELL2000 = True         # Russell 2000 small-cap index
ENABLE_OTC_MARKETS = True         # OTC penny stocks (OTCQX, OTCQB, Pink Sheets)
ENABLE_ALPHA_VANTAGE = False      # ⚠️ DISABLED - Daily limit reached (25 calls/day). Reset tomorrow!
ENABLE_IEX_CLOUD = False          # Requires API key (set IEX_API_KEY above)
ENABLE_FMP_API = False            # Requires API key (set FMP_API_KEY above)
ENABLE_INSIDER_TRADING = False    # ⚠️ TEMPORARILY DISABLED - Causing delays
ENABLE_SHORT_INTEREST = False     # ⚠️ TEMPORARILY DISABLED - Connection timeouts

# Stock universes to scan
# You can customize this list based on what you want to scan
STOCK_LISTS = {
    'sp500': True,          # S&P 500 stocks
    'nasdaq100': True,      # NASDAQ 100 stocks
    'tsx_composite': True,  # TSX Composite (Canadian)
    'russell2000': True,    # Russell 2000 - ENABLED for small caps!
}

# Exchanges to include
EXCHANGES = ['NYSE', 'NASDAQ', 'TSX', 'TSXV', 'AMEX']

# ============================================================
# DATA VALIDATION SETTINGS
# ============================================================

# Multi-source data fetching settings
REQUIRE_ALL_DATA = False             # Don't reject stocks with partial data
MIN_PRICE_HISTORY_DAYS = 30          # Minimum 30 days (was 180)
ACCEPT_SINGLE_SOURCE = True          # Accept data from a single source
USE_FALLBACK_SOURCES = True          # Try Finviz/APIs if Yahoo fails

# Cross-validation thresholds
PRICE_VARIANCE_TOLERANCE = 2.0       # Max 2% variance between sources
FUNDAMENTAL_VARIANCE_TOLERANCE = 10.0  # Max 10% variance for fundamentals
MIN_CONFIDENCE_SCORE = 50            # Minimum overall confidence to include (0-100)

# Data quality requirements
MIN_SOURCES_FOR_PRICE = 1            # Minimum sources required for price validation
MIN_SOURCES_FOR_FUNDAMENTALS = 1     # Minimum sources for fundamental validation

# Alpha Vantage rate limit management (25 calls/day free tier)
ALPHA_VANTAGE_MAX_CALLS = 5          # Limit API calls to avoid hitting daily limit
ALPHA_VANTAGE_VALIDATE_TOP_N = 5     # Only validate top N stocks with Alpha Vantage

# Confidence score weights (used in ConfidenceScorer)
CONFIDENCE_WEIGHTS = {
    'price_accuracy': 0.35,          # 35% weight on price cross-validation
    'fundamental_accuracy': 0.40,    # 40% weight on fundamental cross-validation
    'data_completeness': 0.25        # 25% weight on data field completeness
}

# ============================================================
# PERFORMANCE SETTINGS
# ============================================================

# Number of stocks to process in parallel (faster)
# Set lower if you have slower internet or limited resources
MAX_WORKERS = 10

# Delay between API calls (seconds)
# Helps avoid rate limiting
API_DELAY = 0.1

# Cache data for this many hours
# Reduces redundant API calls if you run multiple times per day
CACHE_HOURS = 1

# ============================================================
# ALERT THRESHOLDS
# ============================================================

# Minimum score to be included in final report
MIN_SCORE_FOR_REPORT = 25  # 🚀 LOWERED to 25 to capture more B-Z stocks (was 40, originally 50)

# LOW-PRICE STOCK REPORT - More aggressive thresholds
LOW_PRICE_THRESHOLD = 50               # Under $50 (was $20) - captures more small-caps
LOW_PRICE_MIN_SCORE = 25               # Score 25+ (was 40) - very permissive
LOW_PRICE_MIN_MARKET_CAP = 1           # $1M minimum (vs $10M for main)
LOW_PRICE_MIN_VOLUME = 5000            # 5k shares/day (vs 10k for main)
LOW_PRICE_ALLOW_NEGATIVE_MOMENTUM = True  # Ignore momentum filters

# Score thresholds for ratings
EXCELLENT_THRESHOLD = 80    # Excellent opportunity
GOOD_THRESHOLD = 70         # Good opportunity
FAIR_THRESHOLD = 60         # Fair opportunity

# ============================================================
# ADVANCED SETTINGS
# ============================================================

# Enable debug mode (more verbose output)
DEBUG_MODE = False

# Save detailed logs
SAVE_LOGS = True
LOG_DIR = "logs"

# Test mode (scan only first N stocks)
TEST_MODE = False  # 🚀 FULL PRODUCTION SCAN - All 2,649 stocks!
TEST_STOCK_COUNT = 20  # Not used when TEST_MODE = False

# ============================================================
# RISK WARNINGS
# ============================================================

DISCLAIMER = """
DISCLAIMER: This tool is for educational and research purposes only.
Stock predictions are estimates based on historical data and technical indicators.
Past performance does not guarantee future results.
Always do your own research before making investment decisions.
Consult with a qualified financial advisor.
You are responsible for your own investment decisions.
"""
