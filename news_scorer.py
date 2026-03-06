"""
News & Macro Scoring Module
═══════════════════════════════════════════════════════════════════════════════

Tracks how macro news and market events affect stock performance over time.
Creates a separate "News Score" that complements the ML signal score.

FEATURES:
1. Captures macro news events (Fed, economic data, geopolitical)
2. Tracks market/sector impact over 1d, 3d, 7d
3. Learns which news categories help which sectors
4. Generates News Score (0-100) for current environment

DOES NOT MODIFY existing ML code - adds a parallel scoring system.
"""

import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import json
import re
import requests
from bs4 import BeautifulSoup
import yfinance as yf
import threading

# ═══════════════════════════════════════════════════════════════════════════════
# NEWS CATEGORIES
# ═══════════════════════════════════════════════════════════════════════════════

NEWS_CATEGORIES = {
    # Federal Reserve / Interest Rates
    'fed_hawkish': {
        'keywords': ['rate hike', 'hawkish', 'tightening', 'inflation fight', 'higher for longer',
                     'fed raises', 'rate increase', 'quantitative tightening'],
        'expected_impact': 'negative',
        'affected_sectors': ['tech', 'growth', 'real_estate', 'utilities']
    },
    'fed_dovish': {
        'keywords': ['rate cut', 'dovish', 'pivot', 'pause', 'easing', 'fed lowers',
                     'rate decrease', 'quantitative easing', 'soft landing'],
        'expected_impact': 'positive',
        'affected_sectors': ['tech', 'growth', 'real_estate', 'utilities']
    },
    
    # Economic Data
    'jobs_strong': {
        'keywords': ['jobs beat', 'payrolls surge', 'unemployment falls', 'hiring accelerates',
                     'labor market strong', 'jobs added'],
        'expected_impact': 'mixed',  # Good for economy, bad for rate cuts
        'affected_sectors': ['consumer', 'financials']
    },
    'jobs_weak': {
        'keywords': ['jobs miss', 'payrolls disappoint', 'unemployment rises', 'layoffs',
                     'hiring slows', 'job cuts'],
        'expected_impact': 'mixed',  # Bad for economy, good for rate cuts
        'affected_sectors': ['consumer', 'financials']
    },
    'inflation_hot': {
        'keywords': ['cpi beats', 'inflation rises', 'prices surge', 'inflation hot',
                     'pce higher', 'core inflation up'],
        'expected_impact': 'negative',
        'affected_sectors': ['all']
    },
    'inflation_cool': {
        'keywords': ['cpi miss', 'inflation falls', 'prices drop', 'inflation cools',
                     'pce lower', 'disinflation'],
        'expected_impact': 'positive',
        'affected_sectors': ['all']
    },
    
    # Geopolitical
    'geopolitical_risk': {
        'keywords': ['war', 'invasion', 'conflict', 'sanctions', 'tariffs', 'trade war',
                     'military', 'attack', 'missile', 'escalation', 'tensions'],
        'expected_impact': 'negative',
        'affected_sectors': ['defense', 'energy', 'travel']
    },
    'geopolitical_calm': {
        'keywords': ['peace talks', 'ceasefire', 'de-escalation', 'trade deal',
                     'negotiations', 'agreement'],
        'expected_impact': 'positive',
        'affected_sectors': ['travel', 'international']
    },
    
    # Market Sentiment
    'risk_on': {
        'keywords': ['rally', 'rallies', 'bull market', 'record high', 'risk appetite', 'optimism',
                     'vix plunges', 'fear drops', 'dow climbs', 'stocks rise', 'stocks jump', 
                     'stocks surge', 's&p gains', 'nasdaq gains', 'market climbs', 'stocks up'],
        'expected_impact': 'positive',
        'affected_sectors': ['growth', 'tech', 'small_cap']
    },
    'risk_off': {
        'keywords': ['sell-off', 'selloff', 'crash', 'bear market', 'correction', 'fear',
                     'vix spikes', 'panic', 'flight to safety', 'stocks fall', 'stocks drop',
                     'stocks tumble', 'dow falls', 'nasdaq drops', 'market tumbles', 'stocks plunge'],
        'expected_impact': 'negative',
        'affected_sectors': ['growth', 'tech', 'small_cap']
    },
    
    # Sector-Specific
    'tech_positive': {
        'keywords': ['ai breakthrough', 'ai boom', 'ai rally', 'chip shortage eases', 'tech rally', 'cloud growth',
                     'semiconductor surge', 'nvidia beats', 'nvidia rises', 'nvidia soars', 'tech stocks rise',
                     'tech gains', 'record high', 'all-time high', 'guidance beats', 'beats expectations'],
        'expected_impact': 'positive',
        'affected_sectors': ['tech', 'semiconductors']
    },
    'tech_negative': {
        'keywords': ['tech selloff', 'tech sell-off', 'chip shortage', 'tech layoffs', 'antitrust',
                     'regulation', 'data breach', 'nvidia drops', 'nvidia falls', 'tech stocks fall',
                     'tech tumbles', 'misses expectations', 'guidance cuts'],
        'expected_impact': 'negative',
        'affected_sectors': ['tech', 'semiconductors']
    },
    'biotech_positive': {
        'keywords': ['fda approves', 'drug approval', 'trial success', 'breakthrough therapy',
                     'biotech rally'],
        'expected_impact': 'positive',
        'affected_sectors': ['biotech', 'healthcare']
    },
    'biotech_negative': {
        'keywords': ['fda rejects', 'trial failure', 'safety concerns', 'drug recall'],
        'expected_impact': 'negative',
        'affected_sectors': ['biotech', 'healthcare']
    },
    'energy_positive': {
        'keywords': ['oil surge', 'opec cuts', 'energy rally', 'natural gas spike'],
        'expected_impact': 'positive',
        'affected_sectors': ['energy', 'oil_gas']
    },
    'energy_negative': {
        'keywords': ['oil crash', 'opec increase', 'energy selloff', 'oversupply'],
        'expected_impact': 'negative',
        'affected_sectors': ['energy', 'oil_gas']
    }
}

# Sector mapping for stocks
SECTOR_KEYWORDS = {
    'tech': ['technology', 'software', 'cloud', 'saas', 'internet'],
    'semiconductors': ['semiconductor', 'chip', 'nvidia', 'amd', 'intel'],
    'biotech': ['biotech', 'pharmaceutical', 'drug', 'therapeutic'],
    'healthcare': ['healthcare', 'medical', 'hospital'],
    'energy': ['energy', 'oil', 'gas', 'petroleum'],
    'financials': ['bank', 'financial', 'insurance'],
    'consumer': ['retail', 'consumer', 'restaurant', 'apparel'],
    'real_estate': ['reit', 'real estate', 'property'],
    'defense': ['defense', 'aerospace', 'military'],
    'utilities': ['utility', 'electric', 'power'],
    'growth': ['growth', 'high-growth', 'innovation'],
    'small_cap': ['small-cap', 'micro-cap'],
}

# ═══════════════════════════════════════════════════════════════════════════════
# MACRO PATTERN TAGS - Entity + Action Detection for ML
# ═══════════════════════════════════════════════════════════════════════════════
# Format: 'tag_name': { entities: [...], actions: [...] }
# Match = any entity + any action in same headline

MACRO_PATTERN_TAGS = {
    # Fed / Monetary Policy
    'fed_hawkish': {
        'entities': ['fed', 'federal reserve', 'powell', 'fomc', 'central bank'],
        'actions': ['hawkish', 'hawk', 'tighten', 'restrict', 'higher for longer', 'vigilant', 'committed to 2%']
    },
    'fed_dovish': {
        'entities': ['fed', 'federal reserve', 'powell', 'fomc', 'central bank'],
        'actions': ['dovish', 'dove', 'pivot', 'pause', 'patient', 'accommodate', 'soft landing']
    },
    'rate_hike_signal': {
        'entities': ['rate', 'rates', 'fed', 'fomc', 'interest'],
        'actions': ['hike', 'raise', 'increase', 'higher', 'up 25', 'up 50', 'up 75']
    },
    'rate_cut_signal': {
        'entities': ['rate', 'rates', 'fed', 'fomc', 'interest'],
        'actions': ['cut', 'lower', 'decrease', 'reduce', 'down 25', 'down 50']
    },
    'qt_tightening': {
        'entities': ['fed', 'balance sheet', 'treasury', 'qt'],
        'actions': ['tightening', 'runoff', 'shrink', 'reduce holdings', 'unwind']
    },
    'qe_expansion': {
        'entities': ['fed', 'balance sheet', 'treasury', 'qe'],
        'actions': ['easing', 'expand', 'buy bonds', 'inject', 'stimulus']
    },
    
    # Inflation
    'inflation_hot': {
        'entities': ['inflation', 'cpi', 'pce', 'prices', 'consumer price'],
        'actions': ['hot', 'surge', 'spike', 'rise', 'jump', 'accelerate', 'above', 'beats', 'higher than']
    },
    'inflation_cool': {
        'entities': ['inflation', 'cpi', 'pce', 'prices', 'consumer price'],
        'actions': ['cool', 'fall', 'drop', 'ease', 'slow', 'below', 'misses', 'lower than', 'disinflation']
    },
    'cpi_above_expect': {
        'entities': ['cpi', 'consumer price index'],
        'actions': ['beats', 'above', 'exceeds', 'higher', 'hotter']
    },
    'cpi_below_expect': {
        'entities': ['cpi', 'consumer price index'],
        'actions': ['misses', 'below', 'under', 'lower', 'cooler']
    },
    
    # Geopolitical
    'russia_escalate': {
        'entities': ['russia', 'putin', 'moscow', 'kremlin', 'ukraine'],
        'actions': ['attack', 'strike', 'escalate', 'invade', 'bomb', 'missile', 'nuclear', 'threat', 'advance']
    },
    'russia_deescalate': {
        'entities': ['russia', 'putin', 'moscow', 'kremlin', 'ukraine'],
        'actions': ['ceasefire', 'talks', 'negotiate', 'withdraw', 'peace', 'de-escalate', 'truce']
    },
    'china_tariff_impose': {
        'entities': ['china', 'beijing', 'chinese'],
        'actions': ['tariff', 'sanction', 'restrict', 'ban', 'retaliate', 'trade war']
    },
    'china_tariff_ease': {
        'entities': ['china', 'beijing', 'chinese'],
        'actions': ['trade deal', 'lift tariff', 'ease', 'agreement', 'cooperat']
    },
    'mideast_conflict': {
        'entities': ['israel', 'iran', 'gaza', 'hamas', 'hezbollah', 'middle east', 'saudi'],
        'actions': ['attack', 'strike', 'bomb', 'missile', 'escalate', 'conflict', 'war', 'retaliate']
    },
    'sanctions_new': {
        'entities': ['sanction', 'sanctions'],
        'actions': ['impose', 'new', 'expand', 'target', 'hit', 'restrict']
    },
    
    # Oil/Energy
    'oil_supply_cut': {
        'entities': ['oil', 'crude', 'petroleum', 'brent', 'wti'],
        'actions': ['cut', 'reduce', 'supply drop', 'shortage', 'production cut']
    },
    'oil_supply_increase': {
        'entities': ['oil', 'crude', 'petroleum', 'brent', 'wti'],
        'actions': ['increase', 'boost', 'surge', 'oversupply', 'production up']
    },
    'opec_cut': {
        'entities': ['opec', 'opec+', 'saudi arabia', 'saudi'],
        'actions': ['cut', 'reduce', 'lower output', 'production cut']
    },
    'opec_increase': {
        'entities': ['opec', 'opec+', 'saudi arabia', 'saudi'],
        'actions': ['increase', 'boost', 'raise output', 'production up']
    },
    
    # Economy
    'recession_fear': {
        'entities': ['recession', 'economy', 'economic'],
        'actions': ['fear', 'risk', 'warning', 'concern', 'looming', 'imminent', 'inevitable']
    },
    'recession_ease': {
        'entities': ['recession', 'economy', 'economic'],
        'actions': ['avoid', 'unlikely', 'soft landing', 'resilient', 'strong']
    },
    'gdp_beat': {
        'entities': ['gdp', 'economic growth', 'economy'],
        'actions': ['beats', 'above', 'exceeds', 'stronger', 'surge', 'expand']
    },
    'gdp_miss': {
        'entities': ['gdp', 'economic growth', 'economy'],
        'actions': ['misses', 'below', 'disappoints', 'weaker', 'contract', 'shrink']
    },
    'jobs_strong': {
        'entities': ['jobs', 'payroll', 'employment', 'labor', 'hiring', 'nonfarm'],
        'actions': ['beat', 'surge', 'strong', 'add', 'grow', 'robust', 'exceed']
    },
    'jobs_weak': {
        'entities': ['jobs', 'payroll', 'employment', 'labor', 'hiring', 'nonfarm'],
        'actions': ['miss', 'weak', 'disappoint', 'slow', 'fall', 'drop', 'layoff']
    },
    'unemployment_rise': {
        'entities': ['unemployment', 'jobless'],
        'actions': ['rise', 'increase', 'jump', 'spike', 'climb', 'higher']
    },
    'unemployment_fall': {
        'entities': ['unemployment', 'jobless'],
        'actions': ['fall', 'drop', 'decline', 'lower', 'decrease']
    },
    
    # Financial System
    'bank_crisis': {
        'entities': ['bank', 'banks', 'banking', 'svb', 'regional bank', 'credit suisse'],
        'actions': ['crisis', 'collapse', 'fail', 'run', 'panic', 'bailout', 'fdic']
    },
    'bank_stable': {
        'entities': ['bank', 'banks', 'banking', 'financial system'],
        'actions': ['stable', 'sound', 'healthy', 'strong', 'recover']
    },
    'yield_spike': {
        'entities': ['yield', 'yields', '10-year', '10 year', 'treasury', 'bond'],
        'actions': ['spike', 'surge', 'jump', 'rise', 'climb', 'soar', 'hit high']
    },
    'yield_drop': {
        'entities': ['yield', 'yields', '10-year', '10 year', 'treasury', 'bond'],
        'actions': ['drop', 'fall', 'decline', 'plunge', 'retreat', 'sink']
    },
    'credit_tighten': {
        'entities': ['credit', 'lending', 'loan'],
        'actions': ['tighten', 'restrict', 'crunch', 'freeze', 'standard']
    },
    'credit_ease': {
        'entities': ['credit', 'lending', 'loan'],
        'actions': ['ease', 'loosen', 'expand', 'available']
    },
    
    # Market Sentiment
    'risk_on': {
        'entities': ['stock', 'stocks', 'market', 's&p', 'dow', 'nasdaq', 'equities'],
        'actions': ['rally', 'surge', 'jump', 'soar', 'climb', 'gain', 'record', 'bull']
    },
    'risk_off': {
        'entities': ['stock', 'stocks', 'market', 's&p', 'dow', 'nasdaq', 'equities'],
        'actions': ['sell', 'selloff', 'crash', 'tumble', 'plunge', 'drop', 'fall', 'bear', 'correction']
    },
    'volatility_spike': {
        'entities': ['vix', 'volatility', 'fear index', 'cboe'],
        'actions': ['spike', 'surge', 'jump', 'soar', 'elevated', 'high']
    },
    
    # Black Swan / Crisis
    'disaster_major': {
        'entities': ['earthquake', 'tsunami', 'hurricane', 'flood', 'disaster', 'catastrophe'],
        'actions': ['devastate', 'destroy', 'kill', 'death', 'massive', 'unprecedented', 'million']
    },
    'pandemic_outbreak': {
        'entities': ['pandemic', 'virus', 'outbreak', 'covid', 'who', 'disease'],
        'actions': ['spread', 'outbreak', 'surge', 'emergency', 'lockdown', 'variant']
    },
    'terror_attack': {
        'entities': ['terror', 'terrorist', 'attack', 'bombing'],
        'actions': ['attack', 'bomb', 'kill', 'strike', 'threat']
    },
    'supply_chain_disrupt': {
        'entities': ['supply chain', 'shipping', 'port', 'container', 'logistics'],
        'actions': ['disrupt', 'delay', 'shortage', 'backlog', 'crisis', 'stuck']
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# DUAL GATE FILTER - Relevance Detection
# ═══════════════════════════════════════════════════════════════════════════════
# Gate A: Contains financial/market keywords
# Gate B: Contains crisis term + scale/major location indicator
# Must pass at least one gate to be considered relevant

GATE_A_FINANCIAL_KEYWORDS = [
    # Entities
    'fed', 'fomc', 'powell', 'central bank', 'treasury',
    # Economic
    'rate', 'inflation', 'cpi', 'gdp', 'jobs', 'payroll', 'unemployment', 'recession',
    # Market
    'stock', 'market', 'dow', 's&p', 'nasdaq', 'bond', 'yield', 'equity', 'futures',
    # Trade
    'tariff', 'trade', 'sanction', 'export', 'import',
    # Commodities
    'oil', 'crude', 'opec', 'gold', 'commodity',
    # Currency
    'dollar', 'euro', 'yen', 'currency', 'forex',
    # Banking
    'bank', 'credit', 'lending', 'default',
    # Geopolitical with market impact
    'russia', 'china', 'ukraine', 'mideast', 'iran', 'israel'
]

GATE_B_CRISIS_TERMS = [
    'earthquake', 'tsunami', 'hurricane', 'flood', 'wildfire', 'disaster',
    'pandemic', 'outbreak', 'virus', 'epidemic',
    'terror', 'attack', 'bomb', 'war', 'invasion',
    'crash', 'collapse', 'crisis', 'emergency'
]

GATE_B_SCALE_INDICATORS = [
    # Numbers
    'million', 'billion', 'trillion', 'thousand',
    # Scale words
    'massive', 'unprecedented', 'historic', 'catastrophic', 'devastating',
    'major', 'severe', 'extreme', 'record',
    # Major locations (market-relevant)
    'china', 'japan', 'europe', 'germany', 'uk', 'united states', 'us', 'global',
    'new york', 'washington', 'beijing', 'tokyo', 'london', 'frankfurt'
]


def passes_dual_gate(headline):
    """
    Check if headline passes the dual gate relevance filter.
    Returns: (passes: bool, gate: str or None)
    """
    headline_lower = headline.lower()
    
    # Gate A: Financial keywords
    for keyword in GATE_A_FINANCIAL_KEYWORDS:
        if keyword in headline_lower:
            return True, 'gate_a_financial'
    
    # Gate B: Crisis + Scale
    has_crisis = any(term in headline_lower for term in GATE_B_CRISIS_TERMS)
    has_scale = any(ind in headline_lower for ind in GATE_B_SCALE_INDICATORS)
    
    if has_crisis and has_scale:
        return True, 'gate_b_crisis_scale'
    
    return False, None


def match_patterns(headline):
    """
    Match headline against Entity+Action patterns.
    Returns: list of matched tag names
    """
    headline_lower = headline.lower()
    matched_tags = []
    
    for tag_name, patterns in MACRO_PATTERN_TAGS.items():
        entities = patterns['entities']
        actions = patterns['actions']
        
        # Check if any entity is present
        has_entity = any(entity in headline_lower for entity in entities)
        if not has_entity:
            continue
            
        # Check if any action is present
        has_action = any(action in headline_lower for action in actions)
        if has_action:
            matched_tags.append(tag_name)
    
    return matched_tags


class MacroNewsScorer:
    """
    Tracks macro news events and their impact on stocks/sectors.
    Provides a News Score (0-100) for each stock based on current macro environment.
    """
    
    def __init__(self):
        self.db_path = Path(__file__).parent / 'ml_insights.db'
        self.news_cache = {}
        self.sector_impacts = {}
        self.current_environment = {}
        
        self.init_database()
        self.load_learned_impacts()
    
    def init_database(self):
        """Create news-related tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Table: news_events - individual news events captured
        c.execute('''
            CREATE TABLE IF NOT EXISTS news_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                category TEXT,
                headline TEXT,
                source TEXT,
                sentiment_score REAL,
                spy_return_1d REAL,
                spy_return_3d REAL,
                spy_return_7d REAL,
                captured_at TEXT
            )
        ''')
        
        # Table: news_category_performance - learned impact by category
        c.execute('''
            CREATE TABLE IF NOT EXISTS news_category_performance (
                category TEXT PRIMARY KEY,
                times_seen INTEGER DEFAULT 0,
                avg_spy_impact_1d REAL,
                avg_spy_impact_3d REAL,
                avg_spy_impact_7d REAL,
                win_rate_long REAL,
                last_updated TEXT
            )
        ''')
        
        # Table: sector_news_correlation - how sectors respond to news
        c.execute('''
            CREATE TABLE IF NOT EXISTS sector_news_correlation (
                sector TEXT,
                news_category TEXT,
                times_seen INTEGER DEFAULT 0,
                avg_sector_return_1d REAL,
                avg_sector_return_3d REAL,
                avg_sector_return_7d REAL,
                correlation_score REAL,
                last_updated TEXT,
                PRIMARY KEY (sector, news_category)
            )
        ''')
        
        # Table: current_macro_state - current macro environment snapshot
        c.execute('''
            CREATE TABLE IF NOT EXISTS current_macro_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                overall_sentiment TEXT,
                fed_stance TEXT,
                economic_outlook TEXT,
                risk_appetite TEXT,
                last_updated TEXT,
                active_events TEXT
            )
        ''')
        
        # Table: stock_news_events - company-specific news tracked
        c.execute('''
            CREATE TABLE IF NOT EXISTS stock_news_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT,
                news_date TEXT,
                headline TEXT,
                summary TEXT,
                source TEXT,
                sentiment TEXT,
                price_at_news REAL,
                price_1d REAL,
                price_3d REAL,
                price_7d REAL,
                return_1d REAL,
                return_3d REAL,
                return_7d REAL,
                captured_at TEXT,
                UNIQUE(ticker, headline, news_date)
            )
        ''')
        
        # Table: stock_news_performance - learned news impact per stock
        c.execute('''
            CREATE TABLE IF NOT EXISTS stock_news_performance (
                ticker TEXT PRIMARY KEY,
                news_count INTEGER DEFAULT 0,
                avg_return_1d REAL,
                avg_return_3d REAL,
                avg_return_7d REAL,
                positive_news_win_rate REAL,
                negative_news_win_rate REAL,
                last_updated TEXT
            )
        ''')
        
        # ═══════════════════════════════════════════════════════════════════════════
        # MACRO SIGNALS TABLE - Binary Tags for ML
        # ═══════════════════════════════════════════════════════════════════════════
        # Each row = one scan capture moment
        # Binary columns (0/1) indicate which patterns were active
        # ML learns correlations from outcomes, not hardcoded scores
        c.execute('''
            CREATE TABLE IF NOT EXISTS macro_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                captured_at TEXT,
                scan_id TEXT,
                
                -- Fed/Monetary Policy
                fed_hawkish INTEGER DEFAULT 0,
                fed_dovish INTEGER DEFAULT 0,
                rate_hike_signal INTEGER DEFAULT 0,
                rate_cut_signal INTEGER DEFAULT 0,
                qt_tightening INTEGER DEFAULT 0,
                qe_expansion INTEGER DEFAULT 0,
                
                -- Inflation
                inflation_hot INTEGER DEFAULT 0,
                inflation_cool INTEGER DEFAULT 0,
                cpi_above_expect INTEGER DEFAULT 0,
                cpi_below_expect INTEGER DEFAULT 0,
                
                -- Geopolitical
                russia_escalate INTEGER DEFAULT 0,
                russia_deescalate INTEGER DEFAULT 0,
                china_tariff_impose INTEGER DEFAULT 0,
                china_tariff_ease INTEGER DEFAULT 0,
                mideast_conflict INTEGER DEFAULT 0,
                sanctions_new INTEGER DEFAULT 0,
                
                -- Oil/Energy
                oil_supply_cut INTEGER DEFAULT 0,
                oil_supply_increase INTEGER DEFAULT 0,
                opec_cut INTEGER DEFAULT 0,
                opec_increase INTEGER DEFAULT 0,
                
                -- Economy
                recession_fear INTEGER DEFAULT 0,
                recession_ease INTEGER DEFAULT 0,
                gdp_beat INTEGER DEFAULT 0,
                gdp_miss INTEGER DEFAULT 0,
                jobs_strong INTEGER DEFAULT 0,
                jobs_weak INTEGER DEFAULT 0,
                unemployment_rise INTEGER DEFAULT 0,
                unemployment_fall INTEGER DEFAULT 0,
                
                -- Financial System
                bank_crisis INTEGER DEFAULT 0,
                bank_stable INTEGER DEFAULT 0,
                yield_spike INTEGER DEFAULT 0,
                yield_drop INTEGER DEFAULT 0,
                credit_tighten INTEGER DEFAULT 0,
                credit_ease INTEGER DEFAULT 0,
                
                -- Market Sentiment
                risk_on INTEGER DEFAULT 0,
                risk_off INTEGER DEFAULT 0,
                volatility_spike INTEGER DEFAULT 0,
                
                -- Black Swan / Crisis
                disaster_major INTEGER DEFAULT 0,
                pandemic_outbreak INTEGER DEFAULT 0,
                terror_attack INTEGER DEFAULT 0,
                supply_chain_disrupt INTEGER DEFAULT 0,
                
                -- Metadata
                raw_headlines TEXT,
                untagged_count INTEGER DEFAULT 0
            )
        ''')
        
        # Table: macro_news_snapshots - Human-readable for GUI display
        c.execute('''
            CREATE TABLE IF NOT EXISTS macro_news_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                captured_at TEXT,
                scan_id TEXT,
                active_tags TEXT,
                summary TEXT,
                raw_headlines TEXT,
                untagged_headlines TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ News tables initialized")
    
    def load_learned_impacts(self):
        """Load previously learned news category impacts"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            # Load category performance
            c.execute('SELECT * FROM news_category_performance WHERE times_seen >= 3')
            for row in c.fetchall():
                self.sector_impacts[row['category']] = {
                    'avg_impact_1d': row['avg_spy_impact_1d'],
                    'avg_impact_3d': row['avg_spy_impact_3d'],
                    'avg_impact_7d': row['avg_spy_impact_7d'],
                    'win_rate_long': row['win_rate_long'],
                    'times_seen': row['times_seen']
                }
            
            conn.close()
        except Exception as e:
            print(f"MacroNewsScorer: Could not load impacts: {e}")
    
    def fetch_market_news(self):
        """Fetch current market news from financial sources"""
        headlines = []
        
        # Try Yahoo Finance
        try:
            url = "https://finance.yahoo.com/news"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=5)
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            for item in soup.find_all('h3', limit=20):
                text = item.get_text().strip()
                if len(text) > 20:
                    headlines.append({'headline': text, 'source': 'yahoo'})
        except Exception as e:
            print(f"Could not fetch Yahoo news: {e}")
        
        # Try MarketWatch
        try:
            url = "https://www.marketwatch.com/latest-news"
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get(url, headers=headers, timeout=5)
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            for item in soup.find_all(['h3', 'a'], class_=['article__headline', 'link'], limit=20):
                text = item.get_text().strip()
                if len(text) > 20:
                    headlines.append({'headline': text, 'source': 'marketwatch'})
        except Exception as e:
            print(f"Could not fetch MarketWatch news: {e}")
        
        return headlines
    
    def fetch_finnhub_news(self, api_key=None):
        """
        Fetch market news from Finnhub API (FREE tier).
        Returns structured headlines with source, datetime, id.
        Rate limit: 30 calls/sec on free tier.
        """
        headlines = []
        
        # Try to load API key from config if not provided
        if api_key is None:
            try:
                config_path = Path(__file__).parent / 'finnhub_config.json'
                if config_path.exists():
                    with open(config_path) as f:
                        config = json.load(f)
                        api_key = config.get('api_key')
            except Exception:
                pass
        
        if not api_key:
            print("⚠️ Finnhub API key not configured. Falling back to scraping.")
            return self.fetch_market_news()  # fallback to scraping
        
        try:
            url = f"https://finnhub.io/api/v1/news?category=general&token={api_key}"
            resp = requests.get(url, timeout=10)
            
            if resp.status_code == 200:
                data = resp.json()
                for item in data:
                    headlines.append({
                        'headline': item.get('headline', ''),
                        'source': item.get('source', 'finnhub'),
                        'datetime': item.get('datetime', 0),
                        'id': item.get('id', 0),
                        'summary': item.get('summary', ''),
                        'url': item.get('url', '')
                    })
                print(f"✅ Fetched {len(headlines)} headlines from Finnhub")
            else:
                print(f"⚠️ Finnhub API error: {resp.status_code}")
                return self.fetch_market_news()  # fallback
                
        except Exception as e:
            print(f"⚠️ Finnhub fetch failed: {e}")
            return self.fetch_market_news()  # fallback
        
        return headlines
    
    def capture_macro_signals(self, scan_id=None, use_finnhub=True, api_key=None):
        """
        Capture current macro news environment and store as binary signals for ML.
        
        Flow:
        1. Fetch headlines (Finnhub or scraping)
        2. Apply dual gate filter (ignore irrelevant)
        3. Match patterns (Entity + Action)
        4. Store binary flags in macro_signals table
        5. Store human-readable in macro_news_snapshots table
        
        Returns: dict with active_tags, ignored_count, untagged_count
        """
        # Fetch headlines
        if use_finnhub:
            headlines = self.fetch_finnhub_news(api_key)
        else:
            headlines = self.fetch_market_news()
        
        if not headlines:
            print("⚠️ No headlines fetched")
            return {'active_tags': [], 'ignored_count': 0, 'untagged_count': 0}
        
        # Process headlines through gates and pattern matcher
        all_tags = set()
        relevant_headlines = []
        ignored_headlines = []
        untagged_headlines = []
        
        for item in headlines:
            headline = item.get('headline', '') if isinstance(item, dict) else item
            if not headline:
                continue
            
            # Apply dual gate filter
            passes, gate = passes_dual_gate(headline)
            
            if not passes:
                ignored_headlines.append(headline)
                continue
            
            relevant_headlines.append(headline)
            
            # Match patterns
            tags = match_patterns(headline)
            
            if tags:
                all_tags.update(tags)
            else:
                # Passed gate but no pattern match - queue for review
                untagged_headlines.append(headline)
        
        # Build binary flags dict
        active_tags = list(all_tags)
        tag_flags = {tag: 1 for tag in active_tags}
        
        # Store in database
        self._save_macro_signals(
            scan_id=scan_id,
            tag_flags=tag_flags,
            raw_headlines=relevant_headlines,
            untagged_count=len(untagged_headlines),
            untagged_headlines=untagged_headlines,
            active_tags=active_tags
        )
        
        print(f"📊 Macro signals captured: {len(active_tags)} tags, {len(ignored_headlines)} ignored, {len(untagged_headlines)} untagged")
        
        return {
            'active_tags': active_tags,
            'ignored_count': len(ignored_headlines),
            'untagged_count': len(untagged_headlines),
            'untagged_headlines': untagged_headlines[:10]  # First 10 for review
        }
    
    def _save_macro_signals(self, scan_id, tag_flags, raw_headlines, untagged_count, untagged_headlines, active_tags):
        """Save macro signals to both ML table and human-readable table"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        now = datetime.now().isoformat()
        
        # Get all binary tag columns from MACRO_PATTERN_TAGS
        all_tag_names = list(MACRO_PATTERN_TAGS.keys())
        
        # Build INSERT for macro_signals (binary ML table)
        columns = ['captured_at', 'scan_id', 'raw_headlines', 'untagged_count'] + all_tag_names
        values = [now, scan_id, json.dumps(raw_headlines[:50]), untagged_count]
        values += [tag_flags.get(tag, 0) for tag in all_tag_names]
        
        placeholders = ', '.join(['?' for _ in columns])
        column_names = ', '.join(columns)
        
        c.execute(f'''
            INSERT INTO macro_signals ({column_names})
            VALUES ({placeholders})
        ''', values)
        
        # Save to macro_news_snapshots (human-readable for GUI)
        c.execute('''
            INSERT INTO macro_news_snapshots (captured_at, scan_id, active_tags, summary, raw_headlines, untagged_headlines)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            now,
            scan_id,
            json.dumps(active_tags),
            f"{len(active_tags)} active macro signals",
            json.dumps(raw_headlines[:20]),
            json.dumps(untagged_headlines[:10])
        ))
        
        conn.commit()
        conn.close()
    
    def get_current_macro_tags(self, max_age_hours=24):
        """
        Get the most recent macro signals for display/use.
        Returns dict of active tags.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(hours=max_age_hours)).isoformat()
        
        c.execute('''
            SELECT * FROM macro_signals 
            WHERE captured_at > ?
            ORDER BY captured_at DESC
            LIMIT 1
        ''', (cutoff,))
        
        row = c.fetchone()
        conn.close()
        
        if not row:
            return {}
        
        # Extract active tags (value = 1)
        active_tags = {}
        all_tag_names = list(MACRO_PATTERN_TAGS.keys())
        
        for tag in all_tag_names:
            if row[tag] == 1:
                active_tags[tag] = 1
        
        return active_tags
    
    def categorize_headline(self, headline):
        """Categorize a headline into our news categories using word boundary matching"""
        headline_lower = headline.lower()
        matches = []
        
        for category, config in NEWS_CATEGORIES.items():
            for keyword in config['keywords']:
                # Use word boundary regex to prevent false positives like 'war' in 'Warren'
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, headline_lower):
                    matches.append({
                        'category': category,
                        'expected_impact': config['expected_impact'],
                        'affected_sectors': config['affected_sectors']
                    })
                    break
        
        return matches
    
    def capture_news_event(self, headline, category, source='unknown'):
        """Record a news event for later analysis (with deduplication)"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        today = datetime.now().strftime('%Y-%m-%d')
        now = datetime.now().isoformat()
        
        # Check for duplicate - same headline and category on same day
        c.execute('''
            SELECT COUNT(*) FROM news_events 
            WHERE date = ? AND headline = ? AND category = ?
        ''', (today, headline[:500], category))
        if c.fetchone()[0] > 0:
            conn.close()
            return  # Skip duplicate
        
        # Get sentiment score
        expected = NEWS_CATEGORIES.get(category, {}).get('expected_impact', 'neutral')
        sentiment = 1 if expected == 'positive' else (-1 if expected == 'negative' else 0)
        
        c.execute('''
            INSERT INTO news_events (date, category, headline, source, sentiment_score, captured_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (today, category, headline[:500], source, sentiment, now))
        
        conn.commit()
        conn.close()
    
    def update_news_impacts(self):
        """Update news category performance with actual market returns"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Get events from past 30 days that don't have returns yet
        cutoff = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        c.execute('''
            SELECT * FROM news_events 
            WHERE date >= ? AND spy_return_7d IS NULL
            ORDER BY date
        ''', (cutoff,))
        
        events = c.fetchall()
        spy = yf.Ticker('SPY')
        
        for event in events:
            event_date = datetime.strptime(event['date'], '%Y-%m-%d')
            
            # Need at least 7 days of data
            if datetime.now() - event_date < timedelta(days=8):
                continue
            
            try:
                # Get SPY returns after the event
                end_date = event_date + timedelta(days=10)
                hist = spy.history(start=event_date, end=end_date)
                
                if len(hist) >= 7:
                    start_price = hist['Close'].iloc[0]
                    
                    return_1d = ((hist['Close'].iloc[1] / start_price) - 1) * 100 if len(hist) > 1 else None
                    return_3d = ((hist['Close'].iloc[3] / start_price) - 1) * 100 if len(hist) > 3 else None
                    return_7d = ((hist['Close'].iloc[6] / start_price) - 1) * 100 if len(hist) > 6 else None
                    
                    # Update the event
                    c.execute('''
                        UPDATE news_events 
                        SET spy_return_1d = ?, spy_return_3d = ?, spy_return_7d = ?
                        WHERE id = ?
                    ''', (return_1d, return_3d, return_7d, event['id']))
                    
            except Exception as e:
                print(f"Could not update returns for event {event['id']}: {e}")
        
        conn.commit()
        
        # Now recalculate category performance
        self._recalculate_category_performance(conn)
        
        conn.close()
    
    def _recalculate_category_performance(self, conn):
        """Recalculate performance stats for each news category"""
        c = conn.cursor()
        
        c.execute('''
            SELECT category,
                   COUNT(*) as times_seen,
                   AVG(spy_return_1d) as avg_1d,
                   AVG(spy_return_3d) as avg_3d,
                   AVG(spy_return_7d) as avg_7d,
                   SUM(CASE WHEN spy_return_7d > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as win_rate
            FROM news_events
            WHERE spy_return_7d IS NOT NULL
            GROUP BY category
        ''')
        
        now = datetime.now().isoformat()
        
        for row in c.fetchall():
            c.execute('''
                INSERT OR REPLACE INTO news_category_performance
                (category, times_seen, avg_spy_impact_1d, avg_spy_impact_3d, avg_spy_impact_7d, win_rate_long, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (row[0], row[1], row[2], row[3], row[4], row[5], now))
        
        conn.commit()
    
    def get_current_environment(self):
        """Analyze current macro environment from recent news"""
        headlines = self.fetch_market_news()
        
        category_counts = {}
        positive_count = 0
        negative_count = 0
        
        for item in headlines:
            matches = self.categorize_headline(item['headline'])
            for match in matches:
                cat = match['category']
                category_counts[cat] = category_counts.get(cat, 0) + 1
                
                if match['expected_impact'] == 'positive':
                    positive_count += 1
                elif match['expected_impact'] == 'negative':
                    negative_count += 1
                
                # Capture for learning
                self.capture_news_event(item['headline'], cat, item['source'])
        
        # Determine overall sentiment
        if positive_count > negative_count + 2:
            overall = 'BULLISH'
        elif negative_count > positive_count + 2:
            overall = 'BEARISH'
        else:
            overall = 'NEUTRAL'
        
        # Determine fed stance
        fed_hawkish = category_counts.get('fed_hawkish', 0)
        fed_dovish = category_counts.get('fed_dovish', 0)
        fed_stance = 'HAWKISH' if fed_hawkish > fed_dovish else ('DOVISH' if fed_dovish > fed_hawkish else 'NEUTRAL')
        
        # Determine risk appetite
        risk_on = category_counts.get('risk_on', 0)
        risk_off = category_counts.get('risk_off', 0)
        risk = 'RISK_ON' if risk_on > risk_off else ('RISK_OFF' if risk_off > risk_on else 'NEUTRAL')
        
        self.current_environment = {
            'overall_sentiment': overall,
            'fed_stance': fed_stance,
            'risk_appetite': risk,
            'category_counts': category_counts,
            'headlines_analyzed': len(headlines),
            'updated_at': datetime.now().isoformat()
        }
        
        return self.current_environment
    
    def score_stock(self, ticker, sector=None, industry=None):
        """
        Generate a News Score (0-100) for a stock based on current macro environment.
        
        Returns:
        {
            'news_score': int (0-100),
            'environment': str (BULLISH/NEUTRAL/BEARISH),
            'sector_impact': str (description),
            'reasons': list,
            'warnings': list
        }
        """
        score = 50  # Start neutral
        reasons = []
        warnings = []
        
        # Get current environment if not recent
        if not self.current_environment or \
           'updated_at' not in self.current_environment:
            self.get_current_environment()
        
        env = self.current_environment
        
        # Overall market sentiment
        if env.get('overall_sentiment') == 'BULLISH':
            score += 10
            reasons.append("📈 Bullish market sentiment")
        elif env.get('overall_sentiment') == 'BEARISH':
            score -= 10
            warnings.append("📉 Bearish market sentiment")
        
        # Fed stance impact
        fed = env.get('fed_stance')
        if fed == 'HAWKISH':
            # Hawkish hurts growth/tech
            if sector and sector.lower() in ['technology', 'tech', 'growth']:
                score -= 8
                warnings.append("🏦 Hawkish Fed hurts tech/growth")
            else:
                score -= 3
        elif fed == 'DOVISH':
            if sector and sector.lower() in ['technology', 'tech', 'growth']:
                score += 8
                reasons.append("🏦 Dovish Fed helps tech/growth")
            else:
                score += 3
        
        # Risk appetite
        risk = env.get('risk_appetite')
        if risk == 'RISK_ON':
            score += 5
            reasons.append("🎯 Risk-on environment favors stocks")
        elif risk == 'RISK_OFF':
            score -= 5
            warnings.append("⚠️ Risk-off environment")
        
        # Sector-specific news
        category_counts = env.get('category_counts', {})
        
        if sector:
            sector_lower = sector.lower()
            
            # Tech-related news
            if 'tech' in sector_lower or 'software' in sector_lower or 'semiconductor' in sector_lower:
                if category_counts.get('tech_positive', 0) > 0:
                    score += 7
                    reasons.append("💻 Positive tech sector news")
                if category_counts.get('tech_negative', 0) > 0:
                    score -= 7
                    warnings.append("💻 Negative tech sector news")
            
            # Biotech-related news
            if 'biotech' in sector_lower or 'pharma' in sector_lower or 'healthcare' in sector_lower:
                if category_counts.get('biotech_positive', 0) > 0:
                    score += 7
                    reasons.append("💊 Positive biotech sector news")
                if category_counts.get('biotech_negative', 0) > 0:
                    score -= 7
                    warnings.append("💊 Negative biotech sector news")
            
            # Energy-related news
            if 'energy' in sector_lower or 'oil' in sector_lower:
                if category_counts.get('energy_positive', 0) > 0:
                    score += 7
                    reasons.append("⛽ Positive energy sector news")
                if category_counts.get('energy_negative', 0) > 0:
                    score -= 7
                    warnings.append("⛽ Negative energy sector news")
        
        # Clamp score
        score = max(0, min(100, score))
        
        return {
            'news_score': score,
            'environment': env.get('overall_sentiment', 'UNKNOWN'),
            'fed_stance': env.get('fed_stance', 'UNKNOWN'),
            'risk_appetite': env.get('risk_appetite', 'UNKNOWN'),
            'reasons': reasons,
            'warnings': warnings
        }
    
    def get_score_interpretation(self, score):
        """Get human-readable interpretation of news score"""
        if score >= 70:
            return "🟢 FAVORABLE - Macro environment supports this stock"
        elif score >= 55:
            return "🟡 NEUTRAL-POSITIVE - Slightly favorable conditions"
        elif score >= 45:
            return "⚪ NEUTRAL - No strong macro tailwinds or headwinds"
        elif score >= 30:
            return "🟠 NEUTRAL-NEGATIVE - Some macro headwinds"
        else:
            return "🔴 UNFAVORABLE - Macro environment against this stock"
    
    # ═══════════════════════════════════════════════════════════════════════
    # LEARNING METHODS - Learn from prediction outcomes
    # ═══════════════════════════════════════════════════════════════════════
    
    def get_macro_snapshot(self):
        """
        Get current macro state snapshot to save with predictions.
        Returns a dict that can be stored as JSON in the predictions table.
        """
        env = self.get_current_environment()
        return {
            'timestamp': datetime.now().isoformat(),
            'overall_sentiment': env.get('overall_sentiment', 'NEUTRAL'),
            'fed_stance': env.get('fed_stance', 'NEUTRAL'),
            'risk_appetite': env.get('risk_appetite', 'NEUTRAL'),
            'active_categories': list(env.get('category_counts', {}).keys()),
            'category_counts': env.get('category_counts', {}),
            'headlines_analyzed': env.get('headlines_analyzed', 0)
        }
    
    def learn_from_outcome(self, sector, macro_snapshot, return_1w, return_1m=None):
        """
        Learn from a prediction outcome.
        
        Args:
            sector: The stock's sector (e.g., "Technology")
            macro_snapshot: The macro state when prediction was made (from get_macro_snapshot)
            return_1w: 1-week return percentage
            return_1m: 1-month return percentage (optional)
        """
        if macro_snapshot is None:
            return
        
        # Parse snapshot if it's a string
        if isinstance(macro_snapshot, str):
            try:
                macro_snapshot = json.loads(macro_snapshot)
            except:
                return
        
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            
            # Get active categories from the snapshot
            active_categories = macro_snapshot.get('active_categories', [])
            
            for category in active_categories:
                # Update sector_news_correlation table
                c.execute('''
                    INSERT INTO sector_news_correlation 
                    (sector, news_category, times_seen, avg_sector_return_1d, avg_sector_return_3d, 
                     avg_sector_return_7d, correlation_score, last_updated)
                    VALUES (?, ?, 1, NULL, NULL, ?, NULL, ?)
                    ON CONFLICT(sector, news_category) DO UPDATE SET
                        times_seen = times_seen + 1,
                        avg_sector_return_7d = (
                            COALESCE(avg_sector_return_7d, 0) * (times_seen - 1) + ?
                        ) / times_seen,
                        last_updated = ?
                ''', (sector, category, return_1w, datetime.now().isoformat(),
                      return_1w, datetime.now().isoformat()))
                
                # Calculate correlation score (positive correlation = category helps this sector)
                if return_1w is not None:
                    c.execute('''
                        SELECT times_seen, avg_sector_return_7d FROM sector_news_correlation
                        WHERE sector = ? AND news_category = ?
                    ''', (sector, category))
                    row = c.fetchone()
                    if row and row[0] >= 3:
                        # Simple correlation: if avg return > 0, category is bullish for sector
                        avg_return = row[1] or 0
                        if avg_return > 2:
                            corr_score = min(1.0, avg_return / 10)
                        elif avg_return < -2:
                            corr_score = max(-1.0, avg_return / 10)
                        else:
                            corr_score = 0
                        
                        c.execute('''
                            UPDATE sector_news_correlation
                            SET correlation_score = ?
                            WHERE sector = ? AND news_category = ?
                        ''', (corr_score, sector, category))
                
                # Also update news_category_performance
                c.execute('''
                    INSERT INTO news_category_performance 
                    (category, times_seen, avg_spy_impact_1d, avg_spy_impact_3d, 
                     avg_spy_impact_7d, win_rate_long, last_updated)
                    VALUES (?, 1, NULL, NULL, ?, NULL, ?)
                    ON CONFLICT(category) DO UPDATE SET
                        times_seen = times_seen + 1,
                        avg_spy_impact_7d = (
                            COALESCE(avg_spy_impact_7d, 0) * (times_seen - 1) + ?
                        ) / times_seen,
                        win_rate_long = (
                            COALESCE(win_rate_long, 0.5) * (times_seen - 1) + ?
                        ) / times_seen,
                        last_updated = ?
                ''', (category, return_1w, datetime.now().isoformat(),
                      return_1w, 
                      1.0 if (return_1w or 0) > 3 else 0.0,  # Win if > 3%
                      datetime.now().isoformat()))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"News learning error: {e}")
    
    def get_learned_sector_impacts(self, sector):
        """
        Get learned impacts for a specific sector.
        Returns dict of {category: {'avg_return': X, 'times_seen': N, 'correlation': C}}
        """
        impacts = {}
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            c.execute('''
                SELECT news_category, times_seen, avg_sector_return_7d, correlation_score
                FROM sector_news_correlation
                WHERE sector = ? AND times_seen >= 3
                ORDER BY times_seen DESC
            ''', (sector,))
            
            for row in c.fetchall():
                impacts[row['news_category']] = {
                    'avg_return': row['avg_sector_return_7d'],
                    'times_seen': row['times_seen'],
                    'correlation': row['correlation_score']
                }
            
            conn.close()
        except Exception as e:
            print(f"Error getting sector impacts: {e}")
        
        return impacts
    
    def get_learning_summary(self):
        """Get summary of what the news scorer has learned"""
        summary = {
            'categories_tracked': 0,
            'sector_correlations': 0,
            'top_bullish_categories': [],
            'top_bearish_categories': [],
            'best_sector_correlations': []
        }
        
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            # Count tracked categories
            c.execute('SELECT COUNT(*) FROM news_category_performance WHERE times_seen >= 3')
            summary['categories_tracked'] = c.fetchone()[0]
            
            # Count sector correlations
            c.execute('SELECT COUNT(*) FROM sector_news_correlation WHERE times_seen >= 3')
            summary['sector_correlations'] = c.fetchone()[0]
            
            # Top bullish categories (positive avg impact)
            c.execute('''
                SELECT category, avg_spy_impact_7d, times_seen
                FROM news_category_performance
                WHERE times_seen >= 5 AND avg_spy_impact_7d > 0
                ORDER BY avg_spy_impact_7d DESC
                LIMIT 5
            ''')
            summary['top_bullish_categories'] = [
                {'category': row['category'], 'avg_impact': row['avg_spy_impact_7d'], 'n': row['times_seen']}
                for row in c.fetchall()
            ]
            
            # Top bearish categories
            c.execute('''
                SELECT category, avg_spy_impact_7d, times_seen
                FROM news_category_performance
                WHERE times_seen >= 5 AND avg_spy_impact_7d < 0
                ORDER BY avg_spy_impact_7d ASC
                LIMIT 5
            ''')
            summary['top_bearish_categories'] = [
                {'category': row['category'], 'avg_impact': row['avg_spy_impact_7d'], 'n': row['times_seen']}
                for row in c.fetchall()
            ]
            
            # Best sector correlations
            c.execute('''
                SELECT sector, news_category, correlation_score, times_seen
                FROM sector_news_correlation
                WHERE times_seen >= 5 AND ABS(correlation_score) > 0.2
                ORDER BY ABS(correlation_score) DESC
                LIMIT 10
            ''')
            summary['best_sector_correlations'] = [
                {
                    'sector': row['sector'],
                    'category': row['news_category'],
                    'correlation': row['correlation_score'],
                    'n': row['times_seen']
                }
                for row in c.fetchall()
            ]
            
            conn.close()
        except Exception as e:
            print(f"Error getting learning summary: {e}")
        
        return summary

    # ═══════════════════════════════════════════════════════════════════════
    # STOCK-SPECIFIC NEWS METHODS
    # ═══════════════════════════════════════════════════════════════════════
    
    def fetch_stock_news(self, ticker):
        """
        Fetch news for a specific stock using yfinance.
        Returns list of news items with normalized structure.
        """
        try:
            stock = yf.Ticker(ticker)
            news = stock.news
            
            if not news:
                return []
            
            items = []
            for item in news[:10]:  # Limit to 10 most recent
                content = item.get('content', item)
                title = content.get('title', '')
                if not title:
                    continue
                    
                items.append({
                    'headline': title,
                    'summary': content.get('summary', '')[:500],
                    'pub_date': content.get('pubDate', ''),
                    'source': content.get('provider', {}).get('displayName', 'Unknown'),
                })
            
            return items
        except Exception as e:
            print(f"Error fetching news for {ticker}: {e}")
            return []
    
    def analyze_headline_sentiment(self, headline):
        """
        Analyze sentiment of a headline.
        Returns: 'positive', 'negative', or 'neutral'
        """
        headline_lower = headline.lower()
        
        # Positive indicators
        positive_words = [
            'beats', 'surges', 'soars', 'jumps', 'rallies', 'gains', 'upgraded',
            'breakthrough', 'record', 'strong', 'growth', 'success', 'wins',
            'outperforms', 'raises', 'bullish', 'buy', 'positive', 'higher',
            'accelerates', 'expands', 'profit', 'dividend', 'approval'
        ]
        
        # Negative indicators
        negative_words = [
            'falls', 'drops', 'plunges', 'sinks', 'crashes', 'downgraded',
            'misses', 'weak', 'loss', 'fails', 'cuts', 'bearish', 'sell',
            'warning', 'risk', 'lower', 'decline', 'slump', 'layoffs',
            'concern', 'investigation', 'lawsuit', 'recall', 'rejection'
        ]
        
        pos_count = sum(1 for word in positive_words if re.search(r'\b' + word + r'\b', headline_lower))
        neg_count = sum(1 for word in negative_words if re.search(r'\b' + word + r'\b', headline_lower))
        
        if pos_count > neg_count:
            return 'positive'
        elif neg_count > pos_count:
            return 'negative'
        return 'neutral'
    
    def capture_stock_news(self, ticker, current_price=None):
        """
        Fetch and store news for a specific stock.
        Called when scanning a stock to capture its news context.
        
        Returns: dict with news summary
        """
        news_items = self.fetch_stock_news(ticker)
        
        if not news_items:
            return {'news_count': 0, 'sentiment': 'neutral', 'headlines': []}
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        captured = []
        pos_count = 0
        neg_count = 0
        
        now = datetime.now().isoformat()
        today = datetime.now().strftime('%Y-%m-%d')
        
        for item in news_items:
            sentiment = self.analyze_headline_sentiment(item['headline'])
            
            if sentiment == 'positive':
                pos_count += 1
            elif sentiment == 'negative':
                neg_count += 1
            
            # Try to insert (will skip duplicates)
            try:
                c.execute('''
                    INSERT OR IGNORE INTO stock_news_events 
                    (ticker, news_date, headline, summary, source, sentiment, 
                     price_at_news, captured_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (ticker, today, item['headline'][:500], item['summary'],
                      item['source'], sentiment, current_price, now))
                
                if c.rowcount > 0:
                    captured.append({
                        'headline': item['headline'],
                        'sentiment': sentiment
                    })
            except Exception as e:
                pass
        
        conn.commit()
        conn.close()
        
        # Determine overall sentiment
        if pos_count > neg_count + 1:
            overall = 'positive'
        elif neg_count > pos_count + 1:
            overall = 'negative'
        else:
            overall = 'neutral'
        
        return {
            'news_count': len(news_items),
            'new_captured': len(captured),
            'sentiment': overall,
            'positive': pos_count,
            'negative': neg_count,
            'headlines': captured[:5]  # Top 5 new headlines
        }
    
    def update_stock_news_prices(self):
        """
        Update price data for stock news events that are old enough.
        Should be called periodically (e.g., during batch updates).
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Get news events from 7+ days ago without price data
        cutoff = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        c.execute('''
            SELECT id, ticker, news_date, price_at_news 
            FROM stock_news_events 
            WHERE news_date <= ? AND return_7d IS NULL AND price_at_news IS NOT NULL
            ORDER BY news_date DESC
            LIMIT 100
        ''', (cutoff,))
        
        events = c.fetchall()
        updated = 0
        
        for event in events:
            try:
                stock = yf.Ticker(event['ticker'])
                news_dt = datetime.strptime(event['news_date'], '%Y-%m-%d')
                
                # Get prices after news
                hist = stock.history(
                    start=news_dt.strftime('%Y-%m-%d'),
                    end=(news_dt + timedelta(days=10)).strftime('%Y-%m-%d')
                )
                
                if hist.empty or len(hist) < 7:
                    continue
                
                start_price = event['price_at_news']
                
                price_1d = float(hist['Close'].iloc[1]) if len(hist) > 1 else None
                price_3d = float(hist['Close'].iloc[3]) if len(hist) > 3 else None
                price_7d = float(hist['Close'].iloc[6]) if len(hist) > 6 else None
                
                return_1d = ((price_1d / start_price) - 1) * 100 if price_1d else None
                return_3d = ((price_3d / start_price) - 1) * 100 if price_3d else None
                return_7d = ((price_7d / start_price) - 1) * 100 if price_7d else None
                
                c.execute('''
                    UPDATE stock_news_events 
                    SET price_1d = ?, price_3d = ?, price_7d = ?,
                        return_1d = ?, return_3d = ?, return_7d = ?
                    WHERE id = ?
                ''', (price_1d, price_3d, price_7d, return_1d, return_3d, return_7d, event['id']))
                
                updated += 1
                
            except Exception as e:
                pass
        
        conn.commit()
        conn.close()
        
        return updated
    
    def get_stock_news_score(self, ticker):
        """
        Get a news-based score for a stock based on recent news and learned patterns.
        
        Returns:
        {
            'score': int (0-100),
            'recent_sentiment': str,
            'news_count': int,
            'avg_post_news_return': float,
            'details': list
        }
        """
        score = 50  # Start neutral
        details = []
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Get recent news (last 7 days)
        cutoff = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        c.execute('''
            SELECT sentiment, headline, return_7d
            FROM stock_news_events
            WHERE ticker = ? AND news_date >= ?
            ORDER BY news_date DESC
        ''', (ticker, cutoff))
        
        recent = c.fetchall()
        
        if not recent:
            conn.close()
            return {
                'score': score,
                'recent_sentiment': 'no_news',
                'news_count': 0,
                'avg_post_news_return': None,
                'details': ['No recent news found']
            }
        
        # Calculate sentiment
        pos = sum(1 for r in recent if r['sentiment'] == 'positive')
        neg = sum(1 for r in recent if r['sentiment'] == 'negative')
        
        if pos > neg:
            score += 10 + min(pos - neg, 3) * 3
            details.append(f"📈 {pos} positive news items")
        elif neg > pos:
            score -= 10 + min(neg - pos, 3) * 3
            details.append(f"📉 {neg} negative news items")
        
        # Check historical news performance for this stock
        c.execute('''
            SELECT 
                sentiment,
                COUNT(*) as count,
                AVG(return_7d) as avg_return
            FROM stock_news_events
            WHERE ticker = ? AND return_7d IS NOT NULL
            GROUP BY sentiment
        ''', (ticker,))
        
        perf = {row['sentiment']: {'count': row['count'], 'avg': row['avg_return']} 
                for row in c.fetchall()}
        
        # Adjust score based on learned performance
        if 'positive' in perf and perf['positive']['count'] >= 3:
            avg = perf['positive']['avg']
            if avg > 2:
                score += 5
                details.append(f"✅ Positive news historically → +{avg:.1f}%")
            elif avg < -2:
                score -= 5
                details.append(f"⚠️ Positive news historically → {avg:.1f}%")
        
        if 'negative' in perf and perf['negative']['count'] >= 3:
            avg = perf['negative']['avg']
            if avg > 0:
                score += 3
                details.append(f"🔄 Stock recovers from bad news (+{avg:.1f}%)")
        
        conn.close()
        
        # Clamp score
        score = max(0, min(100, score))
        
        # Determine sentiment label
        if pos > neg + 1:
            sentiment = 'bullish'
        elif neg > pos + 1:
            sentiment = 'bearish'
        else:
            sentiment = 'neutral'
        
        return {
            'score': score,
            'recent_sentiment': sentiment,
            'news_count': len(recent),
            'positive_count': pos,
            'negative_count': neg,
            'details': details
        }
    
    def get_stock_news_summary(self, ticker, limit=5):
        """Get recent news headlines for a stock"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        c.execute('''
            SELECT headline, sentiment, news_date, return_7d
            FROM stock_news_events
            WHERE ticker = ?
            ORDER BY news_date DESC
            LIMIT ?
        ''', (ticker, limit))
        
        news = [dict(row) for row in c.fetchall()]
        conn.close()
        
        return news


# ═══════════════════════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    print("=" * 60)
    print("News/Macro Scoring Module - Test")
    print("=" * 60)
    
    scorer = MacroNewsScorer()
    
    print("\n📰 Fetching current market news...")
    env = scorer.get_current_environment()
    
    print(f"\n🌍 Current Environment:")
    print(f"  Overall Sentiment: {env.get('overall_sentiment')}")
    print(f"  Fed Stance: {env.get('fed_stance')}")
    print(f"  Risk Appetite: {env.get('risk_appetite')}")
    print(f"  Headlines Analyzed: {env.get('headlines_analyzed')}")
    
    if env.get('category_counts'):
        print(f"\n📊 News Categories Detected:")
        for cat, count in sorted(env['category_counts'].items(), key=lambda x: -x[1]):
            print(f"  {cat}: {count}")
    
    # Test scoring some stocks
    print("\n🎯 Sample Stock Scores:")
    test_stocks = [
        ('NVDA', 'Technology'),
        ('JPM', 'Financials'),
        ('XOM', 'Energy'),
        ('MRNA', 'Healthcare'),
        ('COIN', 'Technology'),
    ]
    
    for ticker, sector in test_stocks:
        result = scorer.score_stock(ticker, sector)
        interp = scorer.get_score_interpretation(result['news_score'])
        print(f"\n  {ticker} ({sector}):")
        print(f"    News Score: {result['news_score']}")
        print(f"    {interp}")
        if result['reasons']:
            for r in result['reasons']:
                print(f"      ✅ {r}")
        if result['warnings']:
            for w in result['warnings']:
                print(f"      ⚠️ {w}")
    
    print("\n" + "=" * 60)
    print("✅ Test complete!")
