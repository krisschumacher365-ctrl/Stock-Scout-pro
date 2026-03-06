"""
Stock Scout ML Analyzer - Layer 1: Signal Analysis & Pattern Detection
═══════════════════════════════════════════════════════════════════════

This module analyzes prediction data to find patterns and correlations.
Designed to grow into a full ML system.

LAYER 1 (Current): Signal correlation analysis
LAYER 2 (Future): Decision tree pattern finder
LAYER 3 (Future): Weight optimizer
LAYER 4 (Future): Full ML model

DOES NOT MODIFY existing code or databases.
Creates its own analysis tables for storing insights.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import json
import threading
import yfinance as yf
import glob

# ═══════════════════════════════════════════════════════════════════════
# OUTCOME THRESHOLDS - Define what counts as WIN / LOSS / EVEN
# ═══════════════════════════════════════════════════════════════════════
WIN_THRESHOLD = 3.0    # > +3% = WIN
LOSS_THRESHOLD = -3.0  # < -3% = LOSS
# Between -3% and +3% = EVEN (neutral)

def calculate_outcome(return_pct):
    """
    Determine if an outcome is WIN, LOSS, or EVEN based on return percentage.
    Returns: 1 = WIN, 0 = LOSS, None = EVEN (neutral)
    """
    if return_pct is None:
        return None
    if return_pct > WIN_THRESHOLD:
        return 1  # WIN
    elif return_pct < LOSS_THRESHOLD:
        return 0  # LOSS
    else:
        return None  # EVEN - not counted in win/loss stats

def get_outcome_display(return_pct):
    """
    Get display string for outcome.
    Returns: 'WIN', 'LOSS', or 'EVEN'
    """
    if return_pct is None:
        return 'PENDING'
    if return_pct > WIN_THRESHOLD:
        return 'WIN'
    elif return_pct < LOSS_THRESHOLD:
        return 'LOSS'
    else:
        return 'EVEN'


def normalize_signal(signal):
    """
    Normalize specific signals to general patterns for better ML learning.
    
    This converts signals like:
    - "🏦 Institutions buying +47.5%" -> "Institutional Buying"
    - "📅 Earnings soon: Nov 05 AMC" -> "Earnings Catalyst"
    - "🔥 +29% in 2 weeks" -> "Strong Momentum"
    - "Volume Surge 2.5x" -> "Volume Surge"
    - "Upper Range 77" -> "Upper Range"
    - "Mas Converging" -> "MAs Converging"
    
    Returns the normalized pattern name.
    """
    signal = signal.strip()
    signal_lower = signal.lower()
    
    # === PRE-BREAKOUT SIGNALS - Consolidate variants ===
    # Upper Range with any percentage -> just "Upper Range"
    if 'upper range' in signal_lower:
        return "Upper Range"
    
    # MAs Converging variants
    if 'mas converging' in signal_lower or 'ma converging' in signal_lower or 'mas converg' in signal_lower:
        return "MAs Converging"
    
    # Range/volatility patterns
    if 'range contract' in signal_lower:
        return "Range Contracting"
    if 'volatility compress' in signal_lower or 'vol compress' in signal_lower:
        return "Volatility Compressing"
    if 'higher low' in signal_lower:
        return "Higher Lows Forming"
    if 'lower high' in signal_lower:
        return "Lower Highs Forming"
    
    # Catalyst patterns
    if 'catalyst' in signal_lower:
        if 'acquisition' in signal_lower or 'buyout' in signal_lower:
            return "Catalyst Acquisition"
        if 'partnership' in signal_lower or 'contract' in signal_lower:
            return "Catalyst Partnership"
        if 'product' in signal_lower or 'launch' in signal_lower or 'fda' in signal_lower:
            return "Catalyst Product"
        return "Catalyst Upcoming"
    
    # === VOLUME SIGNALS - Consolidate all volume variants ===
    if any(v in signal_lower for v in ['volume', 'vol surge', 'vol ']):
        if any(v in signal_lower for v in ['extreme', '3x', '4x', '5x']):
            return "Volume Surge"  # Consolidate extreme into Volume Surge
        elif any(v in signal_lower for v in ['high', 'unusual', 'surge', 'elevated', '2x', '2.5x']):
            return "Volume Surge"  # Consolidate all elevated volume
        elif 'low' in signal_lower or 'quiet' in signal_lower or 'dry' in signal_lower:
            return "Low Volume"  # Pre-breakout often has low volume
        return "Volume Surge"
    
    # === MOMENTUM SIGNALS - Consolidate all momentum variants ===
    # Handle patterns like "+15.4% in 5d", "🔥 +29% in 2 weeks", etc.
    if 'momentum' in signal_lower or ('week' in signal_lower and '%' in signal):
        return "Strong Momentum"  # Consolidate all momentum
    if '🔥' in signal and '%' in signal:
        return "Strong Momentum"
    # Match patterns like "+XX% in Xd" or "+XX.X% in 5d"
    import re
    if re.search(r'[\+\-]?\d+\.?\d*%?\s*(in\s*)?\d+\s*[dD]', signal):
        return "Strong Momentum"
    if 'in 5d' in signal_lower or 'in 2 week' in signal_lower:
        return "Strong Momentum"
    
    # === GAP SIGNALS ===
    if 'gap up' in signal_lower or 'gap-up' in signal_lower:
        return "Gap Up"
    if 'gap down' in signal_lower or 'gap-down' in signal_lower:
        return "Gap Down"
    
    # === 52-WEEK HIGH - Consolidate variants ===
    if '52' in signal_lower and ('high' in signal_lower or 'week' in signal_lower):
        return "Near 52-Week High"
    
    # === MA/MOVING AVERAGE SIGNALS ===
    if 'moving average' in signal_lower or ('above' in signal_lower and 'ma' in signal_lower):
        return "Above Moving Averages"
    if 'ma cross' in signal_lower or 'golden cross' in signal_lower:
        return "Bullish MA Cross"
    if 'death cross' in signal_lower:
        return "Bearish MA Cross"
    
    # === RSI SIGNALS ===
    if 'rsi' in signal_lower:
        if 'oversold' in signal_lower or (any(c.isdigit() for c in signal) and 'below 30' in signal_lower):
            return "RSI Oversold"
        if 'overbought' in signal_lower:
            return "RSI Overbought"
        if any(w in signal_lower for w in ['sweet', 'healthy', 'neutral', '40-70', '40-60']):
            return "RSI In Sweet Spot"
        return "RSI In Sweet Spot"  # Default RSI mentions
    
    # === MACD SIGNALS ===
    if 'macd' in signal_lower:
        if 'bullish' in signal_lower or 'buy' in signal_lower:
            return "MACD Bullish"
        if 'bearish' in signal_lower or 'sell' in signal_lower:
            return "MACD Bearish"
        return "MACD Bullish"  # Default to bullish if just mentioned
    
    # === BREAKOUT SIGNALS ===
    if 'breakout' in signal_lower or 'breaking' in signal_lower or 'resistance break' in signal_lower:
        return "Breakout Pattern"
    
    # === INSTITUTIONAL ACTIVITY ===
    if 'institution' in signal_lower or 'inst.' in signal_lower or 'inst ' in signal_lower:
        return "Institutional Buying"
    
    # === INSIDER ACTIVITY ===
    if 'insider' in signal_lower:
        if 'sell' in signal_lower:
            return "Insider Selling"
        return "Insider Buying"
    
    # === EARNINGS - strip dates like "Earnings: Feb 05 AMC" ===
    if 'earnings' in signal_lower or 'earning' in signal_lower:
        return "Earnings Catalyst"
    
    # === SHORT INTEREST ===
    if 'short' in signal_lower:
        return "High Short Interest"
    
    # === ANALYST RATINGS ===
    if 'analyst' in signal_lower or 'rating' in signal_lower:
        if 'strong buy' in signal_lower or '1/' in signal or '1.5/' in signal:
            return "Strong Buy Rating"
        if 'buy' in signal_lower or '2/' in signal:
            return "Buy Rating"
        if 'target' in signal_lower:
            return "Analyst Target"
        return "Buy Rating"
    
    # === NEWS SENTIMENT ===
    if 'news' in signal_lower or 'headline' in signal_lower:
        if any(w in signal_lower for w in ['positive', 'bullish', 'good']):
            return "Bullish News"
        if any(w in signal_lower for w in ['negative', 'bearish', 'bad', 'caution']):
            return "Bearish News"
        return "News Catalyst"
    
    # === SUPPORT/RESISTANCE ===
    if 'support' in signal_lower:
        return "Support Level"
    if 'resistance' in signal_lower:
        return "Resistance Level"
    
    # === BOLLINGER ===
    if 'bollinger' in signal_lower or 'squeeze' in signal_lower:
        return "Bollinger Squeeze"
    
    # === CONSOLIDATION ===
    if 'consolidat' in signal_lower or 'tight range' in signal_lower:
        return "Consolidation Pattern"
    
    # === UPSIDE TARGET ===
    if 'target' in signal_lower and '%' in signal:
        return "Analyst Target"
    
    # === VALUATION SIGNALS (P/E, PEG) - Strip numbers ===
    # Check specific value signals FIRST before generic P/E
    if 'value play' in signal_lower:
        return "Value Play"
    
    if 'deep value' in signal_lower:
        return "Deep Value"
    
    if 'eps growth' in signal_lower:
        return "EPS Growth Expected"
    
    if 'p/e' in signal_lower or 'pe ' in signal_lower:
        return "P/E Signal"
    
    if 'high valuation' in signal_lower or 'overvalued' in signal_lower:
        return "High Valuation"
    
    if 'peg' in signal_lower:
        if 'undervalued' in signal_lower:
            return "Undervalued Growth"
        if 'overvalued' in signal_lower:
            return "Overvalued Growth"
        return "PEG Signal"
    
    # === MARGIN SIGNALS - Strip numbers ===
    if 'margin' in signal_lower:
        if 'high margin' in signal_lower:
            return "High Margin"
        if 'unprofitable' in signal_lower or 'negative' in signal_lower:
            return "Unprofitable"
        return "Margin Signal"
    
    # === STOCKTWITS / SOCIAL - Strip numbers ===
    if 'stocktwits' in signal_lower or 'trending' in signal_lower:
        if 'bullish' in signal_lower:
            return "Social Bullish"
        if 'bearish' in signal_lower:
            return "Social Bearish"
        if 'trending' in signal_lower:
            return "Social Trending"
        return "Social Signal"
    
    if 'popular' in signal_lower or 'watching' in signal_lower:
        return "Popular Stock"
    
    # === PRICE RANGE / FROM HIGH - Strip numbers ===
    if 'from' in signal_lower and 'high' in signal_lower:
        return "Pullback From High"
    
    # If signal is already short and general, clean and return
    import re
    # Remove emojis and special chars
    cleaned = re.sub(r'[^\w\s\-]', '', signal).strip()
    # Strip ALL numbers aggressively - remove any trailing numbers/percentages/decimals
    cleaned = re.sub(r'\s*[\+\-]?\d+[\.,\d]*%?\s*$', '', cleaned)  # trailing numbers
    cleaned = re.sub(r'\s*P/?E\s*\d+.*$', '', cleaned, flags=re.IGNORECASE)  # P/E patterns
    cleaned = re.sub(r'\s*PEG\s*\d+.*$', '', cleaned, flags=re.IGNORECASE)  # PEG patterns  
    cleaned = re.sub(r'\s*\d+\s*[→\->]\s*\d+.*$', '', cleaned)  # 39→13 patterns
    cleaned = re.sub(r'\s+\d*\.?\d+[Xx]\s*$', '', cleaned)  # 2.5x patterns
    cleaned = re.sub(r'\s+[Xx]\d*\.?\d+\s*$', '', cleaned)  # x2.5 patterns
    cleaned = re.sub(r'\s+\d+\s*$', '', cleaned)  # any remaining trailing numbers
    cleaned = cleaned.strip()
    
    if len(cleaned) < 35 and cleaned:
        return cleaned.title()
    
    # Default: truncate and clean
    cleaned = cleaned[:40]
    return cleaned.title() if cleaned else signal[:40]


class MLAnalyzer:
    """
    Core ML Analysis Engine
    Reads from predictions.db AND batch_results JSON files
    Writes insights to ml_insights.db
    """
    
    def __init__(self):
        self.predictions_db = Path(__file__).parent / "predictions.db"
        self.insights_db = Path(__file__).parent / "ml_insights.db"
        self.batch_results_dir = Path(__file__).parent.parent / "batch_results"
        self.news_scorer = None
        
        # Try to load news scorer for macro learning
        try:
            from news_scorer import MacroNewsScorer
            self.news_scorer = MacroNewsScorer()
        except ImportError:
            print("News scorer not available for ML learning")
        
        self.setup_insights_db()
    
    def setup_insights_db(self):
        """Create database for storing ML insights (separate from predictions)"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        # Imported batch data (from JSON files)
        c.execute('''
            CREATE TABLE IF NOT EXISTS imported_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT,
                scan_date TEXT,
                scan_price REAL,
                current_price REAL,
                return_pct REAL,
                is_win INTEGER,
                signals TEXT,
                sector TEXT,
                market_cap_value REAL,
                market_cap_category TEXT,
                total_score REAL,
                rating TEXT,
                source_file TEXT,
                imported_at TEXT,
                UNIQUE(ticker, scan_date)
            )
        ''')
        
        # Signal performance tracking
        c.execute('''
            CREATE TABLE IF NOT EXISTS signal_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_name TEXT UNIQUE,
                times_seen INTEGER DEFAULT 0,
                wins_1w INTEGER DEFAULT 0,
                wins_1m INTEGER DEFAULT 0,
                losses_1w INTEGER DEFAULT 0,
                losses_1m INTEGER DEFAULT 0,
                avg_return_1w REAL,
                avg_return_1m REAL,
                win_rate_1w REAL,
                win_rate_1m REAL,
                last_updated TEXT
            )
        ''')
        
        # Market condition performance
        c.execute('''
            CREATE TABLE IF NOT EXISTS market_condition_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                condition_type TEXT,
                condition_value TEXT,
                times_seen INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                avg_return REAL,
                win_rate REAL,
                last_updated TEXT,
                UNIQUE(condition_type, condition_value)
            )
        ''')
        
        # Pattern combinations (signal + condition combos)
        c.execute('''
            CREATE TABLE IF NOT EXISTS pattern_combinations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_hash TEXT UNIQUE,
                pattern_description TEXT,
                signals TEXT,
                market_trend TEXT,
                sector TEXT,
                market_cap TEXT,
                times_seen INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                avg_return REAL,
                win_rate REAL,
                confidence TEXT,
                last_updated TEXT
            )
        ''')
        
        # Weight suggestions (for future layers)
        c.execute('''
            CREATE TABLE IF NOT EXISTS weight_suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_name TEXT,
                current_weight INTEGER,
                suggested_weight INTEGER,
                reason TEXT,
                confidence REAL,
                created_at TEXT
            )
        ''')
        
        # Analysis run log
        c.execute('''
            CREATE TABLE IF NOT EXISTS analysis_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_datetime TEXT,
                predictions_analyzed INTEGER,
                patterns_found INTEGER,
                top_signal TEXT,
                worst_signal TEXT,
                notes TEXT
            )
        ''')
        
        # Signal COMBINATIONS - tracks 2-3 signal combos (the real ML magic)
        c.execute('''
            CREATE TABLE IF NOT EXISTS signal_combos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                combo_key TEXT UNIQUE,
                signal_1 TEXT NOT NULL,
                signal_2 TEXT,
                signal_3 TEXT,
                num_signals INTEGER DEFAULT 2,
                times_seen INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                avg_return REAL,
                win_rate REAL,
                example_tickers TEXT,
                last_updated TEXT
            )
        ''')
        
        # Scan history for UI drill-down
        c.execute('''
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_date TEXT NOT NULL,
                scan_time TEXT,
                stocks_found INTEGER DEFAULT 0,
                avg_score REAL,
                source TEXT DEFAULT 'scan',
                UNIQUE(scan_date, scan_time)
            )
        ''')
        
        # Technical factor performance - RSI ranges, volatility levels, etc.
        c.execute('''
            CREATE TABLE IF NOT EXISTS technical_factor_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                factor_type TEXT NOT NULL,
                factor_bucket TEXT NOT NULL,
                times_seen INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                avg_return REAL,
                win_rate REAL,
                last_updated TEXT,
                UNIQUE(factor_type, factor_bucket)
            )
        ''')
        
        # Signal timing performance - tracks how many days signals take to hit targets
        c.execute('''
            CREATE TABLE IF NOT EXISTS signal_timing (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_name TEXT NOT NULL,
                times_analyzed INTEGER DEFAULT 0,
                avg_days_to_5pct REAL,
                avg_days_to_10pct REAL,
                avg_days_to_peak REAL,
                pct_hit_5pct_in_7d REAL,
                pct_hit_5pct_in_14d REAL,
                pct_hit_10pct_in_14d REAL,
                pct_hit_10pct_in_30d REAL,
                avg_peak_return REAL,
                avg_max_drawdown REAL,
                typical_range_days TEXT,
                last_updated TEXT,
                UNIQUE(signal_name)
            )
        ''')
        
        # Detailed timing records for each prediction (for drilling down)
        c.execute('''
            CREATE TABLE IF NOT EXISTS prediction_timing (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                scan_date TEXT NOT NULL,
                scan_price REAL,
                signals TEXT,
                days_to_5pct INTEGER,
                days_to_10pct INTEGER,
                days_to_peak INTEGER,
                peak_price REAL,
                peak_return REAL,
                max_drawdown REAL,
                drawdown_day INTEGER,
                last_updated TEXT,
                UNIQUE(ticker, scan_date)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def import_batch_results(self, progress_callback=None):
        """Import historical data from batch_results JSON files"""
        if not self.batch_results_dir.exists():
            return {'error': f'batch_results folder not found: {self.batch_results_dir}'}
        
        json_files = list(self.batch_results_dir.glob('*.json'))
        if not json_files:
            return {'error': 'No JSON files found in batch_results'}
        
        imported_count = 0
        skipped_count = 0
        error_count = 0
        updated_count = 0
        stocks_to_price = []
        
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        # Add new columns if they don't exist (for enhanced data capture)
        new_columns = [
            ('industry', 'TEXT'),
            ('fundamental_score', 'REAL'),
            ('technical_score', 'REAL'),
            ('momentum_score', 'REAL'),
            ('volume_score', 'REAL'),
            ('volatility', 'REAL'),
            ('rsi', 'REAL'),
            ('volume_ratio', 'REAL'),
            ('price_change_1w', 'REAL'),
            ('price_change_1m', 'REAL'),
            ('pe_ratio', 'REAL'),
            ('warnings', 'TEXT'),
            ('potential_return', 'TEXT'),
            ('confidence', 'TEXT'),
            ('scan_type', 'TEXT'),  # 'breakout', 'prebreakout', 'scan', etc.
            ('criteria_met', 'TEXT'),  # JSON list of specific criteria that were met
            ('macro_snapshot', 'TEXT'),  # JSON snapshot of macro/news state at scan time
        ]
        
        for col_name, col_type in new_columns:
            try:
                c.execute(f'ALTER TABLE imported_predictions ADD COLUMN {col_name} {col_type}')
            except:
                pass  # Column already exists
        
        conn.commit()
        
        for i, json_file in enumerate(json_files):
            if progress_callback:
                progress_callback(f"Reading {json_file.name}...", i / len(json_files))
            
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                
                # Parse timestamp from filename: batch_A-E_2025-10-23_03-08-32.json or scan_prebreakout_2026-02-03.json
                filename = json_file.stem
                parts = filename.split('_')
                
                # Determine scan_type from filename
                scan_type = 'unknown'
                if 'prebreakout' in filename.lower():
                    scan_type = 'prebreakout'
                elif 'breakout' in filename.lower():
                    scan_type = 'breakout'
                elif filename.startswith('batch_'):
                    scan_type = 'batch'  # Legacy batch scans
                elif filename.startswith('scan_'):
                    scan_type = 'scan'
                
                if len(parts) >= 3:
                    scan_date = parts[2]  # 2025-10-23
                else:
                    scan_date = datetime.now().strftime('%Y-%m-%d')
                
                # Handle both formats:
                # 1. Legacy format: {"stocks": [...]} 
                # 2. New headless format: [...] (flat array)
                if isinstance(data, list):
                    # New headless scanner format - flat array
                    stocks = data
                    batch_macro = None
                else:
                    # Legacy format with nested stocks
                    stocks = data.get('stocks', [])
                    batch_macro = data.get('macro_snapshot')
                
                for stock in stocks:
                    # Legacy format has 'passed_filter', new headless format doesn't
                    # For headless format, all stocks in the file passed the scan criteria
                    if isinstance(data, dict) and not stock.get('passed_filter', False):
                        continue
                    
                    ticker = stock.get('ticker', '')
                    if not ticker:
                        continue
                    
                    # Extract signals - handle both list of dicts and list of strings
                    signals_list = stock.get('signals', [])
                    signal_names = []
                    for sig in signals_list:
                        if isinstance(sig, dict):
                            signal_names.append(sig.get('name', ''))
                        else:
                            signal_names.append(str(sig))
                    signals_str = '|'.join(signal_names)
                    
                    # Get price - handle both 'current_price' (legacy) and 'price' (new)
                    price = stock.get('current_price') or stock.get('price')
                    
                    # Get score - handle setup_score (prebreakout), breakout_score, or total_score
                    total_score = (stock.get('total_score') or 
                                  stock.get('setup_score') or 
                                  stock.get('breakout_score') or 0)
                    
                    # Market cap category
                    cap = stock.get('market_cap', 0) or 0
                    if cap >= 200e9:
                        cap_cat = 'MEGA'
                    elif cap >= 10e9:
                        cap_cat = 'LARGE'
                    elif cap >= 2e9:
                        cap_cat = 'MID'
                    elif cap >= 300e6:
                        cap_cat = 'SMALL'
                    else:
                        cap_cat = 'MICRO'
                    
                    # Extract technical analysis data
                    tech = stock.get('technical_analysis', {})
                    key_metrics = stock.get('key_metrics', {})
                    
                    # Extract warnings
                    warnings_list = stock.get('warnings', [])
                    warnings_str = '|'.join(warnings_list) if warnings_list else ''
                    
                    # Get macro snapshot (from stock or batch level)
                    macro_snapshot = stock.get('macro_snapshot') or batch_macro
                    macro_snapshot_str = json.dumps(macro_snapshot) if macro_snapshot else None
                    
                    try:
                        # Try to insert new record
                        c.execute('''
                            INSERT OR IGNORE INTO imported_predictions 
                            (ticker, scan_date, scan_price, signals, sector, 
                             market_cap_value, market_cap_category, total_score, 
                             rating, source_file, imported_at,
                             industry, fundamental_score, technical_score, momentum_score,
                             volume_score, volatility, rsi, volume_ratio,
                             price_change_1w, price_change_1m, pe_ratio, warnings,
                             potential_return, confidence, scan_type, macro_snapshot)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            ticker, scan_date, price,  # Use extracted price
                            signals_str, stock.get('sector', 'Unknown'),
                            cap, cap_cat, total_score,  # Use extracted total_score
                            stock.get('rating', 'N/A'), json_file.name,
                            datetime.now().isoformat(),
                            stock.get('industry'),
                            stock.get('fundamental_score'),
                            stock.get('technical_score'),
                            stock.get('momentum_score'),
                            stock.get('volume_score'),
                            tech.get('volatility') or stock.get('volatility'),
                            tech.get('rsi') or key_metrics.get('RSI'),
                            tech.get('volume_ratio') or key_metrics.get('Volume_Ratio'),
                            tech.get('price_change_1w') or key_metrics.get('1W_Change'),
                            tech.get('price_change_1m') or key_metrics.get('1M_Change'),
                            key_metrics.get('PE_Ratio'),
                            warnings_str,
                            stock.get('potential_return'),
                            stock.get('confidence'),
                            scan_type,  # NEW: Track scan type
                            macro_snapshot_str  # NEW: Macro state at scan time
                        ))
                        
                        if c.rowcount > 0:
                            imported_count += 1
                            stocks_to_price.append((ticker, scan_date))
                        else:
                            # Update existing record with enhanced data if missing
                            c.execute('''
                                UPDATE imported_predictions 
                                SET industry = COALESCE(industry, ?),
                                    fundamental_score = COALESCE(fundamental_score, ?),
                                    technical_score = COALESCE(technical_score, ?),
                                    momentum_score = COALESCE(momentum_score, ?),
                                    volume_score = COALESCE(volume_score, ?),
                                    volatility = COALESCE(volatility, ?),
                                    rsi = COALESCE(rsi, ?),
                                    volume_ratio = COALESCE(volume_ratio, ?),
                                    price_change_1w = COALESCE(price_change_1w, ?),
                                    price_change_1m = COALESCE(price_change_1m, ?),
                                    pe_ratio = COALESCE(pe_ratio, ?),
                                    warnings = COALESCE(warnings, ?),
                                    potential_return = COALESCE(potential_return, ?),
                                    confidence = COALESCE(confidence, ?)
                                WHERE ticker = ? AND scan_date = ?
                            ''', (
                                stock.get('industry'),
                                stock.get('fundamental_score'),
                                stock.get('technical_score'),
                                stock.get('momentum_score'),
                                stock.get('volume_score'),
                                tech.get('volatility') or stock.get('volatility'),
                                tech.get('rsi') or key_metrics.get('RSI'),
                                tech.get('volume_ratio') or key_metrics.get('Volume_Ratio'),
                                tech.get('price_change_1w') or key_metrics.get('1W_Change'),
                                tech.get('price_change_1m') or key_metrics.get('1M_Change'),
                                key_metrics.get('PE_Ratio'),
                                warnings_str,
                                stock.get('potential_return'),
                                stock.get('confidence'),
                                ticker, scan_date
                            ))
                            if c.rowcount > 0:
                                updated_count += 1
                            else:
                                skipped_count += 1
                    except Exception as e:
                        error_count += 1
                        
            except Exception as e:
                error_count += 1
                continue
        
        conn.commit()
        conn.close()
        
        return {
            'imported': imported_count,
            'updated': updated_count,
            'skipped': skipped_count,
            'errors': error_count,
            'files_processed': len(json_files),
            'stocks_needing_prices': len(stocks_to_price)
        }
    
    def update_imported_prices(self, progress_callback=None):
        """Fetch current prices for imported predictions to calculate outcomes"""
        conn = sqlite3.connect(self.insights_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Get all imported predictions without current prices
        c.execute('''
            SELECT DISTINCT ticker FROM imported_predictions 
            WHERE current_price IS NULL OR return_pct IS NULL
        ''')
        
        tickers = [row['ticker'] for row in c.fetchall()]
        
        if not tickers:
            conn.close()
            return {'message': 'All prices already updated'}
        
        updated_count = 0
        error_count = 0
        
        # Batch fetch prices
        for i, ticker in enumerate(tickers):
            if progress_callback:
                progress_callback(f"Fetching {ticker}...", i / len(tickers))
            
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='5d')
                
                if not hist.empty:
                    current_price = hist['Close'].iloc[-1]
                    
                    # Update all predictions for this ticker
                    c.execute('''
                        SELECT id, scan_price FROM imported_predictions 
                        WHERE ticker = ? AND scan_price IS NOT NULL
                    ''', (ticker,))
                    
                    for row in c.fetchall():
                        scan_price = row['scan_price']
                        if scan_price and scan_price > 0:
                            return_pct = ((current_price - scan_price) / scan_price) * 100
                            is_win = calculate_outcome(return_pct)  # WIN/LOSS/EVEN thresholds
                            
                            c.execute('''
                                UPDATE imported_predictions 
                                SET current_price = ?, return_pct = ?, is_win = ?
                                WHERE id = ?
                            ''', (current_price, return_pct, is_win, row['id']))
                            
                            updated_count += 1
                            
            except Exception as e:
                error_count += 1
            
            # Small delay to avoid rate limiting
            if i % 10 == 0:
                conn.commit()
        
        conn.commit()
        conn.close()
        
        return {
            'updated': updated_count,
            'errors': error_count,
            'tickers_processed': len(tickers)
        }
    
    def recalculate_all_outcomes(self):
        """
        Recalculate all is_win values using the new WIN/LOSS/EVEN thresholds.
        Call this once to fix existing data after threshold change.
        Returns count of updated records.
        """
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        # Get all records with return_pct
        c.execute('''
            SELECT id, return_pct FROM imported_predictions 
            WHERE return_pct IS NOT NULL
        ''')
        
        updated = 0
        for row in c.fetchall():
            return_pct = row[1]
            new_is_win = calculate_outcome(return_pct)
            
            c.execute('''
                UPDATE imported_predictions 
                SET is_win = ?
                WHERE id = ?
            ''', (new_is_win, row[0]))
            updated += 1
        
        conn.commit()
        conn.close()
        
        return updated
    
    def get_imported_with_outcomes(self):
        """Get imported predictions that have price outcomes"""
        conn = sqlite3.connect(self.insights_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        c.execute('''
            SELECT * FROM imported_predictions 
            WHERE current_price IS NOT NULL AND return_pct IS NOT NULL
        ''')
        
        results = [dict(row) for row in c.fetchall()]
        conn.close()
        
        return results
    
    def import_tracker_predictions(self, progress_callback=None):
        """
        Import predictions from predictions.db (recent scans) into imported_predictions.
        This ensures recent scans are persisted and show up in scan history.
        """
        if not self.predictions_db.exists():
            return {'message': 'No predictions.db found'}
        
        # Read from predictions.db
        conn_pred = sqlite3.connect(self.predictions_db)
        conn_pred.row_factory = sqlite3.Row
        c_pred = conn_pred.cursor()
        
        c_pred.execute('''
            SELECT * FROM predictions
            ORDER BY scan_date DESC
        ''')
        predictions = [dict(row) for row in c_pred.fetchall()]
        conn_pred.close()
        
        if not predictions:
            return {'message': 'No predictions to import'}
        
        # Insert into imported_predictions
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        imported_count = 0
        updated_count = 0
        skipped_count = 0
        
        for pred in predictions:
            if progress_callback:
                progress_callback(f"Importing {pred['ticker']}...", imported_count / len(predictions))
            
            ticker = pred.get('ticker', '')
            scan_date = pred.get('scan_date', '')
            
            if not ticker or not scan_date:
                skipped_count += 1
                continue
            
            # Parse signals from JSON if needed
            signals_raw = pred.get('signals', '')
            if signals_raw and signals_raw.startswith('['):
                try:
                    signals_list = json.loads(signals_raw)
                    # Normalize each signal
                    normalized = [normalize_signal(s) for s in signals_list]
                    signals_str = '|'.join(normalized)
                except:
                    signals_str = signals_raw
            else:
                signals_str = signals_raw
            
            # Calculate outcome if prices available
            scan_price = pred.get('scan_price')
            price_1m = pred.get('price_1m')
            price_1w = pred.get('price_1w')
            
            # Use 1-month price if available, otherwise 1-week
            current_price = price_1m or price_1w or pred.get('current_price')
            return_pct = None
            is_win = None
            
            if scan_price and current_price and scan_price > 0:
                return_pct = ((current_price - scan_price) / scan_price) * 100
                is_win = calculate_outcome(return_pct)  # WIN/LOSS/EVEN thresholds
            
            # Market cap category
            cap_str = pred.get('market_cap', '')
            if isinstance(cap_str, str):
                cap_cat = cap_str.upper() if cap_str else 'UNKNOWN'
            else:
                cap_cat = 'UNKNOWN'
            
            try:
                # Check if already exists
                c.execute('''
                    SELECT id FROM imported_predictions 
                    WHERE ticker = ? AND scan_date = ?
                ''', (ticker, scan_date))
                
                existing = c.fetchone()
                
                # Extract criteria_met and convert to JSON string
                criteria_met = pred.get('criteria_met', [])
                if isinstance(criteria_met, list):
                    criteria_met_str = json.dumps(criteria_met) if criteria_met else None
                else:
                    criteria_met_str = criteria_met  # Already a string
                
                if existing:
                    # Update existing record with latest prices and technical data
                    if current_price is not None:
                        c.execute('''
                            UPDATE imported_predictions 
                            SET current_price = ?, return_pct = ?, is_win = ?,
                                signals = ?, ml_score = ?,
                                rsi = COALESCE(?, rsi),
                                volatility = COALESCE(?, volatility),
                                volume_ratio = COALESCE(?, volume_ratio),
                                industry = COALESCE(?, industry),
                                criteria_met = COALESCE(?, criteria_met)
                            WHERE ticker = ? AND scan_date = ?
                        ''', (current_price, return_pct, is_win, signals_str, 
                              pred.get('ml_score'),
                              pred.get('rsi'), pred.get('volatility'),
                              pred.get('volume_ratio'), pred.get('industry'),
                              criteria_met_str,
                              ticker, scan_date))
                        updated_count += 1
                    else:
                        skipped_count += 1
                else:
                    # Insert new record with technical data
                    c.execute('''
                        INSERT INTO imported_predictions 
                        (ticker, scan_date, scan_price, signals, sector, 
                         market_cap_category, total_score, rating, source_file, 
                         imported_at, current_price, return_pct, is_win, ml_score,
                         rsi, volatility, volume_ratio, industry, scan_type, criteria_met)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        ticker, scan_date, scan_price, signals_str,
                        pred.get('sector', 'Unknown'), cap_cat,
                        pred.get('breakout_score', 0), pred.get('verdict', 'N/A'),
                        'tracker', datetime.now().isoformat(),
                        current_price, return_pct, is_win, pred.get('ml_score'),
                        pred.get('rsi'), pred.get('volatility'),
                        pred.get('volume_ratio'), pred.get('industry'),
                        pred.get('scan_type', 'scan'),  # Default to 'scan' from tracker
                        criteria_met_str
                    ))
                    imported_count += 1
                    
            except Exception as e:
                skipped_count += 1
        
        conn.commit()
        conn.close()
        
        return {
            'imported': imported_count,
            'updated': updated_count,
            'skipped': skipped_count,
            'total_processed': len(predictions)
        }
    
    def get_all_predictions(self):
        """Pull ALL prediction data from the main database"""
        if not self.predictions_db.exists():
            return []
        
        conn = sqlite3.connect(self.predictions_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        c.execute('''
            SELECT p.*, b.source_type, b.requested_by, b.scan_datetime
            FROM predictions p
            LEFT JOIN batches b ON p.batch_id = b.id
            ORDER BY p.scan_date DESC
        ''')
        
        predictions = [dict(row) for row in c.fetchall()]
        conn.close()
        
        return predictions
    
    def get_predictions_with_outcomes(self):
        """Get only predictions that have price outcomes, including peak data"""
        predictions = self.get_all_predictions()
        
        with_outcomes = []
        for p in predictions:
            # Has 1 week outcome?
            has_1w = p.get('price_1w') is not None and p.get('correct_1w') is not None
            # Has 1 month outcome?
            has_1m = p.get('price_1m') is not None and p.get('correct_1m') is not None
            
            if has_1w or has_1m:
                # Calculate returns
                if p.get('scan_price') and p['scan_price'] > 0:
                    if p.get('price_1w'):
                        p['return_1w'] = ((p['price_1w'] - p['scan_price']) / p['scan_price']) * 100
                    if p.get('price_1m'):
                        p['return_1m'] = ((p['price_1m'] - p['scan_price']) / p['scan_price']) * 100
                
                with_outcomes.append(p)
        
        # ALSO include imported predictions with outcomes
        imported = self.get_imported_with_outcomes()
        for imp in imported:
            # Convert imported format to match predictions format
            # Include ALL technical fields for comprehensive ML learning
            
            # Parse criteria_met from JSON if stored
            criteria_met = imp.get('criteria_met')
            if isinstance(criteria_met, str) and criteria_met:
                try:
                    criteria_met = json.loads(criteria_met)
                except:
                    criteria_met = []
            
            pred = {
                'ticker': imp['ticker'],
                'scan_date': imp['scan_date'],
                'scan_price': imp['scan_price'],
                'signals': imp['signals'],
                'sector': imp['sector'],
                'market_cap': imp['market_cap_category'],
                'correct_1m': imp['is_win'],
                'return_1m': imp['return_pct'],
                'return_1w': imp.get('return_pct'),  # Use same return for 1w if only 1m available
                'price_1m': imp['current_price'],
                'source': 'imported',
                'scan_type': imp.get('scan_type', 'unknown'),  # NEW: Include scan type
                'criteria_met': criteria_met or [],  # NEW: Include criteria met
                'macro_snapshot': imp.get('macro_snapshot'),  # NEW: Macro state at scan time
                # Enhanced technical fields for ML learning
                'industry': imp.get('industry'),
                'fundamental_score': imp.get('fundamental_score'),
                'technical_score': imp.get('technical_score'),
                'momentum_score': imp.get('momentum_score'),
                'volume_score': imp.get('volume_score'),
                'volatility': imp.get('volatility'),
                'rsi': imp.get('rsi'),
                'volume_ratio': imp.get('volume_ratio'),
                'price_change_1w': imp.get('price_change_1w'),
                'price_change_1m': imp.get('price_change_1m'),
                'pe_ratio': imp.get('pe_ratio'),
            }
            with_outcomes.append(pred)
        
        return with_outcomes
    
    def parse_signals(self, signals_str):
        """Parse signals string into list of individual signals"""
        if not signals_str:
            return []
        
        # Handle JSON format
        if signals_str.startswith('['):
            try:
                return json.loads(signals_str)
            except:
                pass
        
        # Handle pipe-separated format
        if '|' in signals_str:
            return [s.strip() for s in signals_str.split('|') if s.strip()]
        
        # Handle comma-separated
        if ',' in signals_str:
            return [s.strip() for s in signals_str.split(',') if s.strip()]
        
        return [signals_str]
    
    def analyze_signals(self):
        """
        LAYER 1 CORE: Analyze which signals correlate with wins
        Returns dict of signal -> performance stats
        Now includes PEAK-BASED outcomes (maximum gain within timeframe)
        """
        # Auto-import tracker predictions to ensure recent scans are included
        self.import_tracker_predictions()
        
        predictions = self.get_predictions_with_outcomes()
        
        if not predictions:
            return {'error': 'No predictions with outcomes yet. Update prices in Tracker first.'}
        
        signal_stats = defaultdict(lambda: {
            'times_seen': 0,
            # Endpoint-based (traditional)
            'wins_1w': 0, 'losses_1w': 0, 'neutral_1w': 0,
            'wins_1m': 0, 'losses_1m': 0, 'neutral_1m': 0,
            'returns_1w': [], 'returns_1m': [],
            # Peak-based (new - did it EVER hit target?)
            'peak_wins_1w': 0, 'peak_wins_1m': 0,
            'max_gains_1w': [], 'max_gains_1m': [],
            'days_to_peak_1w': [], 'days_to_peak_1m': [],
            'drawdowns_1m': [],  # How much it fell from peak to end
            'tickers': []
        })
        
        for pred in predictions:
            signals = self.parse_signals(pred.get('signals', ''))
            
            for signal in signals:
                signal = signal.strip()
                if not signal:
                    continue
                
                # NORMALIZE the signal to a general pattern
                normalized = normalize_signal(signal)
                
                stats = signal_stats[normalized]
                stats['times_seen'] += 1
                stats['tickers'].append(pred.get('ticker', '?'))
                
                # 1 week outcomes (endpoint)
                if pred.get('correct_1w') is not None:
                    if pred['correct_1w'] == 1:
                        stats['wins_1w'] += 1
                    elif pred['correct_1w'] == 0:
                        stats['losses_1w'] += 1
                    else:
                        stats['neutral_1w'] += 1
                
                if pred.get('return_1w') is not None:
                    stats['returns_1w'].append(pred['return_1w'])
                
                # 1 week PEAK outcomes
                if pred.get('max_gain_1w') is not None:
                    stats['max_gains_1w'].append(pred['max_gain_1w'])
                    if pred['max_gain_1w'] >= 2:  # Peak was a win
                        stats['peak_wins_1w'] += 1
                    if pred.get('days_to_peak_1w') is not None:
                        stats['days_to_peak_1w'].append(pred['days_to_peak_1w'])
                
                # 1 month outcomes (endpoint)
                if pred.get('correct_1m') is not None:
                    if pred['correct_1m'] == 1:
                        stats['wins_1m'] += 1
                    elif pred['correct_1m'] == 0:
                        stats['losses_1m'] += 1
                    else:
                        stats['neutral_1m'] += 1
                
                if pred.get('return_1m') is not None:
                    stats['returns_1m'].append(pred['return_1m'])
                
                # 1 month PEAK outcomes
                if pred.get('max_gain_1m') is not None:
                    stats['max_gains_1m'].append(pred['max_gain_1m'])
                    if pred['max_gain_1m'] >= 2:  # Peak was a win
                        stats['peak_wins_1m'] += 1
                    if pred.get('days_to_peak_1m') is not None:
                        stats['days_to_peak_1m'].append(pred['days_to_peak_1m'])
                    if pred.get('peak_drawdown_1m') is not None:
                        stats['drawdowns_1m'].append(pred['peak_drawdown_1m'])
        
        # Calculate win rates and averages
        results = {}
        for signal, stats in signal_stats.items():
            total_1w = stats['wins_1w'] + stats['losses_1w']
            total_1m = stats['wins_1m'] + stats['losses_1m']
            
            # Peak sample sizes (how many have peak data)
            peak_samples_1w = len(stats['max_gains_1w'])
            peak_samples_1m = len(stats['max_gains_1m'])
            
            results[signal] = {
                'times_seen': stats['times_seen'],
                # Endpoint stats (traditional)
                'win_rate_1w': (stats['wins_1w'] / total_1w * 100) if total_1w > 0 else None,
                'win_rate_1m': (stats['wins_1m'] / total_1m * 100) if total_1m > 0 else None,
                'avg_return_1w': sum(stats['returns_1w']) / len(stats['returns_1w']) if stats['returns_1w'] else None,
                'avg_return_1m': sum(stats['returns_1m']) / len(stats['returns_1m']) if stats['returns_1m'] else None,
                'sample_size_1w': total_1w,
                'sample_size_1m': total_1m,
                'wins_1w': stats['wins_1w'],
                'losses_1w': stats['losses_1w'],
                'wins_1m': stats['wins_1m'],
                'losses_1m': stats['losses_1m'],
                # PEAK stats (new - "opportunity" rate)
                'peak_win_rate_1w': (stats['peak_wins_1w'] / peak_samples_1w * 100) if peak_samples_1w > 0 else None,
                'peak_win_rate_1m': (stats['peak_wins_1m'] / peak_samples_1m * 100) if peak_samples_1m > 0 else None,
                'avg_max_gain_1w': sum(stats['max_gains_1w']) / len(stats['max_gains_1w']) if stats['max_gains_1w'] else None,
                'avg_max_gain_1m': sum(stats['max_gains_1m']) / len(stats['max_gains_1m']) if stats['max_gains_1m'] else None,
                'avg_days_to_peak_1w': sum(stats['days_to_peak_1w']) / len(stats['days_to_peak_1w']) if stats['days_to_peak_1w'] else None,
                'avg_days_to_peak_1m': sum(stats['days_to_peak_1m']) / len(stats['days_to_peak_1m']) if stats['days_to_peak_1m'] else None,
                'avg_drawdown_1m': sum(stats['drawdowns_1m']) / len(stats['drawdowns_1m']) if stats['drawdowns_1m'] else None,
                'peak_samples_1w': peak_samples_1w,
                'peak_samples_1m': peak_samples_1m,
            }
        
        # Save to insights database
        self.save_signal_performance(results)
        
        return results
    
    def analyze_signals_by_scan_type(self):
        """
        Analyze signal performance SEPARATELY for each scan type.
        Returns dict: scan_type -> signal -> performance stats
        
        This lets ML learn that "Volume Surge" might work 70% in breakout scans
        but only 45% in pre-breakout scans.
        """
        predictions = self.get_predictions_with_outcomes()
        
        if not predictions:
            return {'error': 'No predictions with outcomes yet.'}
        
        # Structure: scan_type -> signal -> stats
        stats_by_type = defaultdict(lambda: defaultdict(lambda: {
            'times_seen': 0, 'wins': 0, 'losses': 0, 'returns': []
        }))
        
        for pred in predictions:
            scan_type = pred.get('scan_type', 'unknown')
            signals = self.parse_signals(pred.get('signals', ''))
            
            for signal in signals:
                signal = signal.strip()
                if not signal:
                    continue
                
                normalized = normalize_signal(signal)
                stats = stats_by_type[scan_type][normalized]
                stats['times_seen'] += 1
                
                # Track outcome
                if pred.get('correct_1m') is not None:
                    if pred['correct_1m'] == 1:
                        stats['wins'] += 1
                    elif pred['correct_1m'] == 0:
                        stats['losses'] += 1
                
                if pred.get('return_1m') is not None:
                    stats['returns'].append(pred['return_1m'])
        
        # Calculate win rates per scan type
        results = {}
        for scan_type, signals in stats_by_type.items():
            results[scan_type] = {}
            for signal, stats in signals.items():
                total = stats['wins'] + stats['losses']
                results[scan_type][signal] = {
                    'times_seen': stats['times_seen'],
                    'win_rate': (stats['wins'] / total * 100) if total > 0 else None,
                    'avg_return': sum(stats['returns']) / len(stats['returns']) if stats['returns'] else None,
                    'sample_size': total,
                    'wins': stats['wins'],
                    'losses': stats['losses']
                }
        
        return results
    
    def get_scan_type_summary(self):
        """Get summary of predictions by scan type"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        c.execute('''
            SELECT scan_type, 
                   COUNT(*) as total,
                   SUM(CASE WHEN is_win = 1 THEN 1 ELSE 0 END) as wins,
                   SUM(CASE WHEN is_win = 0 THEN 1 ELSE 0 END) as losses,
                   SUM(CASE WHEN is_win IS NULL AND return_pct IS NOT NULL THEN 1 ELSE 0 END) as even,
                   AVG(return_pct) as avg_return
            FROM imported_predictions
            WHERE return_pct IS NOT NULL
            GROUP BY scan_type
        ''')
        
        results = {}
        for row in c.fetchall():
            scan_type = row[0] or 'unknown'
            total_decided = (row[2] or 0) + (row[3] or 0)
            results[scan_type] = {
                'total': row[1],
                'wins': row[2] or 0,
                'losses': row[3] or 0,
                'even': row[4] or 0,
                'avg_return': row[5],
                'win_rate': (row[2] / total_decided * 100) if total_decided > 0 else None
            }
        
        conn.close()
        return results

    def analyze_criteria_performance(self, min_samples=5):
        """
        Analyze which specific criteria combinations lead to best outcomes.
        This enables learning patterns like 'bollinger_squeeze + quiet_volume = 80% win rate'
        """
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        # Get all predictions with criteria_met and outcomes
        c.execute('''
            SELECT criteria_met, return_pct, is_win, scan_type
            FROM imported_predictions
            WHERE criteria_met IS NOT NULL 
              AND criteria_met != '[]'
              AND return_pct IS NOT NULL
        ''')
        
        # Track performance by individual criteria and by pairs
        individual_stats = defaultdict(lambda: {'wins': 0, 'losses': 0, 'even': 0, 'returns': []})
        pair_stats = defaultdict(lambda: {'wins': 0, 'losses': 0, 'even': 0, 'returns': []})
        
        for row in c.fetchall():
            criteria_json, return_pct, is_win, scan_type = row
            
            try:
                criteria = json.loads(criteria_json) if criteria_json else []
            except:
                continue
            
            if not criteria:
                continue
            
            # Normalize criteria names (strip values for grouping)
            criteria_names = []
            for c_item in criteria:
                # Extract base criterion name (before any : or value)
                base_name = c_item.split(':')[0] if ':' in c_item else c_item
                criteria_names.append(base_name)
            
            # Track individual criteria performance
            for crit in criteria_names:
                individual_stats[crit]['returns'].append(return_pct)
                if is_win == 1:
                    individual_stats[crit]['wins'] += 1
                elif is_win == 0:
                    individual_stats[crit]['losses'] += 1
                else:
                    individual_stats[crit]['even'] += 1
            
            # Track pairs of criteria (for combo analysis)
            sorted_criteria = sorted(set(criteria_names))
            for i in range(len(sorted_criteria)):
                for j in range(i + 1, len(sorted_criteria)):
                    pair_key = f"{sorted_criteria[i]} + {sorted_criteria[j]}"
                    pair_stats[pair_key]['returns'].append(return_pct)
                    if is_win == 1:
                        pair_stats[pair_key]['wins'] += 1
                    elif is_win == 0:
                        pair_stats[pair_key]['losses'] += 1
                    else:
                        pair_stats[pair_key]['even'] += 1
        
        conn.close()
        
        # Build results with win rates
        individual_results = {}
        for crit, stats in individual_stats.items():
            total = stats['wins'] + stats['losses']
            if total >= min_samples:
                individual_results[crit] = {
                    'win_rate': (stats['wins'] / total * 100) if total > 0 else None,
                    'avg_return': sum(stats['returns']) / len(stats['returns']) if stats['returns'] else 0,
                    'wins': stats['wins'],
                    'losses': stats['losses'],
                    'even': stats['even'],
                    'total_samples': len(stats['returns'])
                }
        
        pair_results = {}
        for pair, stats in pair_stats.items():
            total = stats['wins'] + stats['losses']
            if total >= min_samples:
                pair_results[pair] = {
                    'win_rate': (stats['wins'] / total * 100) if total > 0 else None,
                    'avg_return': sum(stats['returns']) / len(stats['returns']) if stats['returns'] else 0,
                    'wins': stats['wins'],
                    'losses': stats['losses'],
                    'even': stats['even'],
                    'total_samples': len(stats['returns'])
                }
        
        # Sort by win rate
        sorted_individual = dict(sorted(individual_results.items(), 
                                         key=lambda x: x[1]['win_rate'] or 0, reverse=True))
        sorted_pairs = dict(sorted(pair_results.items(), 
                                    key=lambda x: x[1]['win_rate'] or 0, reverse=True))
        
        return {
            'individual_criteria': sorted_individual,
            'criteria_pairs': sorted_pairs,
            'top_5_criteria': list(sorted_individual.keys())[:5],
            'top_5_pairs': list(sorted_pairs.keys())[:5]
        }

    def get_best_criteria_for_scan_type(self, scan_type, min_samples=3):
        """Find which criteria work best for a specific scan type"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        c.execute('''
            SELECT criteria_met, return_pct, is_win
            FROM imported_predictions
            WHERE criteria_met IS NOT NULL 
              AND criteria_met != '[]'
              AND return_pct IS NOT NULL
              AND scan_type = ?
        ''', (scan_type,))
        
        criteria_stats = defaultdict(lambda: {'wins': 0, 'losses': 0, 'returns': []})
        
        for row in c.fetchall():
            criteria_json, return_pct, is_win = row
            
            try:
                criteria = json.loads(criteria_json) if criteria_json else []
            except:
                continue
            
            for c_item in criteria:
                base_name = c_item.split(':')[0] if ':' in c_item else c_item
                criteria_stats[base_name]['returns'].append(return_pct)
                if is_win == 1:
                    criteria_stats[base_name]['wins'] += 1
                elif is_win == 0:
                    criteria_stats[base_name]['losses'] += 1
        
        conn.close()
        
        results = {}
        for crit, stats in criteria_stats.items():
            total = stats['wins'] + stats['losses']
            if total >= min_samples:
                results[crit] = {
                    'win_rate': (stats['wins'] / total * 100) if total > 0 else None,
                    'avg_return': sum(stats['returns']) / len(stats['returns']) if stats['returns'] else 0,
                    'wins': stats['wins'],
                    'losses': stats['losses'],
                    'samples': total
                }
        
        return dict(sorted(results.items(), key=lambda x: x[1]['win_rate'] or 0, reverse=True))

    def analyze_market_conditions(self):
        """Analyze how market conditions affect prediction accuracy"""
        predictions = self.get_predictions_with_outcomes()
        
        if not predictions:
            return {'error': 'No predictions with outcomes yet.'}
        
        condition_stats = defaultdict(lambda: defaultdict(lambda: {
            'times_seen': 0, 'wins': 0, 'losses': 0, 'returns': []
        }))
        
        for pred in predictions:
            # Skip if no outcome
            if pred.get('correct_1m') is None:
                continue
            
            is_win = pred['correct_1m'] == 1
            return_val = pred.get('return_1m', 0)
            
            # Market trend
            trend = pred.get('market_trend', 'UNKNOWN')
            condition_stats['market_trend'][trend]['times_seen'] += 1
            if is_win:
                condition_stats['market_trend'][trend]['wins'] += 1
            else:
                condition_stats['market_trend'][trend]['losses'] += 1
            condition_stats['market_trend'][trend]['returns'].append(return_val)
            
            # Sector
            sector = pred.get('sector', 'UNKNOWN')
            condition_stats['sector'][sector]['times_seen'] += 1
            if is_win:
                condition_stats['sector'][sector]['wins'] += 1
            else:
                condition_stats['sector'][sector]['losses'] += 1
            condition_stats['sector'][sector]['returns'].append(return_val)
            
            # Market cap
            cap = pred.get('market_cap', 'UNKNOWN')
            condition_stats['market_cap'][cap]['times_seen'] += 1
            if is_win:
                condition_stats['market_cap'][cap]['wins'] += 1
            else:
                condition_stats['market_cap'][cap]['losses'] += 1
            condition_stats['market_cap'][cap]['returns'].append(return_val)
            
            # VIX level buckets
            vix = pred.get('vix_level')
            if vix:
                if vix < 15:
                    vix_bucket = 'LOW (<15)'
                elif vix < 25:
                    vix_bucket = 'MEDIUM (15-25)'
                else:
                    vix_bucket = 'HIGH (>25)'
                
                condition_stats['vix_level'][vix_bucket]['times_seen'] += 1
                if is_win:
                    condition_stats['vix_level'][vix_bucket]['wins'] += 1
                else:
                    condition_stats['vix_level'][vix_bucket]['losses'] += 1
                condition_stats['vix_level'][vix_bucket]['returns'].append(return_val)
        
        # Calculate win rates
        results = {}
        for condition_type, values in condition_stats.items():
            results[condition_type] = {}
            for value, stats in values.items():
                total = stats['wins'] + stats['losses']
                results[condition_type][value] = {
                    'times_seen': stats['times_seen'],
                    'win_rate': (stats['wins'] / total * 100) if total > 0 else None,
                    'avg_return': sum(stats['returns']) / len(stats['returns']) if stats['returns'] else None,
                    'wins': stats['wins'],
                    'losses': stats['losses']
                }
        
        # Save to insights database
        self.save_condition_performance(results)
        
        return results
    
    def find_patterns(self):
        """
        Find winning/losing pattern combinations
        e.g., "Insider Buying + BULLISH market + Technology sector = 85% win rate"
        """
        predictions = self.get_predictions_with_outcomes()
        
        if not predictions:
            return {'error': 'No predictions with outcomes yet.'}
        
        pattern_stats = defaultdict(lambda: {
            'times_seen': 0, 'wins': 0, 'losses': 0, 
            'returns': [], 'tickers': [], 'description': ''
        })
        
        for pred in predictions:
            if pred.get('correct_1m') is None:
                continue
            
            is_win = pred['correct_1m'] == 1
            signals = self.parse_signals(pred.get('signals', ''))
            
            # Create pattern key from: top signal + market trend + sector
            top_signal = signals[0] if signals else 'No Signal'
            market = pred.get('market_trend', 'UNKNOWN')
            sector = pred.get('sector', 'UNKNOWN')
            cap = pred.get('market_cap', 'UNKNOWN')
            
            # Pattern 1: Signal + Market
            pattern_key = f"{top_signal}|{market}"
            pattern_stats[pattern_key]['times_seen'] += 1
            pattern_stats[pattern_key]['description'] = f"{top_signal} in {market} market"
            if is_win:
                pattern_stats[pattern_key]['wins'] += 1
            else:
                pattern_stats[pattern_key]['losses'] += 1
            if pred.get('return_1m'):
                pattern_stats[pattern_key]['returns'].append(pred['return_1m'])
            pattern_stats[pattern_key]['tickers'].append(pred.get('ticker'))
            
            # Pattern 2: Signal + Sector
            pattern_key2 = f"{top_signal}|{sector}"
            pattern_stats[pattern_key2]['times_seen'] += 1
            pattern_stats[pattern_key2]['description'] = f"{top_signal} in {sector}"
            if is_win:
                pattern_stats[pattern_key2]['wins'] += 1
            else:
                pattern_stats[pattern_key2]['losses'] += 1
            if pred.get('return_1m'):
                pattern_stats[pattern_key2]['returns'].append(pred['return_1m'])
            
            # Pattern 3: Market + Sector + Cap (full context)
            pattern_key3 = f"{market}|{sector}|{cap}"
            pattern_stats[pattern_key3]['times_seen'] += 1
            pattern_stats[pattern_key3]['description'] = f"{cap} cap {sector} in {market} market"
            if is_win:
                pattern_stats[pattern_key3]['wins'] += 1
            else:
                pattern_stats[pattern_key3]['losses'] += 1
            if pred.get('return_1m'):
                pattern_stats[pattern_key3]['returns'].append(pred['return_1m'])
        
        # Filter and rank patterns
        results = []
        for pattern_key, stats in pattern_stats.items():
            total = stats['wins'] + stats['losses']
            if total < 3:  # Need at least 3 samples
                continue
            
            win_rate = stats['wins'] / total * 100
            avg_return = sum(stats['returns']) / len(stats['returns']) if stats['returns'] else 0
            
            # Determine confidence based on sample size
            if total >= 20:
                confidence = 'HIGH'
            elif total >= 10:
                confidence = 'MEDIUM'
            else:
                confidence = 'LOW'
            
            results.append({
                'pattern': pattern_key,
                'description': stats['description'],
                'times_seen': stats['times_seen'],
                'wins': stats['wins'],
                'losses': stats['losses'],
                'win_rate': win_rate,
                'avg_return': avg_return,
                'confidence': confidence,
                'sample_tickers': stats['tickers'][:5]  # First 5 examples
            })
        
        # Sort by win rate (highest first)
        results.sort(key=lambda x: (x['win_rate'], x['times_seen']), reverse=True)
        
        # Save to insights database
        self.save_patterns(results)
        
        return results
    
    def analyze_signal_combinations(self):
        """
        MULTI-FACTOR ML: Analyze 2-signal and 3-signal COMBINATIONS
        This is the real learning - not just single signals, but WHAT COMBOS work.
        
        For example:
        - "Institutional Buying + Strong Momentum" = 75% win rate
        - "Volume Surge + Near 52W High + Insider Buying" = 85% win rate
        
        Returns ranked list of combos by win rate.
        """
        from itertools import combinations
        
        predictions = self.get_predictions_with_outcomes()
        
        if not predictions:
            return {'error': 'No predictions with outcomes yet.'}
        
        combo_stats = defaultdict(lambda: {
            'times_seen': 0, 'wins': 0, 'losses': 0, 
            'returns': [], 'tickers': [], 'signals': []
        })
        
        for pred in predictions:
            if pred.get('correct_1m') is None:
                continue
            
            is_win = pred['correct_1m'] == 1
            return_val = pred.get('return_1m', 0)
            ticker = pred.get('ticker', '?')
            
            # Parse and normalize signals
            raw_signals = self.parse_signals(pred.get('signals', ''))
            normalized = [normalize_signal(s.strip()) for s in raw_signals if s.strip()]
            
            # Remove duplicates and sort for consistent combo keys
            normalized = sorted(set(normalized))
            
            if len(normalized) < 2:
                continue  # Need at least 2 signals for combos
            
            # Generate 2-signal combinations
            for combo in combinations(normalized[:6], 2):  # Max 6 signals to limit combos
                combo_key = " + ".join(sorted(combo))
                stats = combo_stats[combo_key]
                stats['times_seen'] += 1
                stats['signals'] = list(combo)
                stats['tickers'].append(ticker)
                if is_win:
                    stats['wins'] += 1
                else:
                    stats['losses'] += 1
                if return_val:
                    stats['returns'].append(return_val)
            
            # Generate 3-signal combinations (if we have 3+ signals)
            if len(normalized) >= 3:
                for combo in combinations(normalized[:5], 3):  # Limit to avoid explosion
                    combo_key = " + ".join(sorted(combo))
                    stats = combo_stats[combo_key]
                    stats['times_seen'] += 1
                    stats['signals'] = list(combo)
                    stats['tickers'].append(ticker)
                    if is_win:
                        stats['wins'] += 1
                    else:
                        stats['losses'] += 1
                    if return_val:
                        stats['returns'].append(return_val)
        
        # Filter and rank combos
        results = []
        for combo_key, stats in combo_stats.items():
            total = stats['wins'] + stats['losses']
            if total < 3:  # Need at least 3 samples
                continue
            
            win_rate = stats['wins'] / total * 100
            avg_return = sum(stats['returns']) / len(stats['returns']) if stats['returns'] else 0
            
            results.append({
                'combo': combo_key,
                'signals': stats['signals'],
                'num_signals': len(stats['signals']),
                'times_seen': stats['times_seen'],
                'wins': stats['wins'],
                'losses': stats['losses'],
                'win_rate': win_rate,
                'avg_return': avg_return,
                'example_tickers': list(set(stats['tickers']))[:5]
            })
        
        # Sort by win rate, then by sample size
        results.sort(key=lambda x: (x['win_rate'], x['times_seen']), reverse=True)
        
        # Save to database
        self.save_signal_combos(results)
        
        return results
    
    def save_signal_combos(self, combo_data):
        """Save signal combination analysis to database"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        for combo in combo_data:
            signals = combo['signals']
            sig1 = signals[0] if len(signals) > 0 else None
            sig2 = signals[1] if len(signals) > 1 else None
            sig3 = signals[2] if len(signals) > 2 else None
            
            c.execute('''
                INSERT OR REPLACE INTO signal_combos 
                (combo_key, signal_1, signal_2, signal_3, num_signals,
                 times_seen, wins, losses, avg_return, win_rate, 
                 example_tickers, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                combo['combo'], sig1, sig2, sig3, combo['num_signals'],
                combo['times_seen'], combo['wins'], combo['losses'],
                combo['avg_return'], combo['win_rate'],
                ','.join(combo['example_tickers']),
                datetime.now().isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def analyze_technical_factors(self):
        """
        Analyze technical factors (RSI, volatility, momentum, etc.) to learn
        which ranges correlate with wins. This creates actionable patterns like:
        - "RSI 40-60 = 65% win rate"
        - "Low volatility (<30%) = 70% win rate"
        """
        predictions = self.get_predictions_with_outcomes()
        
        if not predictions:
            return {'error': 'No predictions with outcomes yet.'}
        
        factor_stats = defaultdict(lambda: defaultdict(lambda: {
            'times_seen': 0, 'wins': 0, 'losses': 0, 'returns': []
        }))
        
        for pred in predictions:
            if pred.get('correct_1m') is None:
                continue
            
            is_win = pred['correct_1m'] == 1
            return_val = pred.get('return_1m', 0) or 0
            
            # RSI buckets
            rsi = pred.get('rsi')
            if rsi is not None:
                if rsi < 30:
                    bucket = 'OVERSOLD (<30)'
                elif rsi < 40:
                    bucket = 'LOW (30-40)'
                elif rsi < 60:
                    bucket = 'NEUTRAL (40-60)'
                elif rsi < 70:
                    bucket = 'HIGH (60-70)'
                else:
                    bucket = 'OVERBOUGHT (>70)'
                
                factor_stats['rsi'][bucket]['times_seen'] += 1
                if is_win:
                    factor_stats['rsi'][bucket]['wins'] += 1
                else:
                    factor_stats['rsi'][bucket]['losses'] += 1
                factor_stats['rsi'][bucket]['returns'].append(return_val)
            
            # Volatility buckets
            vol = pred.get('volatility')
            if vol is not None:
                if vol < 20:
                    bucket = 'VERY_LOW (<20%)'
                elif vol < 35:
                    bucket = 'LOW (20-35%)'
                elif vol < 50:
                    bucket = 'MEDIUM (35-50%)'
                elif vol < 70:
                    bucket = 'HIGH (50-70%)'
                else:
                    bucket = 'VERY_HIGH (>70%)'
                
                factor_stats['volatility'][bucket]['times_seen'] += 1
                if is_win:
                    factor_stats['volatility'][bucket]['wins'] += 1
                else:
                    factor_stats['volatility'][bucket]['losses'] += 1
                factor_stats['volatility'][bucket]['returns'].append(return_val)
            
            # Momentum score buckets
            mom = pred.get('momentum_score')
            if mom is not None:
                if mom < 40:
                    bucket = 'WEAK (<40)'
                elif mom < 55:
                    bucket = 'NEUTRAL (40-55)'
                elif mom < 70:
                    bucket = 'GOOD (55-70)'
                else:
                    bucket = 'STRONG (>70)'
                
                factor_stats['momentum_score'][bucket]['times_seen'] += 1
                if is_win:
                    factor_stats['momentum_score'][bucket]['wins'] += 1
                else:
                    factor_stats['momentum_score'][bucket]['losses'] += 1
                factor_stats['momentum_score'][bucket]['returns'].append(return_val)
            
            # Technical score buckets
            tech = pred.get('technical_score')
            if tech is not None:
                if tech < 40:
                    bucket = 'WEAK (<40)'
                elif tech < 55:
                    bucket = 'NEUTRAL (40-55)'
                elif tech < 70:
                    bucket = 'GOOD (55-70)'
                else:
                    bucket = 'STRONG (>70)'
                
                factor_stats['technical_score'][bucket]['times_seen'] += 1
                if is_win:
                    factor_stats['technical_score'][bucket]['wins'] += 1
                else:
                    factor_stats['technical_score'][bucket]['losses'] += 1
                factor_stats['technical_score'][bucket]['returns'].append(return_val)
            
            # Volume ratio buckets
            vol_ratio = pred.get('volume_ratio')
            if vol_ratio is not None:
                if vol_ratio < 0.5:
                    bucket = 'VERY_LOW (<0.5x)'
                elif vol_ratio < 1.0:
                    bucket = 'BELOW_AVG (0.5-1x)'
                elif vol_ratio < 1.5:
                    bucket = 'NORMAL (1-1.5x)'
                elif vol_ratio < 2.5:
                    bucket = 'ELEVATED (1.5-2.5x)'
                else:
                    bucket = 'HIGH (>2.5x)'
                
                factor_stats['volume_ratio'][bucket]['times_seen'] += 1
                if is_win:
                    factor_stats['volume_ratio'][bucket]['wins'] += 1
                else:
                    factor_stats['volume_ratio'][bucket]['losses'] += 1
                factor_stats['volume_ratio'][bucket]['returns'].append(return_val)
            
            # 1-week price change momentum
            chg_1w = pred.get('price_change_1w')
            if chg_1w is not None:
                if chg_1w < -5:
                    bucket = 'DOWN_BIG (<-5%)'
                elif chg_1w < 0:
                    bucket = 'DOWN_SMALL (-5% to 0)'
                elif chg_1w < 5:
                    bucket = 'UP_SMALL (0 to 5%)'
                else:
                    bucket = 'UP_BIG (>5%)'
                
                factor_stats['price_change_1w'][bucket]['times_seen'] += 1
                if is_win:
                    factor_stats['price_change_1w'][bucket]['wins'] += 1
                else:
                    factor_stats['price_change_1w'][bucket]['losses'] += 1
                factor_stats['price_change_1w'][bucket]['returns'].append(return_val)
            
            # Industry (if available)
            industry = pred.get('industry')
            if industry:
                factor_stats['industry'][industry]['times_seen'] += 1
                if is_win:
                    factor_stats['industry'][industry]['wins'] += 1
                else:
                    factor_stats['industry'][industry]['losses'] += 1
                factor_stats['industry'][industry]['returns'].append(return_val)
        
        # Calculate win rates and save
        results = {}
        for factor_type, buckets in factor_stats.items():
            results[factor_type] = {}
            for bucket, stats in buckets.items():
                total = stats['wins'] + stats['losses']
                if total < 3:  # Need at least 3 samples
                    continue
                results[factor_type][bucket] = {
                    'times_seen': stats['times_seen'],
                    'wins': stats['wins'],
                    'losses': stats['losses'],
                    'win_rate': (stats['wins'] / total * 100) if total > 0 else 0,
                    'avg_return': sum(stats['returns']) / len(stats['returns']) if stats['returns'] else 0
                }
        
        # Save to database
        self.save_technical_factors(results)
        
        return results
    
    def save_technical_factors(self, factor_data):
        """Save technical factor performance to database"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        for factor_type, buckets in factor_data.items():
            for bucket, stats in buckets.items():
                c.execute('''
                    INSERT OR REPLACE INTO technical_factor_performance 
                    (factor_type, factor_bucket, times_seen, wins, losses, 
                     avg_return, win_rate, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    factor_type, bucket,
                    stats['times_seen'], stats['wins'], stats['losses'],
                    stats['avg_return'], stats['win_rate'],
                    datetime.now().isoformat()
                ))
        
        conn.commit()
        conn.close()
    
    def analyze_signal_timing(self, progress_callback=None):
        """
        Analyze how long it takes for signals to hit targets (+5%, +10%, peak).
        Uses yfinance to get daily price history and calculate timing metrics.
        
        This learns:
        - Average days to hit +5% for each signal
        - Average days to hit +10% for each signal
        - Average days to reach peak
        - What % of picks hit target within 7/14/30 days
        - Typical drawdown before recovery
        """
        import yfinance as yf
        from datetime import datetime, timedelta
        
        conn = sqlite3.connect(self.insights_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Get predictions that are old enough to have timing data (at least 14 days old)
        c.execute('''
            SELECT DISTINCT ticker, scan_date, scan_price, signals
            FROM imported_predictions
            WHERE scan_date IS NOT NULL 
            AND scan_price > 0
            AND julianday('now') - julianday(scan_date) >= 14
            ORDER BY scan_date DESC
            LIMIT 500
        ''')
        
        predictions = c.fetchall()
        
        if not predictions:
            conn.close()
            return {'error': 'No predictions old enough for timing analysis (need 14+ days)'}
        
        # Track timing stats per signal
        signal_timing = defaultdict(lambda: {
            'times_analyzed': 0,
            'days_to_5pct': [],
            'days_to_10pct': [],
            'days_to_peak': [],
            'hit_5pct_in_7d': 0,
            'hit_5pct_in_14d': 0,
            'hit_10pct_in_14d': 0,
            'hit_10pct_in_30d': 0,
            'peak_returns': [],
            'max_drawdowns': []
        })
        
        # Track per-prediction timing
        prediction_timing = []
        
        analyzed = 0
        for i, pred in enumerate(predictions):
            if progress_callback:
                progress_callback(f"Analyzing timing for {pred['ticker']}...", i / len(predictions))
            
            ticker = pred['ticker']
            scan_date = pred['scan_date']
            scan_price = pred['scan_price']
            signals_str = pred['signals'] or ''
            
            # Parse signals
            signals = [normalize_signal(s) for s in signals_str.split('|') if s.strip()]
            
            if not signals or scan_price <= 0:
                continue
            
            # Get daily price history from scan date
            try:
                start_date = datetime.strptime(scan_date, '%Y-%m-%d')
                end_date = min(start_date + timedelta(days=45), datetime.now())
                
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if hist.empty or len(hist) < 5:
                    continue
                
                # Calculate daily returns from scan price
                days_to_5pct = None
                days_to_10pct = None
                days_to_peak = None
                peak_price = scan_price
                peak_day = 0
                max_drawdown = 0
                drawdown_day = 0
                min_price = scan_price
                
                for day_idx, (date, row) in enumerate(hist.iterrows()):
                    close = row['Close']
                    return_pct = ((close / scan_price) - 1) * 100
                    
                    # Track peak
                    if close > peak_price:
                        peak_price = close
                        peak_day = day_idx
                    
                    # Track drawdown (lowest point from scan price)
                    if close < min_price:
                        min_price = close
                        drawdown_day = day_idx
                        max_drawdown = ((min_price / scan_price) - 1) * 100
                    
                    # Check if hit targets
                    if days_to_5pct is None and return_pct >= 5:
                        days_to_5pct = day_idx
                    if days_to_10pct is None and return_pct >= 10:
                        days_to_10pct = day_idx
                
                days_to_peak = peak_day
                peak_return = ((peak_price / scan_price) - 1) * 100
                
                # Save prediction timing
                timing_record = {
                    'ticker': ticker,
                    'scan_date': scan_date,
                    'scan_price': scan_price,
                    'signals': signals_str,
                    'days_to_5pct': days_to_5pct,
                    'days_to_10pct': days_to_10pct,
                    'days_to_peak': days_to_peak,
                    'peak_price': peak_price,
                    'peak_return': peak_return,
                    'max_drawdown': max_drawdown,
                    'drawdown_day': drawdown_day
                }
                prediction_timing.append(timing_record)
                
                # Aggregate by signal
                for sig in signals:
                    signal_timing[sig]['times_analyzed'] += 1
                    
                    if days_to_5pct is not None:
                        signal_timing[sig]['days_to_5pct'].append(days_to_5pct)
                        if days_to_5pct <= 7:
                            signal_timing[sig]['hit_5pct_in_7d'] += 1
                        if days_to_5pct <= 14:
                            signal_timing[sig]['hit_5pct_in_14d'] += 1
                    
                    if days_to_10pct is not None:
                        signal_timing[sig]['days_to_10pct'].append(days_to_10pct)
                        if days_to_10pct <= 14:
                            signal_timing[sig]['hit_10pct_in_14d'] += 1
                        if days_to_10pct <= 30:
                            signal_timing[sig]['hit_10pct_in_30d'] += 1
                    
                    signal_timing[sig]['days_to_peak'].append(days_to_peak)
                    signal_timing[sig]['peak_returns'].append(peak_return)
                    signal_timing[sig]['max_drawdowns'].append(max_drawdown)
                
                analyzed += 1
                
            except Exception as e:
                continue  # Skip problematic tickers
        
        # Save results to database
        self.save_timing_data(signal_timing, prediction_timing)
        
        conn.close()
        
        return {
            'analyzed': analyzed,
            'signals_tracked': len(signal_timing),
            'signal_timing': dict(signal_timing)
        }
    
    def save_timing_data(self, signal_timing, prediction_timing):
        """Save timing analysis results to database"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        # Save signal timing summaries
        for signal, stats in signal_timing.items():
            times = stats['times_analyzed']
            if times < 3:
                continue  # Need minimum samples
            
            avg_days_5pct = sum(stats['days_to_5pct']) / len(stats['days_to_5pct']) if stats['days_to_5pct'] else None
            avg_days_10pct = sum(stats['days_to_10pct']) / len(stats['days_to_10pct']) if stats['days_to_10pct'] else None
            avg_days_peak = sum(stats['days_to_peak']) / len(stats['days_to_peak']) if stats['days_to_peak'] else None
            avg_peak_return = sum(stats['peak_returns']) / len(stats['peak_returns']) if stats['peak_returns'] else None
            avg_drawdown = sum(stats['max_drawdowns']) / len(stats['max_drawdowns']) if stats['max_drawdowns'] else None
            
            pct_5pct_7d = (stats['hit_5pct_in_7d'] / times * 100) if times > 0 else 0
            pct_5pct_14d = (stats['hit_5pct_in_14d'] / times * 100) if times > 0 else 0
            pct_10pct_14d = (stats['hit_10pct_in_14d'] / times * 100) if times > 0 else 0
            pct_10pct_30d = (stats['hit_10pct_in_30d'] / times * 100) if times > 0 else 0
            
            # Determine typical range
            if avg_days_5pct:
                if avg_days_5pct <= 5:
                    typical_range = "FAST (3-5 days)"
                elif avg_days_5pct <= 10:
                    typical_range = "MODERATE (7-10 days)"
                elif avg_days_5pct <= 20:
                    typical_range = "SLOW (14-20 days)"
                else:
                    typical_range = "VERY SLOW (20+ days)"
            else:
                typical_range = "RARELY HITS TARGET"
            
            c.execute('''
                INSERT OR REPLACE INTO signal_timing
                (signal_name, times_analyzed, avg_days_to_5pct, avg_days_to_10pct, 
                 avg_days_to_peak, pct_hit_5pct_in_7d, pct_hit_5pct_in_14d,
                 pct_hit_10pct_in_14d, pct_hit_10pct_in_30d, avg_peak_return,
                 avg_max_drawdown, typical_range_days, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                signal, times, avg_days_5pct, avg_days_10pct, avg_days_peak,
                pct_5pct_7d, pct_5pct_14d, pct_10pct_14d, pct_10pct_30d,
                avg_peak_return, avg_drawdown, typical_range, datetime.now().isoformat()
            ))
        
        # Save individual prediction timing records
        for record in prediction_timing:
            c.execute('''
                INSERT OR REPLACE INTO prediction_timing
                (ticker, scan_date, scan_price, signals, days_to_5pct, days_to_10pct,
                 days_to_peak, peak_price, peak_return, max_drawdown, drawdown_day, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                record['ticker'], record['scan_date'], record['scan_price'],
                record['signals'], record['days_to_5pct'], record['days_to_10pct'],
                record['days_to_peak'], record['peak_price'], record['peak_return'],
                record['max_drawdown'], record['drawdown_day'], datetime.now().isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def get_scan_history(self):
        """Get list of all scan dates with stock counts for UI drill-down"""
        conn = sqlite3.connect(self.insights_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Get scan dates from imported_predictions
        c.execute('''
            SELECT scan_date, COUNT(*) as stock_count, 
                   SUM(is_win) as wins, AVG(return_pct) as avg_return,
                   source_file
            FROM imported_predictions
            WHERE scan_date IS NOT NULL
            GROUP BY scan_date
            ORDER BY scan_date DESC
        ''')
        
        results = []
        for row in c.fetchall():
            total = row['stock_count']
            wins = row['wins'] or 0
            results.append({
                'scan_date': row['scan_date'],
                'stock_count': total,
                'wins': wins,
                'win_rate': (wins / total * 100) if total > 0 else 0,
                'avg_return': row['avg_return'] or 0,
                'source': row['source_file']
            })
        
        conn.close()
        return results
    
    def get_stocks_for_scan(self, scan_date):
        """Get all stocks from a specific scan date for drill-down"""
        conn = sqlite3.connect(self.insights_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        c.execute('''
            SELECT ticker, scan_price, current_price, return_pct, is_win,
                   signals, sector, market_cap_category, rating, total_score,
                   macro_snapshot, scan_type
            FROM imported_predictions
            WHERE scan_date = ?
            ORDER BY return_pct DESC
        ''', (scan_date,))
        
        results = [dict(row) for row in c.fetchall()]
        conn.close()
        return results
    
    def get_stock_detail(self, ticker, scan_date=None):
        """Get detailed info for a specific stock - for drill-down panel"""
        conn = sqlite3.connect(self.insights_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        if scan_date:
            c.execute('''
                SELECT * FROM imported_predictions
                WHERE ticker = ? AND scan_date = ?
            ''', (ticker, scan_date))
        else:
            c.execute('''
                SELECT * FROM imported_predictions
                WHERE ticker = ?
                ORDER BY scan_date DESC LIMIT 1
            ''', (ticker,))
        
        row = c.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return None

    def save_signal_performance(self, signal_data):
        """Save signal analysis to insights database"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        for signal, stats in signal_data.items():
            c.execute('''
                INSERT OR REPLACE INTO signal_performance 
                (signal_name, times_seen, wins_1w, wins_1m, losses_1w, losses_1m,
                 avg_return_1w, avg_return_1m, win_rate_1w, win_rate_1m, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                signal, stats['times_seen'],
                stats['wins_1w'], stats['wins_1m'],
                stats['losses_1w'], stats['losses_1m'],
                stats['avg_return_1w'], stats['avg_return_1m'],
                stats['win_rate_1w'], stats['win_rate_1m'],
                datetime.now().isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def save_condition_performance(self, condition_data):
        """Save market condition analysis to insights database"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        for cond_type, values in condition_data.items():
            for value, stats in values.items():
                c.execute('''
                    INSERT OR REPLACE INTO market_condition_performance 
                    (condition_type, condition_value, times_seen, wins, losses,
                     avg_return, win_rate, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    cond_type, value, stats['times_seen'],
                    stats['wins'], stats['losses'],
                    stats['avg_return'], stats['win_rate'],
                    datetime.now().isoformat()
                ))
        
        conn.commit()
        conn.close()
    
    def save_patterns(self, patterns):
        """Save pattern analysis to insights database"""
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        for p in patterns:
            c.execute('''
                INSERT OR REPLACE INTO pattern_combinations 
                (pattern_hash, pattern_description, times_seen, wins, losses,
                 avg_return, win_rate, confidence, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                p['pattern'], p['description'], p['times_seen'],
                p['wins'], p['losses'], p['avg_return'],
                p['win_rate'], p['confidence'],
                datetime.now().isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def get_weight_suggestions(self):
        """
        Based on signal performance, suggest weight adjustments
        This is prep for Layer 3
        """
        conn = sqlite3.connect(self.insights_db)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        c.execute('''
            SELECT * FROM signal_performance 
            WHERE times_seen >= 5 AND win_rate_1m IS NOT NULL
            ORDER BY win_rate_1m DESC
        ''')
        
        signals = [dict(row) for row in c.fetchall()]
        conn.close()
        
        suggestions = []
        
        # Current weights (from scout_simple.py)
        current_weights = {
            'Volume Surge': 25,
            'Near 52W High': 20,
            'Strong Momentum': 25,
            'MA Cross': 15,
            'Insider Buying': 30,
            'High Short': 25,
            'RSI Oversold': 15,
            'Analyst Target': 15,
        }
        
        for sig in signals:
            # Find matching current weight
            current = 20  # Default
            for key, weight in current_weights.items():
                if key.lower() in sig['signal_name'].lower():
                    current = weight
                    break
            
            # Suggest based on win rate
            win_rate = sig['win_rate_1m'] or 50
            if win_rate >= 70:
                suggested = int(current * 1.5)
                reason = f"High performer ({win_rate:.0f}% win rate)"
            elif win_rate >= 55:
                suggested = current
                reason = f"Solid performer ({win_rate:.0f}% win rate)"
            elif win_rate >= 45:
                suggested = int(current * 0.75)
                reason = f"Weak performer ({win_rate:.0f}% win rate)"
            else:
                suggested = int(current * 0.5)
                reason = f"Poor performer ({win_rate:.0f}% win rate) - consider reducing"
            
            suggestions.append({
                'signal': sig['signal_name'],
                'current_weight': current,
                'suggested_weight': suggested,
                'win_rate': win_rate,
                'sample_size': sig['times_seen'],
                'reason': reason
            })
        
        return suggestions
    
    def generate_plain_english_insights(self, report):
        """Generate plain English explanations of what the ML learned"""
        insights = []
        
        # Analyze signals
        signals = report.get('signal_analysis', {})
        if isinstance(signals, dict) and 'error' not in signals:
            # Find best and worst performers
            sorted_signals = sorted(
                [(k, v) for k, v in signals.items() if v.get('win_rate_1m') is not None],
                key=lambda x: x[1]['win_rate_1m'],
                reverse=True
            )
            
            if sorted_signals:
                # Best signal
                best_name, best_stats = sorted_signals[0]
                if best_stats['win_rate_1m'] >= 60:
                    insights.append({
                        'type': 'winner',
                        'title': f"🏆 BEST SIGNAL: {best_name}",
                        'explanation': f"This signal has a {best_stats['win_rate_1m']:.0f}% win rate! "
                                      f"Out of {best_stats['sample_size_1m']} stocks that had this signal, "
                                      f"{best_stats['wins_1m']} went UP and {best_stats['losses_1m']} went DOWN. "
                                      f"KEEP USING THIS SIGNAL - it's your best predictor."
                    })
                
                # Worst signal
                worst_name, worst_stats = sorted_signals[-1]
                if worst_stats['win_rate_1m'] < 45:
                    insights.append({
                        'type': 'loser',
                        'title': f"⚠️ WEAKEST SIGNAL: {worst_name}",
                        'explanation': f"This signal only has a {worst_stats['win_rate_1m']:.0f}% win rate. "
                                      f"Stocks with this signal went DOWN more often than UP. "
                                      f"CONSIDER: This signal might be misleading you. "
                                      f"Maybe reduce its weight or ignore it when scanning."
                    })
                
                # Signals that need more data
                low_sample = [(k, v) for k, v in signals.items() 
                             if v.get('sample_size_1m', 0) < 10 and v.get('sample_size_1m', 0) > 0]
                if low_sample:
                    insights.append({
                        'type': 'info',
                        'title': f"📊 {len(low_sample)} signals need more data",
                        'explanation': f"These signals have been seen less than 10 times: "
                                      f"{', '.join([k for k, v in low_sample[:5]])}. "
                                      f"Keep logging predictions to get reliable stats on these."
                    })
        
        # Analyze market conditions
        conditions = report.get('market_conditions', {})
        if isinstance(conditions, dict) and 'error' not in conditions:
            # Market trend insights
            if 'market_trend' in conditions:
                trends = conditions['market_trend']
                best_trend = max(trends.items(), key=lambda x: x[1].get('win_rate', 0) if x[1].get('win_rate') else 0)
                worst_trend = min(trends.items(), key=lambda x: x[1].get('win_rate', 100) if x[1].get('win_rate') else 100)
                
                if best_trend[1].get('win_rate') and worst_trend[1].get('win_rate'):
                    insights.append({
                        'type': 'market',
                        'title': "📈 MARKET TIMING MATTERS",
                        'explanation': f"Your picks work best in a {best_trend[0]} market "
                                      f"({best_trend[1]['win_rate']:.0f}% win rate) and worst in a "
                                      f"{worst_trend[0]} market ({worst_trend[1]['win_rate']:.0f}% win rate). "
                                      f"TAKEAWAY: Be more selective when the market is {worst_trend[0]}."
                    })
            
            # Sector insights
            if 'sector' in conditions:
                sectors = conditions['sector']
                good_sectors = [(k, v) for k, v in sectors.items() 
                               if v.get('win_rate') and v['win_rate'] >= 60]
                bad_sectors = [(k, v) for k, v in sectors.items() 
                              if v.get('win_rate') and v['win_rate'] < 40]
                
                if good_sectors:
                    insights.append({
                        'type': 'sector',
                        'title': "🎯 HOT SECTORS",
                        'explanation': f"Your scanner works best for: "
                                      f"{', '.join([s[0] for s in good_sectors[:3]])}. "
                                      f"These sectors have 60%+ win rates. "
                                      f"FOCUS your attention on picks from these sectors."
                    })
                
                if bad_sectors:
                    insights.append({
                        'type': 'sector',
                        'title': "❄️ COLD SECTORS",
                        'explanation': f"Your scanner struggles with: "
                                      f"{', '.join([s[0] for s in bad_sectors[:3]])}. "
                                      f"These sectors have under 40% win rates. "
                                      f"BE CAUTIOUS with picks from these sectors."
                    })
        
        # Pattern insights
        patterns = report.get('patterns', [])
        if isinstance(patterns, list) and patterns:
            best_patterns = [p for p in patterns if p['win_rate'] >= 70 and p['confidence'] in ['HIGH', 'MEDIUM']]
            if best_patterns:
                p = best_patterns[0]
                insights.append({
                    'type': 'pattern',
                    'title': "💎 GOLDEN PATTERN FOUND",
                    'explanation': f"\"{p['description']}\" has a {p['win_rate']:.0f}% win rate! "
                                  f"This specific combination works really well. "
                                  f"When you see a stock matching this pattern, pay extra attention."
                })
            
            avoid_patterns = [p for p in patterns if p['win_rate'] < 35]
            if avoid_patterns:
                p = avoid_patterns[0]
                insights.append({
                    'type': 'pattern',
                    'title': "🚫 PATTERN TO AVOID",
                    'explanation': f"\"{p['description']}\" only has a {p['win_rate']:.0f}% win rate. "
                                  f"This combination tends to fail. "
                                  f"Consider skipping stocks that match this pattern."
                })
        
        # Overall recommendation
        predictions = self.get_predictions_with_outcomes()
        if predictions:
            wins = sum(1 for p in predictions if p.get('correct_1m') == 1)
            total = sum(1 for p in predictions if p.get('correct_1m') is not None)
            if total > 0:
                overall_rate = wins / total * 100
                
                if overall_rate >= 55:
                    verdict = f"Your scanner is WORKING! {overall_rate:.0f}% overall win rate beats random chance (50%)."
                elif overall_rate >= 45:
                    verdict = f"Your scanner is NEUTRAL at {overall_rate:.0f}%. Room for improvement."
                else:
                    verdict = f"Your scanner needs work. {overall_rate:.0f}% win rate is below random chance."
                
                insights.insert(0, {
                    'type': 'summary',
                    'title': f"📊 OVERALL: {wins} wins / {total} total = {overall_rate:.0f}%",
                    'explanation': verdict
                })
        
        return insights
    
    def generate_insights_report(self):
        """Generate a full analysis report"""
        report = {
            'generated_at': datetime.now().isoformat(),
            'signal_analysis': self.analyze_signals(),
            'market_conditions': self.analyze_market_conditions(),
            'patterns': self.find_patterns(),
            'weight_suggestions': self.get_weight_suggestions()
        }
        
        # Log this run
        conn = sqlite3.connect(self.insights_db)
        c = conn.cursor()
        
        predictions = self.get_predictions_with_outcomes()
        patterns = report['patterns'] if isinstance(report['patterns'], list) else []
        
        # ═══════════════════════════════════════════════════════════════
        # NEWS/MACRO LEARNING - Learn from outcomes with macro snapshots
        # ═══════════════════════════════════════════════════════════════
        if self.news_scorer:
            news_learnings = 0
            for pred in predictions:
                # Only learn from predictions that have macro_snapshot and outcomes
                macro_snapshot = pred.get('macro_snapshot')
                return_1w = pred.get('return_1w')
                sector = pred.get('sector')
                
                if macro_snapshot and return_1w is not None and sector:
                    try:
                        self.news_scorer.learn_from_outcome(
                            sector=sector,
                            macro_snapshot=macro_snapshot,
                            return_1w=return_1w,
                            return_1m=pred.get('return_1m')
                        )
                        news_learnings += 1
                    except Exception as e:
                        pass  # Don't fail analysis if news learning fails
            
            if news_learnings > 0:
                report['news_learnings'] = news_learnings
                print(f"📰 News scorer learned from {news_learnings} predictions")
        
        # Find top/worst signals
        signals = report['signal_analysis']
        if isinstance(signals, dict) and 'error' not in signals:
            sorted_signals = sorted(
                [(k, v) for k, v in signals.items() if v.get('win_rate_1m')],
                key=lambda x: x[1]['win_rate_1m'],
                reverse=True
            )
            top_signal = sorted_signals[0][0] if sorted_signals else 'N/A'
            worst_signal = sorted_signals[-1][0] if sorted_signals else 'N/A'
        else:
            top_signal = 'N/A'
            worst_signal = 'N/A'
        
        c.execute('''
            INSERT INTO analysis_runs 
            (run_datetime, predictions_analyzed, patterns_found, top_signal, worst_signal)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            len(predictions),
            len(patterns),
            top_signal,
            worst_signal
        ))
        
        conn.commit()
        conn.close()
        
        return report


class MLAnalyzerUI:
    """GUI for the ML Analyzer"""
    
    def __init__(self, root=None, parent=None, standalone=True):
        # Support embedding in parent frame OR standalone window
        if parent is not None:
            # Embedded mode - use parent frame as container
            self.root = parent
            self.standalone = False
        elif root is not None:
            self.root = root
            self.standalone = standalone
        else:
            # Standalone mode - create own window
            import ttkbootstrap as ttkb
            self.root = ttkb.Window(themename="superhero")
            self.standalone = True
        
        if self.standalone:
            self.root.title("🧠 ML Analyzer - Signal & Pattern Intelligence")
            self.root.geometry("1300x900")
            try:
                self.root.configure(bg='#0d0d1a')
            except:
                pass
        
        self.analyzer = MLAnalyzer()
        
        self.build_ui()
    
    def build_ui(self):
        """Build the NEW 3-panel ML Analyzer UI"""
        
        # ═══════════════════════════════════════════════════════════════
        # HEADER
        # ═══════════════════════════════════════════════════════════════
        header = tk.Frame(self.root, bg='#0d0d1a')
        header.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(header, text="🧠 ML ANALYZER", font=('Arial', 20, 'bold'),
                bg='#0d0d1a', fg='#ff6b6b').pack(side=tk.LEFT)
        
        tk.Label(header, text="Signal Combination Learning", 
                font=('Arial', 11, 'italic'), bg='#0d0d1a', fg='#888').pack(side=tk.LEFT, padx=20)
        
        self.status = tk.Label(header, text="Ready", font=('Arial', 10),
                              bg='#0d0d1a', fg='#4ecdc4')
        self.status.pack(side=tk.RIGHT)
        
        # ═══════════════════════════════════════════════════════════════
        # CONTROL BUTTONS (Compact row)
        # ═══════════════════════════════════════════════════════════════
        controls = tk.Frame(self.root, bg='#1a1a2e')
        controls.pack(fill=tk.X, padx=20, pady=5)
        
        tk.Button(controls, text="🔄 Analyze All", command=self.run_full_combo_analysis,
                 bg='#ff6b6b', fg='white', font=('Arial', 10, 'bold'),
                 padx=15, pady=5).pack(side=tk.LEFT, padx=3)
        
        tk.Button(controls, text="📥 Import Data", command=self.import_batch_data,
                 bg='#27ae60', fg='white', font=('Arial', 10, 'bold'),
                 padx=15, pady=5).pack(side=tk.LEFT, padx=3)
        
        tk.Button(controls, text="💰 Fetch Prices", command=self.fetch_prices,
                 bg='#e74c3c', fg='white', font=('Arial', 10, 'bold'),
                 padx=15, pady=5).pack(side=tk.LEFT, padx=3)
        
        tk.Label(controls, text="|", bg='#1a1a2e', fg='#444').pack(side=tk.LEFT, padx=10)
        
        tk.Button(controls, text="🏆 Winners", command=self.analyze_winners,
                 bg='#e91e63', fg='white', font=('Arial', 10, 'bold'),
                 padx=12, pady=5).pack(side=tk.LEFT, padx=3)
        
        tk.Button(controls, text="📊 Signals", command=self.show_signals,
                 bg='#4ecdc4', fg='black', font=('Arial', 10, 'bold'),
                 padx=12, pady=5).pack(side=tk.LEFT, padx=3)
        
        tk.Button(controls, text="🔗 Combos", command=self.show_combos,
                 bg='#9b59b6', fg='white', font=('Arial', 10, 'bold'),
                 padx=12, pady=5).pack(side=tk.LEFT, padx=3)
        
        tk.Button(controls, text="📋 All Combos", command=self.show_all_combos,
                 bg='#8e44ad', fg='white', font=('Arial', 10, 'bold'),
                 padx=12, pady=5).pack(side=tk.LEFT, padx=3)
        
        tk.Button(controls, text="⏱️ Timing", command=self.run_timing_analysis,
                 bg='#f39c12', fg='black', font=('Arial', 10, 'bold'),
                 padx=12, pady=5).pack(side=tk.LEFT, padx=3)
        
        # Stats label on right
        self.stats_label = tk.Label(controls, text="Loading...", 
                                    font=('Arial', 9), bg='#1a1a2e', fg='#888')
        self.stats_label.pack(side=tk.RIGHT, padx=10)
        
        # Date filter
        self.date_filter = tk.StringVar(value="All Time")
        date_options = ["All Time", "Last 7 Days", "Last 30 Days", "Last 90 Days"]
        date_dropdown = ttk.Combobox(controls, textvariable=self.date_filter, 
                                      values=date_options, width=12, state="readonly")
        date_dropdown.pack(side=tk.RIGHT, padx=5)
        date_dropdown.bind("<<ComboboxSelected>>", lambda e: self.refresh_all_panels())
        
        tk.Label(controls, text="📅", bg='#1a1a2e', fg='#888').pack(side=tk.RIGHT)
        
        # ═══════════════════════════════════════════════════════════════
        # MAIN 3-PANEL LAYOUT
        # ═══════════════════════════════════════════════════════════════
        main_frame = tk.Frame(self.root, bg='#0d0d1a')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Configure grid weights for 3 panels
        main_frame.grid_columnconfigure(0, weight=1)  # Scan History (left)
        main_frame.grid_columnconfigure(1, weight=2)  # Stock Detail (center)
        main_frame.grid_columnconfigure(2, weight=2)  # Combo Patterns (right)
        main_frame.grid_rowconfigure(0, weight=1)
        
        # ─────────────────────────────────────────────────────────────
        # PANEL 1: SCAN HISTORY (Left)
        # ─────────────────────────────────────────────────────────────
        left_panel = tk.Frame(main_frame, bg='#1a1a2e', relief='ridge', bd=1)
        left_panel.grid(row=0, column=0, sticky='nsew', padx=(0, 5))
        
        tk.Label(left_panel, text="📅 SCAN HISTORY", font=('Arial', 12, 'bold'),
                bg='#1a1a2e', fg='#4ecdc4').pack(pady=10)
        
        # Scan list treeview
        scan_tree_frame = tk.Frame(left_panel, bg='#1a1a2e')
        scan_tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.scan_tree = ttk.Treeview(scan_tree_frame, columns=('date', 'count', 'winrate'),
                                       show='headings', height=20)
        self.scan_tree.heading('date', text='Date')
        self.scan_tree.heading('count', text='Stocks')
        self.scan_tree.heading('winrate', text='Win%')
        self.scan_tree.column('date', width=90)
        self.scan_tree.column('count', width=50)
        self.scan_tree.column('winrate', width=50)
        
        scan_scroll = ttk.Scrollbar(scan_tree_frame, orient='vertical', command=self.scan_tree.yview)
        self.scan_tree.configure(yscrollcommand=scan_scroll.set)
        
        self.scan_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scan_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.scan_tree.bind('<<TreeviewSelect>>', self.on_scan_select)
        
        # Stocks in selected scan
        tk.Label(left_panel, text="📋 Stocks in Scan:", font=('Arial', 10, 'bold'),
                bg='#1a1a2e', fg='#888').pack(pady=(10, 5))
        
        stock_list_frame = tk.Frame(left_panel, bg='#1a1a2e')
        stock_list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.stock_listbox = tk.Listbox(stock_list_frame, bg='#2d2d3d', fg='#e0e0e0',
                                         font=('Consolas', 10), selectmode='single')
        stock_list_scroll = ttk.Scrollbar(stock_list_frame, orient='vertical', 
                                           command=self.stock_listbox.yview)
        self.stock_listbox.configure(yscrollcommand=stock_list_scroll.set)
        
        self.stock_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        stock_list_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.stock_listbox.bind('<<ListboxSelect>>', self.on_stock_select)
        
        # ─────────────────────────────────────────────────────────────
        # PANEL 2: STOCK DETAIL (Center)
        # ─────────────────────────────────────────────────────────────
        center_panel = tk.Frame(main_frame, bg='#1a1a2e', relief='ridge', bd=1)
        center_panel.grid(row=0, column=1, sticky='nsew', padx=5)
        
        tk.Label(center_panel, text="🔍 STOCK DETAIL", font=('Arial', 12, 'bold'),
                bg='#1a1a2e', fg='#ff6b6b').pack(pady=10)
        
        # Stock detail display
        self.detail_text = tk.Text(center_panel, bg='#2d2d3d', fg='#e0e0e0',
                                    font=('Consolas', 10), wrap=tk.WORD,
                                    padx=15, pady=15, height=25)
        detail_scroll = ttk.Scrollbar(center_panel, command=self.detail_text.yview)
        self.detail_text.configure(yscrollcommand=detail_scroll.set)
        
        detail_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.detail_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Configure text tags for detail panel
        self.detail_text.tag_configure('title', font=('Arial', 14, 'bold'), foreground='#ff6b6b')
        self.detail_text.tag_configure('header', font=('Arial', 11, 'bold'), foreground='#4ecdc4')
        self.detail_text.tag_configure('good', foreground='#00ff88')
        self.detail_text.tag_configure('bad', foreground='#ff4444')
        self.detail_text.tag_configure('signal', foreground='#f39c12')
        self.detail_text.tag_configure('subtle', foreground='#666')
        
        # ─────────────────────────────────────────────────────────────
        # PANEL 3: COMBO PATTERNS (Right)
        # ─────────────────────────────────────────────────────────────
        right_panel = tk.Frame(main_frame, bg='#1a1a2e', relief='ridge', bd=1)
        right_panel.grid(row=0, column=2, sticky='nsew', padx=(5, 0))
        
        tk.Label(right_panel, text="🔗 SIGNAL COMBOS LEARNED", font=('Arial', 12, 'bold'),
                bg='#1a1a2e', fg='#9b59b6').pack(pady=10)
        
        # Combo patterns display
        self.combo_text = tk.Text(right_panel, bg='#2d2d3d', fg='#e0e0e0',
                                   font=('Consolas', 10), wrap=tk.WORD,
                                   padx=15, pady=15)
        combo_scroll = ttk.Scrollbar(right_panel, command=self.combo_text.yview)
        self.combo_text.configure(yscrollcommand=combo_scroll.set)
        
        combo_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.combo_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Configure text tags for combo panel
        self.combo_text.tag_configure('title', font=('Arial', 14, 'bold'), foreground='#9b59b6')
        self.combo_text.tag_configure('header', font=('Arial', 11, 'bold'), foreground='#4ecdc4')
        self.combo_text.tag_configure('good', foreground='#00ff88')
        self.combo_text.tag_configure('bad', foreground='#ff4444')
        self.combo_text.tag_configure('neutral', foreground='#f39c12')
        
        # Also keep the old results_text for backwards compatibility with existing methods
        self.results_text = self.detail_text  # Map old reference to center panel
        self.content = main_frame  # For compatibility
        
        # Initialize panels
        self.update_stats()
        self.load_scan_history()
        self.load_combo_patterns()
        self.show_welcome_detail()
    
    def load_scan_history(self):
        """Load scan dates into the left panel"""
        # Clear existing
        for item in self.scan_tree.get_children():
            self.scan_tree.delete(item)
        
        try:
            scans = self.analyzer.get_scan_history()
            for scan in scans:
                self.scan_tree.insert('', 'end', values=(
                    scan['scan_date'],
                    scan['stock_count'],
                    f"{scan['win_rate']:.0f}%"
                ))
        except Exception as e:
            print(f"Error loading scan history: {e}")
    
    def on_scan_select(self, event):
        """When a scan date is selected, load its stocks"""
        selection = self.scan_tree.selection()
        if not selection:
            return
        
        item = self.scan_tree.item(selection[0])
        scan_date = item['values'][0]
        
        # Clear stock list
        self.stock_listbox.delete(0, tk.END)
        
        # Load stocks for this scan
        try:
            stocks = self.analyzer.get_stocks_for_scan(scan_date)
            for stock in stocks:
                ret = stock.get('return_pct', 0) or 0
                ticker = stock['ticker']
                indicator = "✓" if ret > 0 else "✗" if ret < 0 else "?"
                self.stock_listbox.insert(tk.END, f"{indicator} {ticker:6} {ret:+.1f}%")
            
            # Store for later lookup
            self._current_scan_date = scan_date
            self._current_scan_stocks = {s['ticker']: s for s in stocks}
            
            # Show scan summary in detail panel
            self.show_scan_summary(scan_date, stocks)
        except Exception as e:
            print(f"Error loading stocks: {e}")
    
    def on_stock_select(self, event):
        """When a stock is selected, show its details"""
        selection = self.stock_listbox.curselection()
        if not selection:
            return
        
        line = self.stock_listbox.get(selection[0])
        # Parse ticker from line like "✓ AAPL   +12.5%"
        parts = line.split()
        if len(parts) >= 2:
            ticker = parts[1].strip()
            if hasattr(self, '_current_scan_stocks') and ticker in self._current_scan_stocks:
                self.show_stock_detail(self._current_scan_stocks[ticker])
    
    def show_welcome_detail(self):
        """Show welcome message in detail panel"""
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete('1.0', tk.END)
        
        self.detail_text.insert(tk.END, "🧠 ML ANALYZER\n", 'title')
        self.detail_text.insert(tk.END, "Signal Combination Learning\n\n", 'header')
        
        self.detail_text.insert(tk.END, "HOW TO USE:\n", 'header')
        self.detail_text.insert(tk.END, "─" * 40 + "\n")
        self.detail_text.insert(tk.END, "1. ", 'good')
        self.detail_text.insert(tk.END, "Select a scan date on the LEFT\n")
        self.detail_text.insert(tk.END, "2. ", 'good')
        self.detail_text.insert(tk.END, "Click a stock to see WHY it was picked\n")
        self.detail_text.insert(tk.END, "3. ", 'good')
        self.detail_text.insert(tk.END, "See the OUTCOME (did it win?)\n")
        self.detail_text.insert(tk.END, "4. ", 'good')
        self.detail_text.insert(tk.END, "Check RIGHT panel for winning COMBOS\n\n")
        
        self.detail_text.insert(tk.END, "THE IDEA:\n", 'header')
        self.detail_text.insert(tk.END, "─" * 40 + "\n")
        self.detail_text.insert(tk.END, "Single signals aren't enough.\n")
        self.detail_text.insert(tk.END, "It's the ", 'subtle')
        self.detail_text.insert(tk.END, "COMBINATIONS", 'signal')
        self.detail_text.insert(tk.END, " that predict wins.\n\n", 'subtle')
        
        self.detail_text.insert(tk.END, "Example:\n", 'header')
        self.detail_text.insert(tk.END, "• Volume Surge alone = 45% win\n", 'bad')
        self.detail_text.insert(tk.END, "• Insider Buying alone = 55% win\n", 'neutral')
        self.detail_text.insert(tk.END, "• Volume + Insider + Momentum = ", 'subtle')
        self.detail_text.insert(tk.END, "78% WIN!\n\n", 'good')
        
        self.detail_text.insert(tk.END, "Click 'Analyze All' to learn patterns.\n", 'subtle')
        
        self.detail_text.config(state=tk.DISABLED)
    
    def show_scan_summary(self, scan_date, stocks):
        """Show summary of a scan date"""
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete('1.0', tk.END)
        
        wins = sum(1 for s in stocks if (s.get('return_pct') or 0) > 0)
        losses = sum(1 for s in stocks if (s.get('return_pct') or 0) < 0)
        total = len(stocks)
        win_rate = (wins / total * 100) if total > 0 else 0
        avg_return = sum(s.get('return_pct', 0) or 0 for s in stocks) / total if total else 0
        
        self.detail_text.insert(tk.END, f"📅 SCAN: {scan_date}\n", 'title')
        self.detail_text.insert(tk.END, "═" * 40 + "\n\n")
        
        self.detail_text.insert(tk.END, f"Stocks: {total}\n")
        self.detail_text.insert(tk.END, f"Wins: {wins}  ", 'good')
        self.detail_text.insert(tk.END, f"Losses: {losses}\n", 'bad')
        self.detail_text.insert(tk.END, f"Win Rate: ", 'subtle')
        
        wr_tag = 'good' if win_rate >= 55 else ('bad' if win_rate < 45 else 'neutral')
        self.detail_text.insert(tk.END, f"{win_rate:.1f}%\n", wr_tag)
        
        ret_tag = 'good' if avg_return > 0 else 'bad'
        self.detail_text.insert(tk.END, f"Avg Return: ", 'subtle')
        self.detail_text.insert(tk.END, f"{avg_return:+.1f}%\n\n", ret_tag)
        
        self.detail_text.insert(tk.END, "─" * 40 + "\n")
        self.detail_text.insert(tk.END, "Click a stock to see its details.\n", 'subtle')
        
        self.detail_text.config(state=tk.DISABLED)
    
    def show_stock_detail(self, stock):
        """Show detailed info for a selected stock"""
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete('1.0', tk.END)
        
        ticker = stock.get('ticker', '?')
        scan_price = stock.get('scan_price', 0) or 0
        current_price = stock.get('current_price', 0) or 0
        return_pct = stock.get('return_pct', 0) or 0
        is_win = return_pct > 0
        signals_str = stock.get('signals', '')
        sector = stock.get('sector', 'Unknown')
        mcap = stock.get('market_cap_category', 'Unknown')
        rating = stock.get('rating', 'N/A')
        score = stock.get('total_score', 'N/A')
        
        # Header with outcome
        outcome_tag = 'good' if is_win else 'bad'
        outcome_emoji = "✓ WIN" if is_win else "✗ LOSS"
        
        self.detail_text.insert(tk.END, f"🔍 {ticker}\n", 'title')
        self.detail_text.insert(tk.END, f"{outcome_emoji} ", outcome_tag)
        self.detail_text.insert(tk.END, f"{return_pct:+.1f}%\n", outcome_tag)
        self.detail_text.insert(tk.END, "═" * 40 + "\n\n")
        
        # Price movement
        self.detail_text.insert(tk.END, "💰 PRICE:\n", 'header')
        self.detail_text.insert(tk.END, f"  Entry:   ${scan_price:.2f}\n")
        self.detail_text.insert(tk.END, f"  Current: ${current_price:.2f}\n")
        self.detail_text.insert(tk.END, f"  Return:  ", 'subtle')
        self.detail_text.insert(tk.END, f"{return_pct:+.1f}%\n\n", outcome_tag)
        
        # Context
        self.detail_text.insert(tk.END, "📋 CONTEXT:\n", 'header')
        self.detail_text.insert(tk.END, f"  Sector: {sector}\n")
        self.detail_text.insert(tk.END, f"  Size:   {mcap}\n")
        self.detail_text.insert(tk.END, f"  Rating: {rating}\n")
        self.detail_text.insert(tk.END, f"  Score:  {score}\n\n")
        
        # WHY WE PICKED IT - The catalysts/signals
        self.detail_text.insert(tk.END, "🎯 WHY WE PICKED IT (Catalysts):\n", 'header')
        self.detail_text.insert(tk.END, "─" * 40 + "\n")
        
        if signals_str:
            signals = signals_str.split('|') if '|' in signals_str else signals_str.split(',')
            for i, sig in enumerate(signals, 1):
                sig = sig.strip()
                if sig:
                    # Normalize for display
                    normalized = normalize_signal(sig)
                    self.detail_text.insert(tk.END, f"  {i}. ", 'signal')
                    self.detail_text.insert(tk.END, f"{normalized}\n")
        else:
            self.detail_text.insert(tk.END, "  (No signals recorded)\n", 'subtle')
        
        # MACRO CONTEXT at scan time
        macro_str = stock.get('macro_snapshot')
        if macro_str:
            try:
                if isinstance(macro_str, str):
                    macro = json.loads(macro_str)
                else:
                    macro = macro_str
                
                if macro:
                    self.detail_text.insert(tk.END, "\n🌎 MACRO CONTEXT (at scan):\n", 'header')
                    self.detail_text.insert(tk.END, "─" * 40 + "\n")
                    
                    # Market sentiment
                    sentiment = macro.get('macro_sentiment', 'Unknown')
                    sent_tag = 'good' if 'bullish' in sentiment.lower() else ('bad' if 'bearish' in sentiment.lower() else 'subtle')
                    self.detail_text.insert(tk.END, f"  Sentiment: ", 'subtle')
                    self.detail_text.insert(tk.END, f"{sentiment}\n", sent_tag)
                    
                    # Key indices
                    spy_pct = macro.get('spy_change_pct')
                    qqq_pct = macro.get('qqq_change_pct')
                    if spy_pct is not None:
                        spy_tag = 'good' if spy_pct > 0 else 'bad'
                        self.detail_text.insert(tk.END, f"  SPY: ", 'subtle')
                        self.detail_text.insert(tk.END, f"{spy_pct:+.1f}%\n", spy_tag)
                    if qqq_pct is not None:
                        qqq_tag = 'good' if qqq_pct > 0 else 'bad'
                        self.detail_text.insert(tk.END, f"  QQQ: ", 'subtle')
                        self.detail_text.insert(tk.END, f"{qqq_pct:+.1f}%\n", qqq_tag)
                    
                    # VIX
                    vix = macro.get('vix')
                    if vix is not None:
                        vix_tag = 'bad' if vix > 25 else ('good' if vix < 15 else 'subtle')
                        self.detail_text.insert(tk.END, f"  VIX: ", 'subtle')
                        self.detail_text.insert(tk.END, f"{vix:.1f}\n", vix_tag)
                    
                    # Fear/Greed or overall score
                    overall_score = macro.get('overall_score')
                    if overall_score is not None:
                        score_tag = 'good' if overall_score > 60 else ('bad' if overall_score < 40 else 'subtle')
                        self.detail_text.insert(tk.END, f"  Score: ", 'subtle')
                        self.detail_text.insert(tk.END, f"{overall_score:.0f}/100\n", score_tag)
            except Exception as e:
                pass  # Silently skip if macro can't be parsed
        
        # LESSON LEARNED
        self.detail_text.insert(tk.END, "\n")
        self.detail_text.insert(tk.END, "💡 LESSON:\n", 'header')
        if is_win:
            self.detail_text.insert(tk.END, "  This combination WORKED! ", 'good')
            self.detail_text.insert(tk.END, "Look for similar patterns.\n")
        else:
            self.detail_text.insert(tk.END, "  This combination FAILED. ", 'bad')
            self.detail_text.insert(tk.END, "Be cautious with similar.\n")
        
        self.detail_text.config(state=tk.DISABLED)
    
    def load_combo_patterns(self):
        """Load learned signal combinations into right panel"""
        self.combo_text.config(state=tk.NORMAL)
        self.combo_text.delete('1.0', tk.END)
        
        self.combo_text.insert(tk.END, "🔗 LEARNED COMBOS\n", 'title')
        self.combo_text.insert(tk.END, "═" * 35 + "\n\n")
        
        try:
            conn = sqlite3.connect(self.analyzer.insights_db)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            # Get top winning combos
            c.execute('''
                SELECT combo_key, times_seen, wins, losses, win_rate, avg_return
                FROM signal_combos
                WHERE times_seen >= 3
                ORDER BY win_rate DESC
                LIMIT 15
            ''')
            
            winning = c.fetchall()
            
            if winning:
                self.combo_text.insert(tk.END, "🏆 BEST COMBOS:\n", 'header')
                self.combo_text.insert(tk.END, "─" * 35 + "\n")
                
                for row in winning[:8]:
                    wr = row['win_rate'] or 0
                    tag = 'good' if wr >= 60 else ('neutral' if wr >= 50 else 'bad')
                    
                    self.combo_text.insert(tk.END, f"\n{row['combo_key']}\n", tag)
                    self.combo_text.insert(tk.END, 
                        f"  {wr:.0f}% win ({row['wins']}W/{row['losses']}L) n={row['times_seen']}\n", 'subtle')
                
                # Get worst combos
                c.execute('''
                    SELECT combo_key, times_seen, wins, losses, win_rate
                    FROM signal_combos
                    WHERE times_seen >= 3 AND win_rate < 45
                    ORDER BY win_rate ASC
                    LIMIT 5
                ''')
                
                losing = c.fetchall()
                
                if losing:
                    self.combo_text.insert(tk.END, "\n\n⚠️ AVOID THESE:\n", 'header')
                    self.combo_text.insert(tk.END, "─" * 35 + "\n")
                    
                    for row in losing:
                        wr = row['win_rate'] or 0
                        self.combo_text.insert(tk.END, f"\n{row['combo_key']}\n", 'bad')
                        self.combo_text.insert(tk.END, 
                            f"  {wr:.0f}% win n={row['times_seen']}\n", 'subtle')
            else:
                self.combo_text.insert(tk.END, "No combos learned yet.\n\n", 'subtle')
                self.combo_text.insert(tk.END, "Click ", 'subtle')
                self.combo_text.insert(tk.END, "'Analyze All'", 'good')
                self.combo_text.insert(tk.END, " to learn\nfrom your scan history!\n", 'subtle')
            
            conn.close()
            
        except Exception as e:
            self.combo_text.insert(tk.END, f"Error: {e}\n", 'bad')
        
        self.combo_text.config(state=tk.DISABLED)
    
    def refresh_all_panels(self):
        """Refresh all panels (called when date filter changes)"""
        self.load_scan_history()
        self.load_combo_patterns()
        self.update_stats()
    
    def run_timing_analysis(self):
        """Run timing analysis on all predictions to learn signal speed"""
        self.status.config(text="⏱️ Analyzing signal timing (this may take a while)...")
        self.root.update()
        
        def do_timing():
            try:
                results = self.analyzer.analyze_signal_timing()
                
                if 'error' in results:
                    self.root.after(0, lambda: self.status.config(text=f"⚠️ {results['error']}"))
                    return
                
                # Show results in detail panel
                self.root.after(0, lambda: self.show_timing_results(results))
                
                analyzed = results.get('predictions_analyzed', 0)
                signals = results.get('signals_with_timing', 0)
                self.root.after(0, lambda: self.status.config(
                    text=f"✅ Timing: {analyzed} predictions analyzed, {signals} signals learned"))
                
            except Exception as e:
                import traceback
                traceback.print_exc()
                self.root.after(0, lambda: self.status.config(text=f"❌ Timing error: {e}"))
        
        import threading
        thread = threading.Thread(target=do_timing, daemon=True)
        thread.start()
    
    def show_timing_results(self, results):
        """Display timing analysis results"""
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete('1.0', tk.END)
        
        self.detail_text.insert(tk.END, "⏱️ SIGNAL TIMING ANALYSIS\n", 'title')
        self.detail_text.insert(tk.END, "═" * 50 + "\n\n")
        self.detail_text.insert(tk.END, f"Predictions analyzed: {results.get('predictions_analyzed', 0)}\n")
        self.detail_text.insert(tk.END, f"Signals with timing data: {results.get('signals_with_timing', 0)}\n\n")
        
        # Show fastest signals
        timing_data = results.get('signal_timing', {})
        if timing_data:
            # Sort by average days to 5%
            sorted_signals = sorted(timing_data.items(), 
                                   key=lambda x: x[1].get('avg_days_to_5pct', 999))
            
            self.detail_text.insert(tk.END, "🚀 FASTEST SIGNALS (to +5%):\n", 'header')
            self.detail_text.insert(tk.END, "─" * 50 + "\n")
            
            for signal, data in sorted_signals[:10]:
                days_5 = data.get('avg_days_to_5pct')
                hit_rate = data.get('pct_hit_5pct', 0)
                samples = data.get('samples', 0)
                
                if days_5 and days_5 < 100:
                    tag = 'good' if days_5 <= 7 else 'neutral'
                    self.detail_text.insert(tk.END, f"\n{signal}\n", tag)
                    self.detail_text.insert(tk.END, 
                        f"  Avg days to +5%: {days_5:.1f}  |  Hit rate: {hit_rate:.0f}%  |  n={samples}\n")
                    
                    days_10 = data.get('avg_days_to_10pct')
                    if days_10 and days_10 < 100:
                        self.detail_text.insert(tk.END, f"  Avg days to +10%: {days_10:.1f}\n")
                    
                    max_dd = data.get('avg_max_drawdown')
                    if max_dd:
                        self.detail_text.insert(tk.END, f"  Typical drawdown: {max_dd:.1f}%\n", 'bad')
            
            # Show slowest/worst
            self.detail_text.insert(tk.END, "\n\n🐢 SLOWEST SIGNALS:\n", 'header')
            self.detail_text.insert(tk.END, "─" * 50 + "\n")
            
            for signal, data in sorted_signals[-5:]:
                days_5 = data.get('avg_days_to_5pct')
                hit_rate = data.get('pct_hit_5pct', 0)
                
                if hit_rate < 50:
                    self.detail_text.insert(tk.END, f"\n{signal}\n", 'bad')
                    self.detail_text.insert(tk.END, 
                        f"  Only {hit_rate:.0f}% hit +5% target\n")
        else:
            self.detail_text.insert(tk.END, "\nNo timing data available yet.\n", 'subtle')
            self.detail_text.insert(tk.END, "Run timing analysis after fetching prices.\n")
        
        self.detail_text.config(state=tk.DISABLED)
    
    def run_full_combo_analysis(self):
        """Run full analysis including signal combinations"""
        self.status.config(text="🔄 Analyzing signal combinations...")
        self.root.update()
        
        def do_analysis():
            try:
                # Run combo analysis
                combos = self.analyzer.analyze_signal_combinations()
                
                # Also run existing analyses
                self.analyzer.analyze_signals()
                self.analyzer.find_patterns()
                
                # NEW: Analyze technical factors (RSI, volatility, momentum)
                tech_factors = self.analyzer.analyze_technical_factors()
                tech_count = sum(len(v) for v in tech_factors.values()) if isinstance(tech_factors, dict) else 0
                
                # Refresh displays
                self.root.after(0, lambda: self.load_combo_patterns())
                self.root.after(0, lambda: self.load_scan_history())
                self.root.after(0, lambda: self.update_stats())
                
                combo_count = len(combos) if isinstance(combos, list) else 0
                self.root.after(0, lambda: self.status.config(
                    text=f"✅ Found {combo_count} combos + {tech_count} technical patterns!"))
                
            except Exception as e:
                self.root.after(0, lambda: self.status.config(text=f"❌ Error: {e}"))
        
        import threading
        thread = threading.Thread(target=do_analysis, daemon=True)
        thread.start()
    
    def show_combos(self):
        """Show detailed combo analysis in detail panel"""
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete('1.0', tk.END)
        
        self.detail_text.insert(tk.END, "🔗 SIGNAL COMBINATION ANALYSIS\n", 'title')
        self.detail_text.insert(tk.END, "═" * 50 + "\n\n")
        
        try:
            combos = self.analyzer.analyze_signal_combinations()
            
            if 'error' in combos:
                self.detail_text.insert(tk.END, f"⚠️ {combos['error']}\n", 'bad')
            elif not combos:
                self.detail_text.insert(tk.END, "No combos found. Need more scan data.\n")
            else:
                # Show top combos
                self.detail_text.insert(tk.END, "🏆 TOP 15 WINNING COMBINATIONS:\n", 'header')
                self.detail_text.insert(tk.END, "─" * 50 + "\n\n")
                
                for i, combo in enumerate(combos[:15], 1):
                    wr = combo['win_rate']
                    tag = 'good' if wr >= 60 else ('neutral' if wr >= 50 else 'bad')
                    
                    self.detail_text.insert(tk.END, f"#{i} ", 'header')
                    self.detail_text.insert(tk.END, f"{combo['combo']}\n", tag)
                    self.detail_text.insert(tk.END, 
                        f"    Win Rate: {wr:.1f}%  |  {combo['wins']}W / {combo['losses']}L  |  "
                        f"Avg: {combo['avg_return']:+.1f}%  |  n={combo['times_seen']}\n")
                    self.detail_text.insert(tk.END, 
                        f"    Examples: {', '.join(combo['example_tickers'][:3])}\n\n", 'subtle')
                
                # Show worst combos
                worst = [c for c in combos if c['win_rate'] < 40][:5]
                if worst:
                    self.detail_text.insert(tk.END, "\n⚠️ COMBOS TO AVOID:\n", 'header')
                    self.detail_text.insert(tk.END, "─" * 50 + "\n\n")
                    
                    for combo in worst:
                        self.detail_text.insert(tk.END, f"• {combo['combo']}\n", 'bad')
                        self.detail_text.insert(tk.END, 
                            f"  Only {combo['win_rate']:.0f}% win rate (n={combo['times_seen']})\n\n")
            
            self.load_combo_patterns()  # Refresh right panel too
            
        except Exception as e:
            self.detail_text.insert(tk.END, f"\nError: {e}\n", 'bad')
        
        self.detail_text.config(state=tk.DISABLED)
        self.status.config(text="Ready")
    
    def show_all_combos(self):
        """Show ALL learned combos sorted by sample size - complete visibility into ML learning"""
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete('1.0', tk.END)
        
        self.detail_text.insert(tk.END, "📋 ALL LEARNED COMBOS\n", 'title')
        self.detail_text.insert(tk.END, "═" * 60 + "\n\n")
        self.detail_text.insert(tk.END, "Complete list of what ML has learned from your scans\n\n", 'subtle')
        
        try:
            conn = sqlite3.connect(self.analyzer.insights_db)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            # Get ALL combos sorted by times_seen (most data first)
            c.execute('''
                SELECT combo_key, times_seen, wins, losses, win_rate, avg_return
                FROM signal_combos
                ORDER BY times_seen DESC, win_rate DESC
            ''')
            
            all_combos = c.fetchall()
            conn.close()
            
            if not all_combos:
                self.detail_text.insert(tk.END, "No combos learned yet.\n\n", 'subtle')
                self.detail_text.insert(tk.END, "Click 'Analyze All' to learn from your scan history.\n")
            else:
                # Summary stats
                total = len(all_combos)
                with_data = len([c for c in all_combos if c['times_seen'] >= 3])
                high_wr = len([c for c in all_combos if c['win_rate'] and c['win_rate'] >= 60 and c['times_seen'] >= 3])
                low_wr = len([c for c in all_combos if c['win_rate'] and c['win_rate'] < 45 and c['times_seen'] >= 3])
                
                self.detail_text.insert(tk.END, f"📊 SUMMARY:\n", 'header')
                self.detail_text.insert(tk.END, f"  Total combos: {total}\n")
                self.detail_text.insert(tk.END, f"  With 3+ samples: {with_data}\n")
                self.detail_text.insert(tk.END, f"  High performers (≥60%): ", 'subtle')
                self.detail_text.insert(tk.END, f"{high_wr}\n", 'good')
                self.detail_text.insert(tk.END, f"  Low performers (<45%): ", 'subtle')
                self.detail_text.insert(tk.END, f"{low_wr}\n\n", 'bad')
                
                # Section 1: High sample combos (most reliable)
                reliable = [c for c in all_combos if c['times_seen'] >= 5]
                if reliable:
                    self.detail_text.insert(tk.END, "🎯 MOST RELIABLE (5+ samples):\n", 'header')
                    self.detail_text.insert(tk.END, "─" * 60 + "\n")
                    
                    for row in reliable:
                        wr = row['win_rate'] or 0
                        avg_ret = row['avg_return'] or 0
                        tag = 'good' if wr >= 60 else ('bad' if wr < 45 else 'subtle')
                        
                        self.detail_text.insert(tk.END, f"\n{row['combo_key']}\n", tag)
                        self.detail_text.insert(tk.END, 
                            f"  Win: {wr:.0f}%  |  {row['wins']}W/{row['losses']}L  |  "
                            f"Avg: {avg_ret:+.1f}%  |  n={row['times_seen']}\n", 'subtle')
                
                # Section 2: Medium sample combos  
                medium = [c for c in all_combos if c['times_seen'] >= 3 and c['times_seen'] < 5]
                if medium:
                    self.detail_text.insert(tk.END, "\n\n📊 BUILDING DATA (3-4 samples):\n", 'header')
                    self.detail_text.insert(tk.END, "─" * 60 + "\n")
                    
                    for row in medium:
                        wr = row['win_rate'] or 0
                        avg_ret = row['avg_return'] or 0
                        tag = 'good' if wr >= 60 else ('bad' if wr < 45 else 'subtle')
                        
                        self.detail_text.insert(tk.END, f"\n{row['combo_key']}\n", tag)
                        self.detail_text.insert(tk.END, 
                            f"  Win: {wr:.0f}%  |  {row['wins']}W/{row['losses']}L  |  "
                            f"Avg: {avg_ret:+.1f}%  |  n={row['times_seen']}\n", 'subtle')
                
                # Section 3: Low sample combos (emerging patterns)
                emerging = [c for c in all_combos if c['times_seen'] < 3]
                if emerging:
                    self.detail_text.insert(tk.END, f"\n\n🌱 EMERGING (1-2 samples) - {len(emerging)} combos:\n", 'header')
                    self.detail_text.insert(tk.END, "─" * 60 + "\n")
                    self.detail_text.insert(tk.END, "These need more data before trusting\n\n", 'subtle')
                    
                    for row in emerging[:30]:  # Limit to first 30 to avoid spam
                        wr = row['win_rate'] or 0
                        avg_ret = row['avg_return'] or 0
                        
                        self.detail_text.insert(tk.END, f"• {row['combo_key']}")
                        self.detail_text.insert(tk.END, 
                            f" - {wr:.0f}% ({row['wins']}W/{row['losses']}L)\n", 'subtle')
                    
                    if len(emerging) > 30:
                        self.detail_text.insert(tk.END, 
                            f"\n  ... and {len(emerging) - 30} more emerging combos\n", 'subtle')
                
                # Footer
                self.detail_text.insert(tk.END, "\n" + "═" * 60 + "\n")
                self.detail_text.insert(tk.END, "💡 TIP: ", 'header')
                self.detail_text.insert(tk.END, "Combos with ")
                self.detail_text.insert(tk.END, "green", 'good')
                self.detail_text.insert(tk.END, " have ≥60% win rate. ")
                self.detail_text.insert(tk.END, "Red", 'bad')
                self.detail_text.insert(tk.END, " have <45%.\n")
                
        except Exception as e:
            self.detail_text.insert(tk.END, f"\nError: {e}\n", 'bad')
            import traceback
            self.detail_text.insert(tk.END, f"{traceback.format_exc()}\n", 'subtle')
        
        self.detail_text.config(state=tk.DISABLED)
        self.status.config(text="Ready - Showing all combos")
    
    def get_date_filter_sql(self):
        """Get SQL WHERE clause based on date filter selection"""
        from datetime import datetime, timedelta
        
        filter_val = self.date_filter.get()
        
        if filter_val == "All Time":
            return ""
        
        days_map = {
            "Last 7 Days": 7,
            "Last 30 Days": 30,
            "Last 90 Days": 90,
            "Last 6 Months": 180
        }
        
        days = days_map.get(filter_val, 0)
        if days:
            cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            return f" AND scan_date >= '{cutoff}'"
        
        return ""
    
    def update_stats(self):
        """Update the stats bar"""
        predictions = self.analyzer.get_all_predictions()
        with_outcomes = self.analyzer.get_predictions_with_outcomes()
        imported = self.analyzer.get_imported_with_outcomes()
        
        # Get date-filtered count
        date_sql = self.get_date_filter_sql()
        filtered_count = len(imported)
        
        if date_sql:
            try:
                conn = sqlite3.connect(self.analyzer.insights_db)
                c = conn.cursor()
                c.execute(f'SELECT COUNT(*) FROM imported_predictions WHERE current_price IS NOT NULL {date_sql}')
                filtered_count = c.fetchone()[0]
                conn.close()
            except:
                pass
        
        filter_text = f" ({self.date_filter.get()})" if self.date_filter.get() != "All Time" else ""
        
        self.stats_label.config(
            text=f"📊 Tracker: {len(predictions)} | "
                 f"Imported: {len(imported)} | "
                 f"Filtered: {filtered_count}{filter_text} | "
                 f"Ready: {'Yes ✅' if len(with_outcomes) >= 10 else 'Import & Fetch ⬆️'}"
        )
    
    def import_batch_data(self):
        """Import historical data from batch_results folder AND tracker predictions"""
        self.status.config(text="📥 Importing batch data...")
        self.root.update()
        
        def do_import():
            def progress(msg, pct):
                self.status.config(text=f"📥 {msg}")
                self.root.update()
            
            result = self.analyzer.import_batch_results(progress)
            
            # ALSO import from predictions.db (recent scans)
            tracker_result = self.analyzer.import_tracker_predictions(progress)
            
            self.results_text.config(state=tk.NORMAL)
            self.results_text.delete('1.0', tk.END)
            
            self.results_text.insert(tk.END, "📥 DATA IMPORT COMPLETE\n", 'title')
            self.results_text.insert(tk.END, "═" * 60 + "\n\n")
            
            if 'error' in result:
                self.results_text.insert(tk.END, f"❌ Error: {result['error']}\n", 'bad')
            else:
                self.results_text.insert(tk.END, "📦 BATCH FILES:\n", 'header')
                self.results_text.insert(tk.END, f"  ✅ Files processed: {result['files_processed']}\n", 'good')
                self.results_text.insert(tk.END, f"  ✅ Stocks imported: {result['imported']}\n", 'good')
                self.results_text.insert(tk.END, f"  ⏭️ Skipped (exists): {result['skipped']}\n\n")
                
                self.results_text.insert(tk.END, "📊 TRACKER SCANS:\n", 'header')
                self.results_text.insert(tk.END, f"  ✅ Imported: {tracker_result.get('imported', 0)}\n", 'good')
                self.results_text.insert(tk.END, f"  🔄 Updated: {tracker_result.get('updated', 0)}\n")
                self.results_text.insert(tk.END, f"  ⏭️ Skipped: {tracker_result.get('skipped', 0)}\n\n")
                
                self.results_text.insert(tk.END, "\n📌 NEXT STEP:\n", 'header')
                self.results_text.insert(tk.END, "Click '💰 Fetch Prices' to get current prices\n")
                self.results_text.insert(tk.END, "and calculate win/loss outcomes!\n")
            
            self.results_text.config(state=tk.DISABLED)
            self.update_stats()
            self.status.config(text="✅ Import complete!")
        
        thread = threading.Thread(target=do_import, daemon=True)
        thread.start()
    
    def fetch_prices(self, force_refresh=False):
        """Fetch current prices for imported data"""
        self.status.config(text="💰 Fetching prices...")
        self.root.update()
        
        def do_fetch():
            def progress(msg, pct):
                self.status.config(text=f"💰 {msg}")
                self.root.update()
            
            # Check how many already have prices vs need updates
            conn = sqlite3.connect(self.analyzer.insights_db)
            c = conn.cursor()
            c.execute('SELECT COUNT(*) FROM imported_predictions')
            total = c.fetchone()[0]
            c.execute('SELECT COUNT(*) FROM imported_predictions WHERE current_price IS NOT NULL')
            with_prices = c.fetchone()[0]
            c.execute('SELECT COUNT(DISTINCT ticker) FROM imported_predictions WHERE current_price IS NULL')
            need_prices = c.fetchone()[0]
            conn.close()
            
            result = self.analyzer.update_imported_prices(progress)
            
            self.results_text.config(state=tk.NORMAL)
            self.results_text.delete('1.0', tk.END)
            
            self.results_text.insert(tk.END, "💰 PRICE UPDATE STATUS\n", 'title')
            self.results_text.insert(tk.END, "═" * 60 + "\n\n")
            
            # Show database status
            self.results_text.insert(tk.END, "📊 DATABASE STATUS:\n", 'header')
            self.results_text.insert(tk.END, f"  Total predictions: {total}\n")
            self.results_text.insert(tk.END, f"  Already have prices: {with_prices}\n", 'good')
            self.results_text.insert(tk.END, f"  Needed price fetch: {need_prices}\n\n")
            
            if 'message' in result:
                self.results_text.insert(tk.END, f"ℹ️ {result['message']}\n\n", 'neutral')
                self.results_text.insert(tk.END, "All stocks already have prices!\n")
                self.results_text.insert(tk.END, "Data is ready for analysis.\n\n")
            else:
                self.results_text.insert(tk.END, "📥 THIS FETCH:\n", 'header')
                self.results_text.insert(tk.END, f"  Tickers processed: {result.get('tickers_processed', 0)}\n")
                self.results_text.insert(tk.END, f"  Records updated: {result.get('updated', 0)}\n", 'good')
                if result.get('errors', 0) > 0:
                    self.results_text.insert(tk.END, f"  Errors (delisted?): {result.get('errors', 0)}\n\n", 'bad')
                else:
                    self.results_text.insert(tk.END, "\n")
            
            self.results_text.insert(tk.END, "─" * 60 + "\n")
            self.results_text.insert(tk.END, "✅ Ready for analysis!\n", 'good')
            self.results_text.insert(tk.END, "Click 'Analyze All' to learn from this data.\n")
            
            self.results_text.config(state=tk.DISABLED)
            self.update_stats()
            self.load_scan_history()
            self.load_combo_patterns()
            self.status.config(text=f"✅ {with_prices}/{total} stocks have prices")
        
        thread = threading.Thread(target=do_fetch, daemon=True)
        thread.start()
        
        thread = threading.Thread(target=do_fetch, daemon=True)
        thread.start()
    
    def show_welcome(self):
        """Show welcome message"""
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        welcome = """
╔══════════════════════════════════════════════════════════════════════╗
║                    🧠 ML ANALYZER - LAYER 1                          ║
║              Signal & Pattern Intelligence System                     ║
╚══════════════════════════════════════════════════════════════════════╝

Welcome to the ML Analyzer. This system learns from your prediction data
to find what actually works.

QUICK START (First Time):
─────────────────────────
1. Click "📥 Import Batch Data" - Loads your October 2025 scan results
2. Click "💰 Fetch Prices" - Gets current prices to calculate outcomes
3. Click "🔄 Run Full Analysis" - See the insights!

HOW IT WORKS:
─────────────
• Reads historical scans from batch_results folder (Oct 2025 data)
• Reads predictions from Prediction Tracker database
• Compares scan price vs current price = WIN or LOSS
• Analyzes which signals appear in winning vs losing predictions
• Finds patterns (signal + market condition combinations)
• Suggests weight adjustments based on real performance

ANALYSIS OPTIONS:
─────────────────
📊 Signal Performance  - Which signals predict wins best
🌍 Market Conditions   - How market trend, sector, VIX affect results
🔍 Pattern Finder      - Winning signal+condition combinations
⚖️ Weight Suggestions  - Data-driven weight recommendations

Click "📥 Import Batch Data" to get started!

"""
        self.results_text.insert('1.0', welcome)
        self.results_text.config(state=tk.DISABLED)
    
    def run_analysis(self):
        """Run full analysis"""
        self.status.config(text="🔄 Analyzing...")
        self.root.update()
        
        def analyze():
            try:
                report = self.analyzer.generate_insights_report()
                self.display_full_report(report)
                self.status.config(text="✅ Analysis complete!")
            except Exception as e:
                self.status.config(text=f"❌ Error: {e}")
                messagebox.showerror("Error", str(e))
        
        thread = threading.Thread(target=analyze, daemon=True)
        thread.start()
    
    def display_full_report(self, report):
        """Display the full analysis report"""
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        self.results_text.insert(tk.END, "═" * 70 + "\n")
        self.results_text.insert(tk.END, "          🧠 FULL ML ANALYSIS REPORT\n", 'title')
        self.results_text.insert(tk.END, f"          Generated: {report['generated_at'][:19]}\n")
        self.results_text.insert(tk.END, "═" * 70 + "\n\n")
        
        # ═══════════════════════════════════════════════════════════════
        # PLAIN ENGLISH INSIGHTS - THE MAIN EXPLANATION SECTION
        # ═══════════════════════════════════════════════════════════════
        insights = self.analyzer.generate_plain_english_insights(report)
        
        if insights:
            self.results_text.insert(tk.END, "💡 WHAT THE ML LEARNED (Plain English)\n", 'title')
            self.results_text.insert(tk.END, "═" * 70 + "\n\n")
            
            for insight in insights:
                # Color based on type
                if insight['type'] == 'winner':
                    tag = 'good'
                elif insight['type'] in ['loser', 'pattern'] and 'AVOID' in insight['title']:
                    tag = 'bad'
                elif insight['type'] == 'summary':
                    tag = 'header'
                else:
                    tag = 'neutral'
                
                self.results_text.insert(tk.END, f"{insight['title']}\n", tag)
                self.results_text.insert(tk.END, f"  {insight['explanation']}\n\n")
            
            self.results_text.insert(tk.END, "═" * 70 + "\n\n")
        
        # Signal Analysis Summary
        signals = report['signal_analysis']
        if isinstance(signals, dict) and 'error' not in signals:
            self.results_text.insert(tk.END, "📊 DETAILED SIGNAL PERFORMANCE (1 Month)\n", 'header')
            self.results_text.insert(tk.END, "─" * 50 + "\n")
            
            sorted_signals = sorted(
                [(k, v) for k, v in signals.items() if v.get('win_rate_1m')],
                key=lambda x: x[1]['win_rate_1m'],
                reverse=True
            )[:10]
            
            for signal, stats in sorted_signals:
                wr = stats['win_rate_1m']
                tag = 'good' if wr >= 55 else ('bad' if wr < 45 else 'neutral')
                self.results_text.insert(tk.END, 
                    f"  {signal[:40]:<40} {wr:>5.1f}% win rate (n={stats['sample_size_1m']})\n", tag)
            
            self.results_text.insert(tk.END, "\n")
        
        # Pattern Summary
        patterns = report['patterns']
        if isinstance(patterns, list) and patterns:
            self.results_text.insert(tk.END, "🔍 TOP PATTERNS FOUND\n", 'header')
            self.results_text.insert(tk.END, "─" * 50 + "\n")
            
            for p in patterns[:10]:
                wr = p['win_rate']
                tag = 'good' if wr >= 60 else ('bad' if wr < 45 else 'neutral')
                self.results_text.insert(tk.END,
                    f"  {p['description'][:45]:<45} {wr:>5.1f}% ({p['confidence']})\n", tag)
            
            self.results_text.insert(tk.END, "\n")
        
        # Weight Suggestions
        suggestions = report['weight_suggestions']
        if suggestions:
            self.results_text.insert(tk.END, "⚖️ WEIGHT ADJUSTMENT SUGGESTIONS\n", 'header')
            self.results_text.insert(tk.END, "─" * 50 + "\n")
            
            for s in suggestions[:10]:
                change = s['suggested_weight'] - s['current_weight']
                if change > 0:
                    arrow = "↑"
                    tag = 'good'
                elif change < 0:
                    arrow = "↓"
                    tag = 'bad'
                else:
                    arrow = "→"
                    tag = 'neutral'
                
                self.results_text.insert(tk.END,
                    f"  {s['signal'][:30]:<30} {s['current_weight']:>3} {arrow} {s['suggested_weight']:<3}  ({s['reason']})\n", tag)
        
        self.results_text.insert(tk.END, "\n" + "═" * 70 + "\n")
        self.results_text.insert(tk.END, "Use the buttons above for detailed breakdowns.\n")
        
        self.results_text.config(state=tk.DISABLED)
        self.update_stats()
    
    def analyze_winners(self):
        """Deep dive into what made top performers successful"""
        self.status.config(text="🔬 Analyzing top winners...")
        self.root.update()
        
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        date_filter = self.get_date_filter_sql()
        filter_label = f" ({self.date_filter.get()})" if date_filter else ""
        
        self.results_text.insert(tk.END, f"🔬 WINNER ANALYSIS{filter_label} - What Made These Stocks Pop?\n", 'title')
        self.results_text.insert(tk.END, "═" * 100 + "\n\n")
        
        try:
            conn = sqlite3.connect(self.analyzer.insights_db)
            c = conn.cursor()
            
            # Get top 15 unique winners (deduplicated by ticker, take best performance)
            c.execute(f'''SELECT ticker, MAX(return_pct) as best_return, scan_date, scan_price, 
                                current_price, signals, sector, market_cap_category, rating, total_score
                         FROM imported_predictions 
                         WHERE current_price IS NOT NULL AND return_pct > 20 {date_filter}
                         GROUP BY ticker
                         ORDER BY best_return DESC LIMIT 15''')
            
            winners = c.fetchall()
            
            if not winners:
                self.results_text.insert(tk.END, "No big winners found in this time period. Try 'All Time' or keep scanning!\n")
                self.results_text.config(state=tk.DISABLED)
                return
            
            # Analyze patterns in winners
            all_signals = []
            sectors = {}
            market_caps = {}
            ratings = {}
            scores = []
            
            self.results_text.insert(tk.END, "🏆 TOP 15 BIGGEST WINNERS (Unique Stocks)\n", 'good')
            self.results_text.insert(tk.END, "─" * 100 + "\n\n")
            
            for i, w in enumerate(winners, 1):
                ticker, ret, scan_date, entry, current, signals, sector, mcap, rating, score = w
                
                self.results_text.insert(tk.END, f"#{i} ", 'good')
                self.results_text.insert(tk.END, f"{ticker} ", 'title')
                self.results_text.insert(tk.END, f"→ +{ret:.1f}%\n", 'good')
                self.results_text.insert(tk.END, f"    Entry: ${entry:.2f} → Current: ${current:.2f}\n")
                self.results_text.insert(tk.END, f"    Scan Date: {scan_date}\n")
                self.results_text.insert(tk.END, f"    Sector: {sector or 'Unknown'} | Size: {mcap or 'Unknown'}\n")
                self.results_text.insert(tk.END, f"    Rating: {rating or 'N/A'} | Score: {score or 'N/A'}\n")
                self.results_text.insert(tk.END, f"    Signals: {signals or 'None recorded'}\n\n", 'neutral')
                
                # Collect pattern data
                if signals:
                    for sig in signals.split(','):
                        sig = sig.strip()
                        if sig:
                            all_signals.append(sig)
                
                if sector:
                    sectors[sector] = sectors.get(sector, 0) + 1
                if mcap:
                    market_caps[mcap] = market_caps.get(mcap, 0) + 1
                if rating:
                    ratings[rating] = ratings.get(rating, 0) + 1
                if score:
                    scores.append(score)
            
            # ═══════════════════════════════════════════════════════════════
            # PATTERN ANALYSIS
            # ═══════════════════════════════════════════════════════════════
            self.results_text.insert(tk.END, "\n\n" + "═" * 100 + "\n")
            self.results_text.insert(tk.END, "🧠 PATTERN ANALYSIS - What Winners Had In Common\n", 'title')
            self.results_text.insert(tk.END, "═" * 100 + "\n\n")
            
            # Signal frequency
            self.results_text.insert(tk.END, "📊 MOST COMMON SIGNALS IN WINNERS:\n", 'good')
            self.results_text.insert(tk.END, "─" * 50 + "\n")
            
            from collections import Counter
            signal_counts = Counter(all_signals)
            for sig, count in signal_counts.most_common(10):
                pct = (count / len(winners)) * 100
                bar = "█" * int(pct / 5)
                self.results_text.insert(tk.END, f"  {sig:<35} {count:>3}x ({pct:>5.1f}%) {bar}\n")
            
            # Sector breakdown
            self.results_text.insert(tk.END, "\n📁 WINNING SECTORS:\n", 'good')
            self.results_text.insert(tk.END, "─" * 50 + "\n")
            for sector, count in sorted(sectors.items(), key=lambda x: -x[1]):
                pct = (count / len(winners)) * 100
                self.results_text.insert(tk.END, f"  {sector:<30} {count:>3}x ({pct:>5.1f}%)\n")
            
            # Market cap breakdown
            self.results_text.insert(tk.END, "\n📏 WINNING MARKET CAPS:\n", 'good')
            self.results_text.insert(tk.END, "─" * 50 + "\n")
            for mcap, count in sorted(market_caps.items(), key=lambda x: -x[1]):
                pct = (count / len(winners)) * 100
                self.results_text.insert(tk.END, f"  {mcap:<20} {count:>3}x ({pct:>5.1f}%)\n")
            
            # Rating breakdown
            if ratings:
                self.results_text.insert(tk.END, "\n⭐ WINNING RATINGS:\n", 'good')
                self.results_text.insert(tk.END, "─" * 50 + "\n")
                for rating, count in sorted(ratings.items(), key=lambda x: -x[1]):
                    pct = (count / len(winners)) * 100
                    self.results_text.insert(tk.END, f"  {rating:<20} {count:>3}x ({pct:>5.1f}%)\n")
            
            # Score stats
            if scores:
                avg_score = sum(scores) / len(scores)
                self.results_text.insert(tk.END, f"\n📈 AVERAGE SCORE OF WINNERS: {avg_score:.1f}\n", 'good')
            
            # ═══════════════════════════════════════════════════════════════
            # KEY INSIGHTS
            # ═══════════════════════════════════════════════════════════════
            self.results_text.insert(tk.END, "\n\n" + "═" * 100 + "\n")
            self.results_text.insert(tk.END, "💡 KEY INSIGHTS - What To Look For\n", 'title')
            self.results_text.insert(tk.END, "═" * 100 + "\n\n")
            
            # Generate insights based on patterns
            if signal_counts:
                top_signal = signal_counts.most_common(1)[0]
                self.results_text.insert(tk.END, f"✓ Most winning signal: \"{top_signal[0]}\" - appeared in {top_signal[1]}/{len(winners)} winners\n", 'good')
            
            if sectors:
                top_sector = max(sectors.items(), key=lambda x: x[1])
                self.results_text.insert(tk.END, f"✓ Hot sector: {top_sector[0]} - {top_sector[1]}/{len(winners)} winners\n", 'good')
            
            if market_caps:
                top_mcap = max(market_caps.items(), key=lambda x: x[1])
                self.results_text.insert(tk.END, f"✓ Sweet spot size: {top_mcap[0]} stocks - {top_mcap[1]}/{len(winners)} winners\n", 'good')
            
            if scores:
                self.results_text.insert(tk.END, f"✓ Winners had avg score of {avg_score:.1f} - look for stocks at this level or higher\n", 'good')
            
            # Combo patterns
            self.results_text.insert(tk.END, "\n🎯 LOOK FOR THESE COMBOS:\n", 'title')
            if signal_counts.most_common(3):
                top3 = [s[0] for s in signal_counts.most_common(3)]
                self.results_text.insert(tk.END, f"  → Stocks with: {' + '.join(top3)}\n", 'good')
            
            if sectors and market_caps:
                self.results_text.insert(tk.END, f"  → {top_sector[0]} sector + {top_mcap[0]} size\n", 'good')
            
            conn.close()
            
        except Exception as e:
            self.results_text.insert(tk.END, f"\n⚠️ Error analyzing winners: {e}\n")
            import traceback
            self.results_text.insert(tk.END, traceback.format_exc())
        
        self.results_text.config(state=tk.DISABLED)
        self.status.config(text="Ready")
    
    def show_stock_results(self):
        """Show individual stock performance results"""
        self.status.config(text="📈 Loading stock results...")
        self.root.update()
        
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        date_filter = self.get_date_filter_sql()
        filter_label = f" ({self.date_filter.get()})" if date_filter else ""
        
        self.results_text.insert(tk.END, f"📈 INDIVIDUAL STOCK RESULTS{filter_label}\n", 'title')
        self.results_text.insert(tk.END, "═" * 90 + "\n\n")
        
        try:
            conn = sqlite3.connect(self.analyzer.insights_db)
            c = conn.cursor()
            
            # Overall stats (with date filter)
            c.execute(f'SELECT COUNT(*) FROM imported_predictions WHERE current_price IS NOT NULL {date_filter}')
            total = c.fetchone()[0]
            
            c.execute(f'SELECT COUNT(*) FROM imported_predictions WHERE is_win = 1 {date_filter}')
            wins = c.fetchone()[0]
            
            c.execute(f'SELECT AVG(return_pct) FROM imported_predictions WHERE current_price IS NOT NULL {date_filter}')
            avg_return = c.fetchone()[0] or 0
            
            win_rate = (wins / total * 100) if total > 0 else 0
            
            self.results_text.insert(tk.END, f"📊 SUMMARY: {total} stocks tracked | ")
            self.results_text.insert(tk.END, f"{wins} winners ({win_rate:.1f}%) | ")
            self.results_text.insert(tk.END, f"Avg return: {avg_return:+.1f}%\n\n")
            
            # ═══════════════════════════════════════════════════════════════
            # TOP PERFORMERS
            # ═══════════════════════════════════════════════════════════════
            self.results_text.insert(tk.END, "🏆 TOP 20 PERFORMERS\n", 'good')
            self.results_text.insert(tk.END, "─" * 90 + "\n")
            self.results_text.insert(tk.END, 
                f"{'Ticker':<8} {'Scan Date':<12} {'Entry':>10} {'Current':>10} {'Return':>10} {'Status':<10} {'Signals':<30}\n")
            self.results_text.insert(tk.END, "─" * 90 + "\n")
            
            c.execute(f'''SELECT ticker, scan_date, scan_price, current_price, return_pct, is_win, signals, rating
                         FROM imported_predictions 
                         WHERE current_price IS NOT NULL {date_filter}
                         ORDER BY return_pct DESC LIMIT 20''')
            
            for r in c.fetchall():
                ticker, scan_date, entry, current, ret, is_win, signals, rating = r
                status = "✓ WIN" if is_win else "✗ LOSS"
                signals_short = (signals[:27] + "...") if signals and len(signals) > 30 else (signals or "")
                
                tag = 'good' if ret >= 10 else ('neutral' if ret >= 0 else 'bad')
                self.results_text.insert(tk.END,
                    f"{ticker:<8} {scan_date:<12} ${entry:>8.2f} ${current:>8.2f} {ret:>+9.1f}% {status:<10} {signals_short:<30}\n", tag)
            
            # ═══════════════════════════════════════════════════════════════
            # WORST PERFORMERS
            # ═══════════════════════════════════════════════════════════════
            self.results_text.insert(tk.END, "\n💔 WORST 15 PERFORMERS (Learn from these!)\n", 'bad')
            self.results_text.insert(tk.END, "─" * 90 + "\n")
            
            c.execute(f'''SELECT ticker, scan_date, scan_price, current_price, return_pct, is_win, signals, rating
                         FROM imported_predictions 
                         WHERE current_price IS NOT NULL {date_filter}
                         ORDER BY return_pct ASC LIMIT 15''')
            
            for r in c.fetchall():
                ticker, scan_date, entry, current, ret, is_win, signals, rating = r
                status = "✓ WIN" if is_win else "✗ LOSS"
                signals_short = (signals[:27] + "...") if signals and len(signals) > 30 else (signals or "")
                
                self.results_text.insert(tk.END,
                    f"{ticker:<8} {scan_date:<12} ${entry:>8.2f} ${current:>8.2f} {ret:>+9.1f}% {status:<10} {signals_short:<30}\n", 'bad')
            
            # ═══════════════════════════════════════════════════════════════
            # BY SECTOR
            # ═══════════════════════════════════════════════════════════════
            self.results_text.insert(tk.END, "\n\n📁 PERFORMANCE BY SECTOR\n", 'title')
            self.results_text.insert(tk.END, "─" * 60 + "\n")
            
            c.execute(f'''SELECT sector, COUNT(*) as cnt, 
                                SUM(CASE WHEN is_win = 1 THEN 1 ELSE 0 END) as wins,
                                AVG(return_pct) as avg_ret
                         FROM imported_predictions 
                         WHERE current_price IS NOT NULL AND sector IS NOT NULL {date_filter}
                         GROUP BY sector
                         ORDER BY avg_ret DESC''')
            
            self.results_text.insert(tk.END, f"{'Sector':<25} {'Stocks':>8} {'Wins':>8} {'Win%':>8} {'Avg Ret':>10}\n")
            self.results_text.insert(tk.END, "─" * 60 + "\n")
            
            for r in c.fetchall():
                sector, cnt, wins, avg_ret = r
                win_pct = (wins / cnt * 100) if cnt > 0 else 0
                sector_name = sector[:22] + "..." if len(sector) > 25 else sector
                
                tag = 'good' if avg_ret >= 5 else ('neutral' if avg_ret >= 0 else 'bad')
                self.results_text.insert(tk.END,
                    f"{sector_name:<25} {cnt:>8} {wins:>8} {win_pct:>7.1f}% {avg_ret:>+9.1f}%\n", tag)
            
            # ═══════════════════════════════════════════════════════════════
            # BY RATING
            # ═══════════════════════════════════════════════════════════════
            self.results_text.insert(tk.END, "\n\n⭐ PERFORMANCE BY RATING\n", 'title')
            self.results_text.insert(tk.END, "─" * 60 + "\n")
            
            c.execute(f'''SELECT rating, COUNT(*) as cnt, 
                                SUM(CASE WHEN is_win = 1 THEN 1 ELSE 0 END) as wins,
                                AVG(return_pct) as avg_ret
                         FROM imported_predictions 
                         WHERE current_price IS NOT NULL AND rating IS NOT NULL {date_filter}
                         GROUP BY rating
                         ORDER BY avg_ret DESC''')
            
            self.results_text.insert(tk.END, f"{'Rating':<15} {'Stocks':>8} {'Wins':>8} {'Win%':>8} {'Avg Ret':>10}\n")
            self.results_text.insert(tk.END, "─" * 60 + "\n")
            
            for r in c.fetchall():
                rating, cnt, wins, avg_ret = r
                win_pct = (wins / cnt * 100) if cnt > 0 else 0
                
                tag = 'good' if avg_ret >= 5 else ('neutral' if avg_ret >= 0 else 'bad')
                self.results_text.insert(tk.END,
                    f"{rating:<15} {cnt:>8} {wins:>8} {win_pct:>7.1f}% {avg_ret:>+9.1f}%\n", tag)
            
            conn.close()
            
        except Exception as e:
            self.results_text.insert(tk.END, f"\n⚠️ Error loading stock data: {e}\n")
        
        self.results_text.config(state=tk.DISABLED)
        self.status.config(text="Ready")
    
    def show_signals(self):
        """Show detailed signal analysis"""
        self.status.config(text="📊 Analyzing signals...")
        signals = self.analyzer.analyze_signals()
        
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        self.results_text.insert(tk.END, "📊 SIGNAL PERFORMANCE ANALYSIS\n", 'title')
        self.results_text.insert(tk.END, "═" * 70 + "\n\n")
        
        if 'error' in signals:
            self.results_text.insert(tk.END, f"⚠️ {signals['error']}\n")
        else:
            self.results_text.insert(tk.END, f"{'Signal':<40} {'1W Win%':>10} {'1M Win%':>10} {'Samples':>10}\n")
            self.results_text.insert(tk.END, "─" * 70 + "\n")
            
            sorted_signals = sorted(
                signals.items(),
                key=lambda x: x[1].get('win_rate_1m') or 0,
                reverse=True
            )
            
            for signal, stats in sorted_signals:
                wr_1w = f"{stats['win_rate_1w']:.1f}%" if stats['win_rate_1w'] else "N/A"
                wr_1m = f"{stats['win_rate_1m']:.1f}%" if stats['win_rate_1m'] else "N/A"
                samples = stats['sample_size_1m']
                
                tag = 'neutral'
                if stats['win_rate_1m'] and stats['win_rate_1m'] >= 55:
                    tag = 'good'
                elif stats['win_rate_1m'] and stats['win_rate_1m'] < 45:
                    tag = 'bad'
                
                self.results_text.insert(tk.END,
                    f"{signal:<40} {wr_1w:>10} {wr_1m:>10} {samples:>10}\n", tag)
        
        self.results_text.config(state=tk.DISABLED)
        self.status.config(text="Ready")
    
    def show_conditions(self):
        """Show market condition analysis"""
        self.status.config(text="🌍 Analyzing conditions...")
        conditions = self.analyzer.analyze_market_conditions()
        
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        self.results_text.insert(tk.END, "🌍 MARKET CONDITION ANALYSIS\n", 'title')
        self.results_text.insert(tk.END, "═" * 70 + "\n\n")
        
        if 'error' in conditions:
            self.results_text.insert(tk.END, f"⚠️ {conditions['error']}\n")
        else:
            for cond_type, values in conditions.items():
                self.results_text.insert(tk.END, f"\n{cond_type.upper().replace('_', ' ')}\n", 'header')
                self.results_text.insert(tk.END, "─" * 40 + "\n")
                
                for value, stats in sorted(values.items(), 
                                          key=lambda x: x[1].get('win_rate') or 0, 
                                          reverse=True):
                    wr = stats.get('win_rate')
                    if wr is None:
                        continue
                    
                    tag = 'good' if wr >= 55 else ('bad' if wr < 45 else 'neutral')
                    self.results_text.insert(tk.END,
                        f"  {value:<25} {wr:>5.1f}% win rate (n={stats['times_seen']})\n", tag)
        
        self.results_text.config(state=tk.DISABLED)
        self.status.config(text="Ready")
    
    def show_patterns(self):
        """Show pattern analysis"""
        self.status.config(text="🔍 Finding patterns...")
        patterns = self.analyzer.find_patterns()
        
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        self.results_text.insert(tk.END, "🔍 PATTERN COMBINATIONS\n", 'title')
        self.results_text.insert(tk.END, "═" * 70 + "\n\n")
        self.results_text.insert(tk.END, "These patterns combine signals with market conditions.\n")
        self.results_text.insert(tk.END, "Higher confidence = more data points.\n\n")
        
        if 'error' in patterns:
            self.results_text.insert(tk.END, f"⚠️ {patterns['error']}\n")
        elif not patterns:
            self.results_text.insert(tk.END, "No patterns found yet. Need more prediction data.\n")
        else:
            # Top patterns (winners)
            self.results_text.insert(tk.END, "🏆 TOP WINNING PATTERNS\n", 'header')
            self.results_text.insert(tk.END, "─" * 60 + "\n")
            
            for p in patterns[:15]:
                if p['win_rate'] >= 50:
                    self.results_text.insert(tk.END,
                        f"  {p['description']:<50}\n", 'good')
                    self.results_text.insert(tk.END,
                        f"    Win Rate: {p['win_rate']:.1f}% | "
                        f"Avg Return: {p['avg_return']:+.1f}% | "
                        f"Confidence: {p['confidence']} (n={p['times_seen']})\n\n")
            
            # Losing patterns
            losers = [p for p in patterns if p['win_rate'] < 45]
            if losers:
                self.results_text.insert(tk.END, "\n⚠️ PATTERNS TO AVOID\n", 'header')
                self.results_text.insert(tk.END, "─" * 60 + "\n")
                
                for p in sorted(losers, key=lambda x: x['win_rate'])[:10]:
                    self.results_text.insert(tk.END,
                        f"  {p['description']:<50}\n", 'bad')
                    self.results_text.insert(tk.END,
                        f"    Win Rate: {p['win_rate']:.1f}% | "
                        f"Confidence: {p['confidence']} (n={p['times_seen']})\n\n")
        
        self.results_text.config(state=tk.DISABLED)
        self.status.config(text="Ready")
    
    def show_weights(self):
        """Show weight suggestions"""
        self.status.config(text="⚖️ Calculating suggestions...")
        suggestions = self.analyzer.get_weight_suggestions()
        
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete('1.0', tk.END)
        
        self.results_text.insert(tk.END, "⚖️ WEIGHT ADJUSTMENT SUGGESTIONS\n", 'title')
        self.results_text.insert(tk.END, "═" * 70 + "\n\n")
        self.results_text.insert(tk.END, "Based on actual prediction outcomes, here are suggested weight changes.\n")
        self.results_text.insert(tk.END, "These are for Layer 3 implementation (not auto-applied).\n\n")
        
        if not suggestions:
            self.results_text.insert(tk.END, "Not enough data yet. Need predictions with outcomes.\n")
        else:
            self.results_text.insert(tk.END, 
                f"{'Signal':<35} {'Current':>8} {'Suggested':>10} {'Reason':<30}\n")
            self.results_text.insert(tk.END, "─" * 85 + "\n")
            
            for s in suggestions:
                change = s['suggested_weight'] - s['current_weight']
                if change > 0:
                    tag = 'good'
                elif change < 0:
                    tag = 'bad'
                else:
                    tag = 'neutral'
                
                self.results_text.insert(tk.END,
                    f"{s['signal'][:35]:<35} {s['current_weight']:>8} {s['suggested_weight']:>10} "
                    f"{s['reason'][:30]:<30}\n", tag)
        
        self.results_text.config(state=tk.DISABLED)
        self.status.config(text="Ready")


def main():
    root = ttkb.Window(themename="superhero")
    app = MLAnalyzerUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
