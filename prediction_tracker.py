"""
Prediction Tracker v2.0 - Proof of Accuracy System
- Multiple batches per day (each scan is a separate batch)
- Batch-level tracking and comparison
- At-a-glance performance metrics
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
import yfinance as yf
import threading
import webbrowser
import os

# Chart imports
try:
    import matplotlib
    matplotlib.use('TkAgg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# News scorer for stock news price tracking
try:
    from news_scorer import MacroNewsScorer
    NEWS_SCORER_AVAILABLE = True
except ImportError:
    NEWS_SCORER_AVAILABLE = False


class PredictionTracker:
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
            self.root.title("📊 Prediction Tracker v2.0 - Proof of Accuracy")
            self.root.geometry("1400x900")
            try:
                self.root.configure(bg='#1a1a2e')
            except:
                pass
        
        # Database setup
        self.db_path = Path(__file__).parent / "predictions.db"
        self.setup_database()
        
        # Current selections
        self.selected_batch_id = None
        
        # Build UI
        self.build_ui()
        
        # Load data
        self.refresh_batches()
    
    def setup_database(self):
        """Create SQLite database with batch support"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Batches table - each scan creates a new batch
        c.execute('''
            CREATE TABLE IF NOT EXISTS batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_name TEXT,
                scan_datetime TEXT NOT NULL,
                scan_date TEXT NOT NULL,
                stock_count INTEGER DEFAULT 0,
                avg_breakout_score REAL,
                avg_risk_score REAL,
                source_type TEXT DEFAULT 'SCAN',
                notes TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Check if predictions table exists and has batch_id column
        c.execute("PRAGMA table_info(predictions)")
        columns = [col[1] for col in c.fetchall()]
        
        if 'predictions' not in [t[0] for t in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]:
            # Create new predictions table with batch_id
            c.execute('''
                CREATE TABLE predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id INTEGER,
                    ticker TEXT NOT NULL,
                    name TEXT,
                    scan_date TEXT NOT NULL,
                    scan_price REAL NOT NULL,
                    verdict TEXT NOT NULL,
                    breakout_score INTEGER,
                    risk_score INTEGER,
                    source TEXT DEFAULT 'BREAKOUT',
                    signals TEXT,
                    
                    price_1w REAL,
                    price_1m REAL,
                    price_3m REAL,
                    price_6m REAL,
                    current_price REAL,
                    
                    correct_1w INTEGER,
                    correct_1m INTEGER,
                    correct_3m INTEGER,
                    correct_6m INTEGER,
                    
                    last_updated TEXT,
                    
                    UNIQUE(ticker, scan_date),
                    FOREIGN KEY (batch_id) REFERENCES batches(id)
                )
            ''')
        elif 'batch_id' not in columns:
            # Add batch_id column to existing table
            print("Migrating database: adding batch_id column...")
            c.execute("ALTER TABLE predictions ADD COLUMN batch_id INTEGER")
            c.execute("ALTER TABLE predictions ADD COLUMN current_price REAL")
            conn.commit()
        
        # Add 6 month columns if they don't exist
        if 'price_6m' not in columns:
            try:
                print("Migrating database: adding 6 month columns...")
                c.execute("ALTER TABLE predictions ADD COLUMN price_6m REAL")
                c.execute("ALTER TABLE predictions ADD COLUMN correct_6m INTEGER")
                conn.commit()
            except Exception as e:
                print(f"6 month migration note: {e}")
        
        # Add requested_by column to batches if it doesn't exist
        c.execute("PRAGMA table_info(batches)")
        batch_columns = [col[1] for col in c.fetchall()]
        if 'requested_by' not in batch_columns:
            try:
                print("Migrating database: adding requested_by column to batches...")
                c.execute("ALTER TABLE batches ADD COLUMN requested_by TEXT")
                conn.commit()
            except Exception as e:
                print(f"requested_by migration note: {e}")
        
        # Add ML feature columns to predictions if they don't exist
        c.execute("PRAGMA table_info(predictions)")
        pred_columns = [col[1] for col in c.fetchall()]
        
        ml_columns = [
            ('market_trend', 'TEXT'),      # SPY trend at time of prediction: BULLISH/BEARISH/NEUTRAL
            ('spy_price', 'REAL'),          # SPY price at prediction time
            ('spy_change_5d', 'REAL'),      # SPY 5-day change %
            ('sector', 'TEXT'),             # Stock's sector (Technology, Healthcare, etc.)
            ('days_to_earnings', 'INTEGER'),# Days until next earnings (-1 if unknown)
            ('market_cap', 'TEXT'),         # Market cap category: MEGA/LARGE/MID/SMALL/MICRO
            ('vix_level', 'REAL'),          # VIX (volatility index) at prediction time
            ('macro_snapshot', 'TEXT'),     # JSON snapshot of macro/news state at prediction time
        ]
        
        for col_name, col_type in ml_columns:
            if col_name not in pred_columns:
                try:
                    print(f"Migrating database: adding {col_name} column for ML...")
                    c.execute(f"ALTER TABLE predictions ADD COLUMN {col_name} {col_type}")
                    conn.commit()
                except Exception as e:
                    print(f"{col_name} migration note: {e}")
        
        # Migrate old data if needed - assign orphan predictions to batches
        try:
            c.execute("SELECT COUNT(*) FROM predictions WHERE batch_id IS NULL")
            orphans = c.fetchone()[0]
            
            if orphans > 0:
                print(f"Migrating {orphans} predictions to batch system...")
                # Group by scan_date and create batches
                c.execute("SELECT DISTINCT scan_date FROM predictions WHERE batch_id IS NULL")
                dates = c.fetchall()
                
                for (scan_date,) in dates:
                    # Create a batch for this date
                    c.execute('''
                        INSERT INTO batches (batch_name, scan_datetime, scan_date, source_type)
                        VALUES (?, ?, ?, ?)
                    ''', (f"Imported {scan_date}", f"{scan_date} 12:00:00", scan_date, 'IMPORTED'))
                    
                    batch_id = c.lastrowid
                    
                    # Update predictions to belong to this batch
                    c.execute('''
                        UPDATE predictions SET batch_id = ? WHERE scan_date = ? AND batch_id IS NULL
                    ''', (batch_id, scan_date))
                    
                    # Update batch stock count
                    c.execute('''
                        UPDATE batches SET stock_count = (
                            SELECT COUNT(*) FROM predictions WHERE batch_id = ?
                        ) WHERE id = ?
                    ''', (batch_id, batch_id))
        except Exception as e:
            print(f"Migration note: {e}")
        
        conn.commit()
        conn.close()
    
    def build_ui(self):
        """Build the enhanced UI with batch tracking"""
        
        # ═══════════════════════════════════════════════════════════════
        # HEADER - Clean, modern styling
        # ═══════════════════════════════════════════════════════════════
        header = tk.Frame(self.root, bg='#1a1f2e')
        header.pack(fill=tk.X, padx=15, pady=12)
        
        tk.Label(header, text="📊 PREDICTION TRACKER", 
                font=('Segoe UI', 18, 'bold'), bg='#1a1f2e', fg='#00d4aa').pack(side=tk.LEFT)
        
        # Right side buttons in a frame
        btn_container = tk.Frame(header, bg='#1a1f2e')
        btn_container.pack(side=tk.RIGHT)
        
        # ML Analyzer button
        tk.Button(btn_container, text="🧠 ML Analyzer", command=self.open_ml_analyzer,
                 bg='#00d4aa', fg='#0f1419', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2',
                 padx=12, pady=4).pack(side=tk.RIGHT, padx=4)
        
        # Backtester button
        tk.Button(btn_container, text="🧪 Backtester", command=self.open_backtester,
                 bg='#8b5cf6', fg='white', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2',
                 padx=12, pady=4).pack(side=tk.RIGHT, padx=4)
        
        # Overall stats in header - pill style
        stats_frame = tk.Frame(header, bg='#242d3d', padx=12, pady=4)
        stats_frame.pack(side=tk.RIGHT, padx=15)
        self.header_stats = tk.Label(stats_frame, text="Loading...", 
                                     font=('Segoe UI', 10), bg='#242d3d', fg='#f59e0b')
        self.header_stats.pack()
        
        self.status = tk.Label(header, text="", font=('Segoe UI', 9),
                              bg='#1a1f2e', fg='#00d4aa')
        self.status.pack(side=tk.RIGHT, padx=10)
        
        # ═══════════════════════════════════════════════════════════════
        # MAIN CONTENT
        # ═══════════════════════════════════════════════════════════════
        main = tk.Frame(self.root, bg='#1a1f2e')
        main.pack(fill=tk.BOTH, expand=True, padx=15, pady=8)
        
        # ═══════════════════════════════════════════════════════════════
        # LEFT PANEL: Batch List
        # ═══════════════════════════════════════════════════════════════
        left_panel = tk.Frame(main, bg='#242d3d', width=320)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        left_panel.pack_propagate(False)
        
        tk.Label(left_panel, text="📋 SCAN BATCHES", font=('Segoe UI', 12, 'bold'),
                bg='#242d3d', fg='#f1f5f9').pack(pady=12)
        
        # Batch tree
        batch_frame = tk.Frame(left_panel, bg='#242d3d')
        batch_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        
        columns = ('date', 'time', 'label', 'stocks', 'accuracy', 'return')
        self.batch_tree = ttk.Treeview(batch_frame, columns=columns, show='headings', height=18)
        
        self.batch_tree.heading('date', text='Date')
        self.batch_tree.heading('time', text='Time')
        self.batch_tree.heading('label', text='For')
        self.batch_tree.heading('stocks', text='#')
        self.batch_tree.heading('accuracy', text='Acc%')
        self.batch_tree.heading('return', text='Ret%')
        
        self.batch_tree.column('date', width=65)
        self.batch_tree.column('time', width=45)
        self.batch_tree.column('label', width=65)
        self.batch_tree.column('stocks', width=28)
        self.batch_tree.column('accuracy', width=45)
        self.batch_tree.column('return', width=50)
        
        batch_scroll = ttk.Scrollbar(batch_frame, orient=tk.VERTICAL, command=self.batch_tree.yview)
        self.batch_tree.configure(yscrollcommand=batch_scroll.set)
        
        self.batch_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        batch_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.batch_tree.bind('<<TreeviewSelect>>', self.on_batch_select)
        self.batch_tree.bind('<Double-Button-1>', self.on_batch_double_click)
        
        # Style the treeview
        self.batch_tree.tag_configure('winner', background='#14532d', foreground='#22c55e')
        self.batch_tree.tag_configure('loser', background='#450a0a', foreground='#ef4444')
        self.batch_tree.tag_configure('pending', background='#242d3d', foreground='#f59e0b')
        self.batch_tree.tag_configure('today', background='#1e3a5f', foreground='#3b82f6')
        
        # Control buttons - cleaner styling
        btn_frame = tk.Frame(left_panel, bg='#242d3d')
        btn_frame.pack(fill=tk.X, padx=8, pady=8)
        
        tk.Button(btn_frame, text="🔄 Update Selected", command=self.update_selected_batch,
                 bg='#00d4aa', fg='#0f1419', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2').pack(fill=tk.X, pady=2)
        
        tk.Button(btn_frame, text="🔄 Update All Batches", command=self.update_all_batches,
                 bg='#3b82f6', fg='white', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2').pack(fill=tk.X, pady=2)
        
        tk.Button(btn_frame, text="📄 Export Report", command=self.export_report,
                 bg='#f59e0b', fg='#0f1419', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2').pack(fill=tk.X, pady=2)
        
        tk.Button(btn_frame, text="✏️ Edit Label", command=self.edit_batch_label,
                 bg='#8b5cf6', fg='white', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2').pack(fill=tk.X, pady=2)
        
        tk.Button(btn_frame, text="🗑️ Delete Batch", command=self.delete_selected_batch,
                 bg='#ef4444', fg='white', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2').pack(fill=tk.X, pady=2)
        
        # Separator
        tk.Frame(btn_frame, height=1, bg='#374151').pack(fill=tk.X, pady=8)
        
        tk.Button(btn_frame, text="📊 Signal Analysis", command=self.analyze_signals,
                 bg='#e67e22', fg='white', font=('Arial', 9, 'bold')).pack(fill=tk.X, pady=2)
        
        # === RIGHT PANEL: Batch Details ===
        right_panel = tk.Frame(main, bg='#2d2d4a')
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Batch header with detailed info
        batch_header = tk.Frame(right_panel, bg='#2d2d4a')
        batch_header.pack(fill=tk.X, padx=15, pady=10)
        
        self.batch_title = tk.Label(batch_header, text="Select a batch to view details",
                                    font=('Arial', 16, 'bold'), bg='#2d2d4a', fg='#00d4ff')
        self.batch_title.pack(anchor=tk.W)
        
        self.batch_subtitle = tk.Label(batch_header, text="",
                                       font=('Arial', 10), bg='#2d2d4a', fg='#888')
        self.batch_subtitle.pack(anchor=tk.W)
        
        # Stats cards row
        stats_frame = tk.Frame(right_panel, bg='#2d2d4a')
        stats_frame.pack(fill=tk.X, padx=15, pady=10)
        
        self.stat_cards = {}
        stats = [
            ('stocks', 'Stocks', '#4ecdc4'),
            ('buys', 'BUY Calls', '#6bcb77'),
            ('avoids', 'AVOID Calls', '#ff6b6b'),
            ('correct', '✅ Correct', '#00ff88'),
            ('wrong', '❌ Wrong', '#ff4444'),
            ('pending', '⏳ Pending', '#ffd93d'),
            ('accuracy', 'Accuracy', '#a66cff'),
            ('avg_return', 'Avg Return', '#4d96ff')
        ]
        
        for key, label, color in stats:
            card = tk.Frame(stats_frame, bg='#1a1a2e', padx=12, pady=8)
            card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=2)
            
            value_label = tk.Label(card, text="--", font=('Arial', 18, 'bold'),
                                   bg='#1a1a2e', fg=color)
            value_label.pack()
            
            tk.Label(card, text=label, font=('Arial', 8),
                    bg='#1a1a2e', fg='#888').pack()
            
            self.stat_cards[key] = value_label
        
        # Performance timeline (shows how batch performed over time)
        timeline_frame = tk.Frame(right_panel, bg='#1a1a2e', height=95)
        timeline_frame.pack(fill=tk.X, padx=15, pady=5)
        timeline_frame.pack_propagate(False)
        
        tk.Label(timeline_frame, text="📈 PERFORMANCE TIMELINE", font=('Arial', 10, 'bold'),
                bg='#1a1a2e', fg='#ffd93d').pack(anchor=tk.W, padx=10, pady=5)
        
        self.timeline_labels = {}
        timeline_row = tk.Frame(timeline_frame, bg='#1a1a2e')
        timeline_row.pack(fill=tk.X, padx=10)
        
        periods = [('1D', 'day1'), ('1W', 'week1'), ('2W', 'week2'), ('1M', 'month1'), ('3M', 'month3')]
        for text, key in periods:
            frame = tk.Frame(timeline_row, bg='#2d2d4a', padx=15, pady=5)
            frame.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
            
            tk.Label(frame, text=text, font=('Arial', 9, 'bold'),
                    bg='#2d2d4a', fg='#888').pack()
            
            val_label = tk.Label(frame, text="--", font=('Arial', 12, 'bold'),
                                bg='#2d2d4a', fg='#4ecdc4')
            val_label.pack()
            
            self.timeline_labels[key] = val_label
        
        # Predictions table
        table_frame = tk.Frame(right_panel, bg='#2d2d4a')
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        columns = ('ticker', 'source', 'verdict', 'score', 'entry', 'current', 'return', '1w', '1m', 'status')
        self.pred_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=14)
        
        self.pred_tree.heading('ticker', text='Ticker')
        self.pred_tree.heading('source', text='Source')
        self.pred_tree.heading('verdict', text='Verdict')
        self.pred_tree.heading('score', text='Score')
        self.pred_tree.heading('entry', text='Entry $')
        self.pred_tree.heading('current', text='Now $')
        self.pred_tree.heading('return', text='Return')
        self.pred_tree.heading('1w', text='1W')
        self.pred_tree.heading('1m', text='1M')
        self.pred_tree.heading('status', text='Status')
        
        self.pred_tree.column('ticker', width=70)
        self.pred_tree.column('source', width=70)
        self.pred_tree.column('verdict', width=90)
        self.pred_tree.column('score', width=50)
        self.pred_tree.column('entry', width=65)
        self.pred_tree.column('current', width=65)
        self.pred_tree.column('return', width=65)
        self.pred_tree.column('1w', width=45)
        self.pred_tree.column('1m', width=45)
        self.pred_tree.column('status', width=85)
        
        pred_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.pred_tree.yview)
        self.pred_tree.configure(yscrollcommand=pred_scroll.set)
        
        self.pred_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        pred_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind double-click to show stock journey
        self.pred_tree.bind('<Double-1>', self.show_stock_journey)
        
        # Row colors - Performance-based
        self.pred_tree.tag_configure('big_win', background='#1a4d1a', foreground='#00ff88')
        self.pred_tree.tag_configure('win', background='#1a3d1a', foreground='#88ff88')
        self.pred_tree.tag_configure('loss', background='#3d1a1a', foreground='#ff6b6b')
        self.pred_tree.tag_configure('big_loss', background='#4d1a1a', foreground='#ff4444')
        self.pred_tree.tag_configure('pending', background='#2d2d4a', foreground='#ffd93d')
        
        # Source-based colors (for pending items)
        self.pred_tree.tag_configure('ml_pick', background='#1a2d3d', foreground='#00ffaa')  # ML picks - teal
        self.pred_tree.tag_configure('breakout', background='#1a2d4a', foreground='#4ecdc4')  # Breakout - blue
        self.pred_tree.tag_configure('prebreakout', background='#2d1a3d', foreground='#bb86fc')  # Pre-breakout - purple
        self.pred_tree.tag_configure('custom', background='#3d2d1a', foreground='#ffa726')  # Custom - orange
        
        # Color legend
        legend_frame = tk.Frame(right_panel, bg='#2d2d4a')
        legend_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(legend_frame, text="Source Colors:", font=('Arial', 9), 
                 bg='#2d2d4a', fg='#888').pack(side=tk.LEFT, padx=5)
        
        legends = [
            ("🧠 ML Pick", '#00ffaa'),
            ("📊 Breakout", '#4ecdc4'),
            ("🔮 Pre-Break", '#bb86fc'),
            ("🎯 Custom", '#ffa726'),
        ]
        for text, color in legends:
            tk.Label(legend_frame, text=text, font=('Arial', 9, 'bold'),
                    bg='#2d2d4a', fg=color).pack(side=tk.LEFT, padx=8)
    
    def open_backtester(self):
        """Open the Backtester in a new window"""
        import subprocess
        backtester_path = Path(__file__).parent / "backtester.py"
        if backtester_path.exists():
            subprocess.Popen(["python", str(backtester_path)], 
                           creationflags=subprocess.CREATE_NEW_CONSOLE)
            self.status.config(text="🧪 Backtester opened!")
        else:
            from tkinter import messagebox
            messagebox.showerror("Error", f"Backtester not found:\n{backtester_path}")
    
    def open_ml_analyzer(self):
        """Open the ML Analyzer in a new window"""
        import subprocess
        ml_path = Path(__file__).parent / "ml_analyzer.py"
        if ml_path.exists():
            subprocess.Popen(["python", str(ml_path)], 
                           creationflags=subprocess.CREATE_NEW_CONSOLE)
            self.status.config(text="🧠 ML Analyzer opened!")
        else:
            from tkinter import messagebox
            messagebox.showerror("Error", f"ML Analyzer not found:\n{ml_path}")
    
    def refresh_batches(self):
        """Refresh the batch list"""
        self.batch_tree.delete(*self.batch_tree.get_children())
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get all batches with stats
        base_query = '''
            SELECT b.id, b.scan_date, b.scan_datetime, b.stock_count, b.requested_by,
                   COUNT(CASE WHEN p.correct_1m = 1 THEN 1 END) as correct,
                   COUNT(CASE WHEN p.correct_1m = 0 THEN 1 END) as wrong,
                   AVG(CASE WHEN p.current_price AND p.scan_price 
                       THEN ((p.current_price - p.scan_price) / p.scan_price * 100) END) as avg_return
            FROM batches b
            LEFT JOIN predictions p ON p.batch_id = b.id
            GROUP BY b.id
            ORDER BY b.scan_datetime DESC
        '''
        
        c.execute(base_query)
        batches = c.fetchall()
        
        total_predictions = 0
        total_correct = 0
        total_wrong = 0
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        for batch_id, scan_date, scan_datetime, stock_count, requested_by, correct, wrong, avg_return in batches:
            # Parse datetime for display
            try:
                dt = datetime.fromisoformat(scan_datetime)
                time_str = dt.strftime('%H:%M')
                date_str = dt.strftime('%m/%d')
            except:
                time_str = "--"
                date_str = scan_date
            
            # Truncate label if too long
            label = (requested_by or "")[:8]
            
            # Calculate accuracy
            evaluated = (correct or 0) + (wrong or 0)
            if evaluated > 0:
                acc = (correct / evaluated) * 100
                acc_str = f"{acc:.0f}%"
            else:
                acc_str = "⏳"
            
            # Format return
            if avg_return is not None:
                ret_str = f"{avg_return:+.1f}%"
            else:
                ret_str = "--"
            
            # Determine tag/color
            if evaluated > 0:
                if (correct / evaluated) >= 0.6:
                    tag = 'winner'
                else:
                    tag = 'loser'
            elif scan_date == today:
                tag = 'today'
            else:
                tag = 'pending'
            
            self.batch_tree.insert('', tk.END, iid=str(batch_id), values=(
                date_str, time_str, label, stock_count or 0, acc_str, ret_str
            ), tags=(tag,))
            
            total_predictions += stock_count or 0
            total_correct += correct or 0
            total_wrong += wrong or 0
        
        # Update header stats
        total_evaluated = total_correct + total_wrong
        if total_evaluated > 0:
            overall_acc = (total_correct / total_evaluated) * 100
            self.header_stats.config(
                text=f"📊 {len(batches)} batches | {total_predictions} predictions | "
                     f"Accuracy: {overall_acc:.1f}% ({total_correct}/{total_evaluated})",
                fg='#00ff88' if overall_acc >= 60 else '#ff6b6b'
            )
        else:
            self.header_stats.config(
                text=f"📊 {len(batches)} batches | {total_predictions} predictions | Awaiting results",
                fg='#ffd93d'
            )
        
        conn.close()
    
    def on_batch_select(self, event):
        """Handle batch selection"""
        selection = self.batch_tree.selection()
        if not selection:
            return
        
        self.selected_batch_id = int(selection[0])
        self.load_batch_details()
    
    def on_batch_double_click(self, event):
        """Handle double-click to open report"""
        selection = self.batch_tree.selection()
        if not selection:
            return
        
        batch_id = int(selection[0])
        self.export_batch_report(batch_id)
    
    def load_batch_details(self):
        """Load details for selected batch"""
        if not self.selected_batch_id:
            return
        
        self.pred_tree.delete(*self.pred_tree.get_children())
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get batch info
        c.execute('''
            SELECT batch_name, scan_datetime, scan_date, stock_count, source_type, notes
            FROM batches WHERE id = ?
        ''', (self.selected_batch_id,))
        
        batch = c.fetchone()
        if not batch:
            conn.close()
            return
        
        batch_name, scan_datetime, scan_date, stock_count, source_type, notes = batch
        
        # Format header
        try:
            dt = datetime.fromisoformat(scan_datetime)
            date_display = dt.strftime('%B %d, %Y at %I:%M %p')
        except:
            date_display = scan_date
        
        self.batch_title.config(text=f"📅 {date_display}")
        self.batch_subtitle.config(text=f"Source: {source_type} | {notes or 'Scan batch'}")
        
        # Get predictions for this batch
        c.execute('''
            SELECT ticker, name, verdict, breakout_score, scan_price, 
                   current_price, price_1w, price_1m, correct_1w, correct_1m, source
            FROM predictions
            WHERE batch_id = ?
            ORDER BY breakout_score DESC
        ''', (self.selected_batch_id,))
        
        predictions = c.fetchall()
        
        # Calculate stats
        buys = 0
        avoids = 0
        correct = 0
        wrong = 0
        pending = 0
        total_return = 0
        return_count = 0
        
        for ticker, name, verdict, score, entry, current, price_1w, price_1m, correct_1w, correct_1m, source in predictions:
            # Count verdicts
            if verdict and any(x in verdict for x in ['BUY', '🚀', '📈']):
                buys += 1
            elif verdict and any(x in verdict for x in ['AVOID', 'CAUTION', '🛑', '⚠️']):
                avoids += 1
            
            # Count accuracy
            if correct_1m == 1:
                correct += 1
            elif correct_1m == 0:
                wrong += 1
            else:
                pending += 1
            
            # Calculate return
            display_price = current or price_1m or entry
            if entry and display_price:
                ret = ((display_price - entry) / entry) * 100
                ret_str = f"{ret:+.1f}%"
                total_return += ret
                return_count += 1
            else:
                ret = 0
                ret_str = "--"
            
            # 1W status
            if correct_1w == 1:
                w1_str = "✅"
            elif correct_1w == 0:
                w1_str = "❌"
            else:
                w1_str = "⏳"
            
            # 1M status
            if correct_1m == 1:
                m1_str = "✅"
            elif correct_1m == 0:
                m1_str = "❌"
            else:
                m1_str = "⏳"
            
            # Determine source display and tag
            source_display = "📊"  # Default
            source_tag = 'breakout'
            if source:
                source_upper = source.upper()
                if 'ML' in source_upper:
                    source_display = "🧠 ML"
                    source_tag = 'ml_pick'
                elif 'PRE' in source_upper:
                    source_display = "🔮 Pre"
                    source_tag = 'prebreakout'
                elif 'CUSTOM' in source_upper:
                    source_display = "🎯 Man"
                    source_tag = 'custom'
                else:
                    source_display = "📊 Brk"
                    source_tag = 'breakout'
            
            # Overall status - combine performance with source
            if correct_1m == 1:
                status = "✅ CORRECT"
                tag = 'big_win' if ret > 10 else 'win'
            elif correct_1m == 0:
                status = "❌ WRONG"
                tag = 'big_loss' if ret < -10 else 'loss'
            else:
                status = "⏳ PENDING"
                tag = source_tag  # Use source color for pending items
            
            self.pred_tree.insert('', tk.END, values=(
                ticker,
                source_display,
                verdict[:10] if verdict else "",
                score or 0,
                f"${entry:.2f}" if entry else "--",
                f"${display_price:.2f}" if display_price else "--",
                ret_str,
                w1_str,
                m1_str,
                status
            ), tags=(tag,))
        
        conn.close()
        
        # Update stat cards
        self.stat_cards['stocks'].config(text=str(len(predictions)))
        self.stat_cards['buys'].config(text=str(buys))
        self.stat_cards['avoids'].config(text=str(avoids))
        self.stat_cards['correct'].config(text=str(correct))
        self.stat_cards['wrong'].config(text=str(wrong))
        self.stat_cards['pending'].config(text=str(pending))
        
        evaluated = correct + wrong
        if evaluated > 0:
            acc = (correct / evaluated) * 100
            self.stat_cards['accuracy'].config(text=f"{acc:.0f}%",
                fg='#00ff88' if acc >= 60 else '#ff6b6b')
        else:
            self.stat_cards['accuracy'].config(text="--", fg='#ffd93d')
        
        if return_count > 0:
            avg_ret = total_return / return_count
            self.stat_cards['avg_return'].config(text=f"{avg_ret:+.1f}%",
                fg='#00ff88' if avg_ret > 0 else '#ff6b6b')
        else:
            self.stat_cards['avg_return'].config(text="--", fg='#888')
        
        # Update timeline (placeholder - would need historical tracking)
        self.update_timeline(self.selected_batch_id)
    
    def update_timeline(self, batch_id):
        """Update performance timeline for batch"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get batch scan date
        c.execute("SELECT scan_date FROM batches WHERE id = ?", (batch_id,))
        result = c.fetchone()
        if not result:
            conn.close()
            return
        
        scan_date = result[0]
        scan_dt = datetime.fromisoformat(scan_date) if scan_date else datetime.now()
        now = datetime.now()
        days_elapsed = (now - scan_dt).days
        
        # Calculate returns at different periods
        c.execute('''
            SELECT AVG(CASE WHEN current_price AND scan_price 
                   THEN ((current_price - scan_price) / scan_price * 100) END) as avg_return,
                   AVG(CASE WHEN price_1w AND scan_price 
                   THEN ((price_1w - scan_price) / scan_price * 100) END) as avg_1w,
                   AVG(CASE WHEN price_1m AND scan_price 
                   THEN ((price_1m - scan_price) / scan_price * 100) END) as avg_1m
            FROM predictions WHERE batch_id = ?
        ''', (batch_id,))
        
        result = c.fetchone()
        conn.close()
        
        avg_return, avg_1w, avg_1m = result if result else (None, None, None)
        
        # Update timeline labels based on days elapsed
        periods = {
            'day1': (1, avg_return if days_elapsed >= 1 else None),
            'week1': (7, avg_1w if days_elapsed >= 7 else None),
            'week2': (14, avg_return if days_elapsed >= 14 else None),
            'month1': (30, avg_1m if days_elapsed >= 30 else None),
            'month3': (90, avg_return if days_elapsed >= 90 else None)
        }
        
        for key, (required_days, value) in periods.items():
            if days_elapsed < required_days:
                self.timeline_labels[key].config(text="--", fg='#555')
            elif value is not None:
                color = '#00ff88' if value > 0 else '#ff6b6b'
                self.timeline_labels[key].config(text=f"{value:+.1f}%", fg=color)
            else:
                self.timeline_labels[key].config(text="N/A", fg='#666')
    
    def update_selected_batch(self):
        """Update prices for selected batch"""
        if not self.selected_batch_id:
            messagebox.showwarning("No Selection", "Select a batch first!")
            return
        
        self.status.config(text="Updating batch...")
        
        def update():
            self._update_batch_prices(self.selected_batch_id)
            self.root.after(0, self.load_batch_details)
            self.root.after(0, self.refresh_batches)
            self.root.after(0, lambda: self.status.config(text="✅ Update complete!"))
        
        threading.Thread(target=update, daemon=True).start()
    
    def update_all_batches(self):
        """Update prices for all batches"""
        if not messagebox.askyesno("Update All", 
            "Update ALL batches? This may take several minutes."):
            return
        
        self.status.config(text="Updating all batches...")
        
        def update():
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            # Process OLDEST batches first - they need 1M/3M updates more urgently
            c.execute("SELECT id FROM batches ORDER BY scan_datetime ASC")
            batch_ids = [row[0] for row in c.fetchall()]
            conn.close()
            
            for i, batch_id in enumerate(batch_ids):
                self.root.after(0, lambda n=i+1, t=len(batch_ids): 
                               self.status.config(text=f"Updating batch {n}/{t}..."))
                self._update_batch_prices(batch_id)
            
            self.root.after(0, self.refresh_batches)
            if self.selected_batch_id:
                self.root.after(0, self.load_batch_details)
            self.root.after(0, lambda: self.status.config(text="✅ All batches updated!"))
        
        threading.Thread(target=update, daemon=True).start()
    
    def _update_batch_prices(self, batch_id):
        """Internal method to update prices for a batch with full journey tracking"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Include existing milestone prices so we don't overwrite them
        c.execute('''
            SELECT id, ticker, scan_date, scan_price, verdict,
                   price_1w, price_1m, price_3m, price_6m
            FROM predictions WHERE batch_id = ?
        ''', (batch_id,))
        
        predictions = c.fetchall()
        now = datetime.now()
        
        for row in predictions:
            pred_id, ticker, scan_date, scan_price, verdict = row[:5]
            existing_1w, existing_1m, existing_3m, existing_6m = row[5:9]
            
            try:
                stock = yf.Ticker(ticker)
                scan_dt = datetime.fromisoformat(scan_date)
                days_elapsed = (now - scan_dt).days
                
                # Fetch historical data from scan date to now
                hist = stock.history(start=scan_dt.strftime('%Y-%m-%d'), 
                                    end=(now + timedelta(days=1)).strftime('%Y-%m-%d'))
                
                if hist is None or hist.empty or 'Close' not in hist.columns:
                    # Fallback to current price only
                    info = stock.info
                    current_price = info.get('currentPrice') or info.get('regularMarketPrice')
                    if current_price:
                        c.execute("UPDATE predictions SET current_price = ?, last_updated = ? WHERE id = ?",
                                 (current_price, now.isoformat(), pred_id))
                    time.sleep(0.15)
                    continue
                
                # Build price history JSON
                price_history = {}
                for date, row_data in hist.iterrows():
                    day_num = (date.to_pydatetime().replace(tzinfo=None) - scan_dt).days
                    if day_num >= 0:
                        price_history[day_num] = round(float(row_data['Close']), 2)
                
                current_price = float(hist.iloc[-1]['Close'])
                
                is_bullish = verdict and any(x in verdict for x in ['BUY', '🚀', '📈'])
                is_bearish = verdict and any(x in verdict for x in ['AVOID', 'CAUTION', '🛑', '⚠️'])
                
                updates = {
                    'current_price': current_price,
                    'last_updated': now.isoformat(),
                    'price_history': json.dumps(price_history)
                }
                
                # Calculate peak metrics within timeframes
                def calc_peak_in_range(start_day, end_day):
                    """Calculate max price and day it occurred within a range"""
                    prices_in_range = {d: p for d, p in price_history.items() 
                                      if start_day <= d <= end_day}
                    if not prices_in_range:
                        return None, None, None
                    max_day = max(prices_in_range.keys(), key=lambda d: prices_in_range[d])
                    max_price = prices_in_range[max_day]
                    max_gain = ((max_price - scan_price) / scan_price) * 100
                    return max_price, max_gain, max_day
                
                # 1 Week peak (days 0-7)
                if days_elapsed >= 7:
                    max_price_1w, max_gain_1w, days_to_peak_1w = calc_peak_in_range(0, 7)
                    if max_price_1w:
                        updates['max_price_1w'] = max_price_1w
                        updates['max_gain_1w'] = max_gain_1w
                        updates['days_to_peak_1w'] = days_to_peak_1w
                    
                    # Lock milestone price if not set
                    if existing_1w is None:
                        # Get price at day 7
                        price_at_1w = price_history.get(7) or price_history.get(6) or price_history.get(8)
                        if price_at_1w:
                            updates['price_1w'] = price_at_1w
                            price_change_1w = ((price_at_1w - scan_price) / scan_price) * 100
                            if is_bullish:
                                updates['correct_1w'] = 1 if price_change_1w >= 2 else 0
                            elif is_bearish:
                                updates['correct_1w'] = 1 if price_change_1w <= -2 else 0
                
                # 1 Month peak (days 0-30)
                if days_elapsed >= 30:
                    max_price_1m, max_gain_1m, days_to_peak_1m = calc_peak_in_range(0, 30)
                    if max_price_1m:
                        updates['max_price_1m'] = max_price_1m
                        updates['max_gain_1m'] = max_gain_1m
                        updates['days_to_peak_1m'] = days_to_peak_1m
                        # Calculate drawdown from peak to end of month
                        price_at_30 = price_history.get(30) or price_history.get(29) or price_history.get(31)
                        if price_at_30 and max_price_1m > 0:
                            updates['peak_drawdown_1m'] = ((price_at_30 - max_price_1m) / max_price_1m) * 100
                    
                    # Lock milestone price if not set
                    if existing_1m is None:
                        price_at_1m = price_history.get(30) or price_history.get(29) or price_history.get(31)
                        if price_at_1m:
                            updates['price_1m'] = price_at_1m
                            price_change_1m = ((price_at_1m - scan_price) / scan_price) * 100
                            if is_bullish:
                                updates['correct_1m'] = 1 if price_change_1m >= 2 else 0
                            elif is_bearish:
                                updates['correct_1m'] = 1 if price_change_1m <= -2 else 0
                
                # 3 Months
                if days_elapsed >= 90 and existing_3m is None:
                    price_at_3m = price_history.get(90) or price_history.get(89) or price_history.get(91)
                    if price_at_3m:
                        updates['price_3m'] = price_at_3m
                        price_change_3m = ((price_at_3m - scan_price) / scan_price) * 100
                        if is_bullish:
                            updates['correct_3m'] = 1 if price_change_3m >= 2 else 0
                        elif is_bearish:
                            updates['correct_3m'] = 1 if price_change_3m <= -2 else 0
                
                # 6 Months
                if days_elapsed >= 180 and existing_6m is None:
                    price_at_6m = price_history.get(180) or price_history.get(179) or price_history.get(181)
                    if price_at_6m:
                        updates['price_6m'] = price_at_6m
                        price_change_6m = ((price_at_6m - scan_price) / scan_price) * 100
                        if is_bullish:
                            updates['correct_6m'] = 1 if price_change_6m >= 2 else 0
                        elif is_bearish:
                            updates['correct_6m'] = 1 if price_change_6m <= -2 else 0
                
                set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
                c.execute(f"UPDATE predictions SET {set_clause} WHERE id = ?",
                         list(updates.values()) + [pred_id])
                
                # Small delay to avoid yfinance rate limiting
                time.sleep(0.15)
            
            except Exception as e:
                print(f"Error updating {ticker}: {e}")
        
        conn.commit()
        conn.close()
        
        # Update news prices if scorer available
        if NEWS_SCORER_AVAILABLE:
            try:
                scorer = MacroNewsScorer()
                updated = scorer.update_stock_news_prices()
                if updated > 0:
                    print(f"📰 Updated prices for {updated} news events")
            except Exception as e:
                print(f"News price update error: {e}")
    
    def show_stock_journey(self, event):
        """Show detailed stock journey popup when double-clicking a prediction"""
        selection = self.pred_tree.selection()
        if not selection:
            return
        
        item = self.pred_tree.item(selection[0])
        ticker = item['values'][0]  # ticker is first column
        
        # Get full prediction data from database
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute('''
            SELECT ticker, name, scan_date, scan_price, verdict, breakout_score,
                   risk_score, source, signals, price_1w, price_1m, price_3m, price_6m,
                   current_price, correct_1w, correct_1m, correct_3m, correct_6m, last_updated,
                   price_history, max_gain_1w, max_gain_1m, days_to_peak_1w, days_to_peak_1m, peak_drawdown_1m
            FROM predictions
            WHERE ticker = ? AND batch_id = ?
        ''', (ticker, self.selected_batch_id))
        
        row = c.fetchone()
        conn.close()
        
        if not row:
            return
        
        (ticker, name, scan_date, scan_price, verdict, breakout_score,
         risk_score, source, signals, price_1w, price_1m, price_3m, price_6m,
         current_price, correct_1w, correct_1m, correct_3m, correct_6m, last_updated,
         price_history_json, max_gain_1w, max_gain_1m, days_to_peak_1w, days_to_peak_1m, peak_drawdown_1m) = row
        
        # Parse price history from DB
        price_history = {}
        if price_history_json:
            try:
                price_history = {int(k): v for k, v in json.loads(price_history_json).items()}
            except:
                pass
        
        # If no price history in DB, fetch it live
        if not price_history and HAS_MATPLOTLIB:
            try:
                stock = yf.Ticker(ticker)
                scan_dt = datetime.fromisoformat(scan_date)
                now = datetime.now()
                hist = stock.history(start=scan_dt.strftime('%Y-%m-%d'), 
                                    end=(now + timedelta(days=1)).strftime('%Y-%m-%d'))
                if hist is not None and not hist.empty and 'Close' in hist.columns:
                    for date, row_data in hist.iterrows():
                        day_num = (date.to_pydatetime().replace(tzinfo=None) - scan_dt).days
                        if day_num >= 0:
                            price_history[day_num] = round(float(row_data['Close']), 2)
            except:
                pass
        
        # Create popup window - fullscreen/maximized
        popup = tk.Toplevel(self.root)
        popup.title(f"📊 {ticker} - Price Journey")
        popup.configure(bg='#1a1a2e')
        popup.transient(self.root)
        popup.grab_set()
        
        # Get screen size and set window to 90% of screen
        screen_width = popup.winfo_screenwidth()
        screen_height = popup.winfo_screenheight()
        window_width = min(900, int(screen_width * 0.7))
        window_height = min(950, int(screen_height * 0.9))
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2 - 30
        popup.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # Make it scrollable
        canvas = tk.Canvas(popup, bg='#1a1a2e', highlightthickness=0)
        scrollbar = ttk.Scrollbar(popup, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='#1a1a2e')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        
        # Bind mousewheel
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Header
        header = tk.Frame(scrollable_frame, bg='#2d2d4a')
        header.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(header, text=f"📊 {ticker}", font=('Arial', 20, 'bold'),
                bg='#2d2d4a', fg='#00ff88').pack(side=tk.LEFT, padx=10)
        tk.Label(header, text=name or "", font=('Arial', 12),
                bg='#2d2d4a', fg='#888').pack(side=tk.LEFT, padx=10)
        tk.Label(header, text=f"Source: {source}", font=('Arial', 10),
                bg='#2d2d4a', fg='#9966ff').pack(side=tk.RIGHT, padx=10)
        
        # Scan info
        info_frame = tk.Frame(scrollable_frame, bg='#1a1a2e')
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(info_frame, text=f"Scan Date: {scan_date}", font=('Arial', 11),
                bg='#1a1a2e', fg='white').pack(anchor=tk.W)
        tk.Label(info_frame, text=f"Entry Price: ${scan_price:.2f}", font=('Arial', 11),
                bg='#1a1a2e', fg='white').pack(anchor=tk.W)
        tk.Label(info_frame, text=f"Verdict: {verdict}", font=('Arial', 11),
                bg='#1a1a2e', fg='#ffd93d').pack(anchor=tk.W)
        tk.Label(info_frame, text=f"Score: {breakout_score} pts", font=('Arial', 11),
                bg='#1a1a2e', fg='white').pack(anchor=tk.W)
        
        # Calculate chart width based on window
        chart_width = window_width - 60
        
        # === PRICE CHART ===
        if HAS_MATPLOTLIB and price_history:
            chart_label = tk.Label(scrollable_frame, text="📈 PRICE CHART", font=('Arial', 14, 'bold'),
                                  bg='#1a1a2e', fg='#00d4ff')
            chart_label.pack(anchor=tk.W, padx=20, pady=(10, 0))
            
            chart_frame = tk.Frame(scrollable_frame, bg='#2d2d4a')
            chart_frame.pack(fill=tk.X, padx=20, pady=10)
            
            # Create matplotlib figure with dark theme - sized to fit window
            fig_width = (chart_width - 20) / 100  # Convert pixels to inches at 100 dpi
            fig = Figure(figsize=(fig_width, 3.0), dpi=100, facecolor='#2d2d4a')
            ax = fig.add_subplot(111)
            ax.set_facecolor('#1a1a2e')
            
            # Plot price data
            days = sorted(price_history.keys())
            prices = [price_history[d] for d in days]
            
            # Main price line
            ax.plot(days, prices, color='#00d4ff', linewidth=2, label='Price')
            
            # Entry price line
            ax.axhline(y=scan_price, color='#ffd93d', linestyle='--', alpha=0.7, label=f'Entry ${scan_price:.2f}')
            
            # Mark peak if exists
            if days and prices:
                max_price = max(prices)
                max_day = days[prices.index(max_price)]
                ax.scatter([max_day], [max_price], color='#00ff88', s=80, zorder=5, marker='^')
                ax.annotate(f'Peak ${max_price:.2f}', (max_day, max_price), 
                           textcoords="offset points", xytext=(0, 8), ha='center',
                           color='#00ff88', fontsize=8)
            
            # Mark milestone points
            milestone_markers = [
                (7, price_1w, '1W', '#9966ff'),
                (30, price_1m, '1M', '#ff9800'),
            ]
            for day, price, label, color in milestone_markers:
                if day in price_history:
                    ax.axvline(x=day, color=color, linestyle=':', alpha=0.5)
                    ax.scatter([day], [price_history[day]], color=color, s=50, zorder=4)
            
            # Style
            ax.tick_params(colors='white', labelsize=8)
            ax.spines['bottom'].set_color('#3d3d5a')
            ax.spines['top'].set_color('#3d3d5a')
            ax.spines['left'].set_color('#3d3d5a')
            ax.spines['right'].set_color('#3d3d5a')
            ax.set_xlabel('Days Since Scan', color='white', fontsize=9)
            ax.set_ylabel('Price ($)', color='white', fontsize=9)
            ax.grid(True, alpha=0.2, color='#3d3d5a')
            
            # Adjust margins to fit everything
            fig.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.15)
            
            # Embed in tkinter
            chart_canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            chart_canvas.draw()
            chart_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            
            # Peak stats below chart - split into separate lines for readability
            if max_gain_1w is not None or max_gain_1m is not None:
                peak_frame = tk.Frame(scrollable_frame, bg='#2d2d4a')
                peak_frame.pack(fill=tk.X, padx=20, pady=(0, 10))
                
                tk.Label(peak_frame, text="🏔️ PEAK PERFORMANCE:", font=('Arial', 10, 'bold'),
                        bg='#2d2d4a', fg='#00ff88', padx=10, pady=(5, 2)).pack(anchor=tk.W)
                
                peak_details = ""
                if max_gain_1w is not None:
                    sign = "+" if max_gain_1w >= 0 else ""
                    peak_details += f"   1W Peak: {sign}{max_gain_1w:.1f}% on day {days_to_peak_1w}"
                if max_gain_1m is not None:
                    sign = "+" if max_gain_1m >= 0 else ""
                    peak_details += f"   |   1M Peak: {sign}{max_gain_1m:.1f}% on day {days_to_peak_1m}"
                    if peak_drawdown_1m is not None and peak_drawdown_1m < 0:
                        peak_details += f"   |   📉 Drawdown from peak: {peak_drawdown_1m:.1f}%"
                
                tk.Label(peak_frame, text=peak_details, font=('Arial', 10),
                        bg='#2d2d4a', fg='white', padx=10, pady=(0, 5)).pack(anchor=tk.W)
        elif HAS_MATPLOTLIB and not price_history:
            # Show message when no chart data available
            no_chart_frame = tk.Frame(scrollable_frame, bg='#2d2d4a')
            no_chart_frame.pack(fill=tk.X, padx=20, pady=10)
            tk.Label(no_chart_frame, text="📈 PRICE CHART: No historical data available", 
                    font=('Arial', 11), bg='#2d2d4a', fg='#888888', pady=10).pack()
        
        # Divider
        tk.Frame(scrollable_frame, bg='#3d3d5a', height=2).pack(fill=tk.X, padx=20, pady=10)
        
        # Price Journey Section
        journey_label = tk.Label(scrollable_frame, text="📈 MILESTONE PRICES", font=('Arial', 14, 'bold'),
                                bg='#1a1a2e', fg='#00d4ff')
        journey_label.pack(anchor=tk.W, padx=20)
        
        journey_frame = tk.Frame(scrollable_frame, bg='#2d2d4a')
        journey_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Calculate returns
        def calc_return(price):
            if price and scan_price:
                return ((price - scan_price) / scan_price) * 100
            return None
        
        def format_return(pct, correct):
            if pct is None:
                return "⏳ Pending", "#888"
            elif pct >= 2:
                status = "✅ CORRECT" if correct == 1 else ""
                return f"+{pct:.1f}% {status}", "#00ff88"
            elif pct <= -2:
                status = "❌ WRONG" if correct == 0 else ""
                return f"{pct:.1f}% {status}", "#ff6b6b"
            else:
                return f"{pct:+.1f}% (flat)", "#ffd93d"
        
        # Current
        current_return = calc_return(current_price)
        current_text, current_color = format_return(current_return, None)
        
        row1 = tk.Frame(journey_frame, bg='#2d2d4a')
        row1.pack(fill=tk.X, pady=5)
        tk.Label(row1, text="📍 CURRENT:", font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg='white', width=12, anchor='w').pack(side=tk.LEFT, padx=10)
        tk.Label(row1, text=f"${current_price:.2f}" if current_price else "N/A", 
                font=('Arial', 11), bg='#2d2d4a', fg='white', width=10).pack(side=tk.LEFT)
        tk.Label(row1, text=current_text, font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg=current_color).pack(side=tk.LEFT, padx=10)
        
        # 1 Week
        return_1w = calc_return(price_1w)
        text_1w, color_1w = format_return(return_1w, correct_1w)
        
        row2 = tk.Frame(journey_frame, bg='#2d2d4a')
        row2.pack(fill=tk.X, pady=5)
        tk.Label(row2, text="📅 1 WEEK:", font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg='white', width=12, anchor='w').pack(side=tk.LEFT, padx=10)
        tk.Label(row2, text=f"${price_1w:.2f}" if price_1w else "N/A", 
                font=('Arial', 11), bg='#2d2d4a', fg='white', width=10).pack(side=tk.LEFT)
        tk.Label(row2, text=text_1w, font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg=color_1w).pack(side=tk.LEFT, padx=10)
        
        # 1 Month
        return_1m = calc_return(price_1m)
        text_1m, color_1m = format_return(return_1m, correct_1m)
        
        row3 = tk.Frame(journey_frame, bg='#2d2d4a')
        row3.pack(fill=tk.X, pady=5)
        tk.Label(row3, text="📅 1 MONTH:", font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg='white', width=12, anchor='w').pack(side=tk.LEFT, padx=10)
        tk.Label(row3, text=f"${price_1m:.2f}" if price_1m else "N/A", 
                font=('Arial', 11), bg='#2d2d4a', fg='white', width=10).pack(side=tk.LEFT)
        tk.Label(row3, text=text_1m, font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg=color_1m).pack(side=tk.LEFT, padx=10)
        
        # 3 Months
        return_3m = calc_return(price_3m)
        text_3m, color_3m = format_return(return_3m, correct_3m)
        
        row4 = tk.Frame(journey_frame, bg='#2d2d4a')
        row4.pack(fill=tk.X, pady=5)
        tk.Label(row4, text="📅 3 MONTHS:", font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg='white', width=12, anchor='w').pack(side=tk.LEFT, padx=10)
        tk.Label(row4, text=f"${price_3m:.2f}" if price_3m else "N/A", 
                font=('Arial', 11), bg='#2d2d4a', fg='white', width=10).pack(side=tk.LEFT)
        tk.Label(row4, text=text_3m, font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg=color_3m).pack(side=tk.LEFT, padx=10)
        
        # 6 Months
        return_6m = calc_return(price_6m)
        text_6m, color_6m = format_return(return_6m, correct_6m)
        
        row5 = tk.Frame(journey_frame, bg='#2d2d4a')
        row5.pack(fill=tk.X, pady=5)
        tk.Label(row5, text="📅 6 MONTHS:", font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg='white', width=12, anchor='w').pack(side=tk.LEFT, padx=10)
        tk.Label(row5, text=f"${price_6m:.2f}" if price_6m else "N/A", 
                font=('Arial', 11), bg='#2d2d4a', fg='white', width=10).pack(side=tk.LEFT)
        tk.Label(row5, text=text_6m, font=('Arial', 11, 'bold'),
                bg='#2d2d4a', fg=color_6m).pack(side=tk.LEFT, padx=10)
        
        # Divider
        tk.Frame(scrollable_frame, bg='#3d3d5a', height=2).pack(fill=tk.X, padx=20, pady=10)
        
        # Accuracy Summary
        accuracy_label = tk.Label(scrollable_frame, text="🎯 PREDICTION ACCURACY (≥2% = Correct)", 
                                 font=('Arial', 12, 'bold'), bg='#1a1a2e', fg='#ff9800')
        accuracy_label.pack(anchor=tk.W, padx=20)
        
        acc_frame = tk.Frame(scrollable_frame, bg='#1a1a2e')
        acc_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Accuracy boxes
        for period, correct in [("1W", correct_1w), ("1M", correct_1m), ("3M", correct_3m), ("6M", correct_6m)]:
            box = tk.Frame(acc_frame, bg='#2d2d4a', padx=15, pady=10)
            box.pack(side=tk.LEFT, padx=5)
            
            if correct == 1:
                icon, color = "✅", "#00ff88"
                text = "CORRECT"
            elif correct == 0:
                icon, color = "❌", "#ff6b6b"
                text = "WRONG"
            else:
                icon, color = "⏳", "#888"
                text = "PENDING"
            
            tk.Label(box, text=period, font=('Arial', 12, 'bold'),
                    bg='#2d2d4a', fg='white').pack()
            tk.Label(box, text=icon, font=('Arial', 24),
                    bg='#2d2d4a', fg=color).pack()
            tk.Label(box, text=text, font=('Arial', 9),
                    bg='#2d2d4a', fg=color).pack()
        
        # Signals (if available)
        if signals:
            tk.Frame(scrollable_frame, bg='#3d3d5a', height=2).pack(fill=tk.X, padx=20, pady=10)
            tk.Label(scrollable_frame, text="📋 SIGNALS AT SCAN:", font=('Arial', 11, 'bold'),
                    bg='#1a1a2e', fg='#888').pack(anchor=tk.W, padx=20)
            tk.Label(scrollable_frame, text=signals, font=('Arial', 10), wraplength=550,
                    bg='#1a1a2e', fg='#aaa', justify=tk.LEFT).pack(anchor=tk.W, padx=20, pady=5)
        
        # Last updated
        if last_updated:
            tk.Label(scrollable_frame, text=f"Last updated: {last_updated[:19]}", font=('Arial', 9),
                    bg='#1a1a2e', fg='#666').pack(anchor=tk.W, padx=20, pady=(10, 5))
        
        # Close button
        tk.Button(scrollable_frame, text="Close", command=popup.destroy,
                 bg='#3d3d5a', fg='white', font=('Arial', 10),
                 padx=20, pady=5).pack(pady=10)
    
    def delete_selected_batch(self):
        """Delete the selected batch and its predictions"""
        if not self.selected_batch_id:
            messagebox.showwarning("No Selection", "Select a batch first!")
            return
        
        if not messagebox.askyesno("Confirm Delete", 
            "Delete this batch and all its predictions?\n\nThis cannot be undone!"):
            return
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        c.execute("DELETE FROM predictions WHERE batch_id = ?", (self.selected_batch_id,))
        c.execute("DELETE FROM batches WHERE id = ?", (self.selected_batch_id,))
        
        conn.commit()
        conn.close()
        
        self.selected_batch_id = None
        self.batch_title.config(text="Select a batch to view details")
        self.batch_subtitle.config(text="")
        self.pred_tree.delete(*self.pred_tree.get_children())
        
        for key in self.stat_cards:
            self.stat_cards[key].config(text="--")
        
        self.refresh_batches()
        messagebox.showinfo("Deleted", "Batch deleted successfully!")
    
    def edit_batch_label(self):
        """Edit the label (requested_by) for the selected batch"""
        if not self.selected_batch_id:
            messagebox.showwarning("No Selection", "Select a batch first!")
            return
        
        # Get current label
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT requested_by, scan_date FROM batches WHERE id = ?", (self.selected_batch_id,))
        row = c.fetchone()
        conn.close()
        
        if not row:
            return
        
        current_label = row[0] or ""
        scan_date = row[1]
        
        # Create dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Batch Label")
        dialog.geometry("350x180")
        dialog.configure(bg='#1a1a2e')
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center on parent
        dialog.geometry(f"+{self.root.winfo_x() + 200}+{self.root.winfo_y() + 200}")
        
        tk.Label(dialog, text=f"✏️ Edit Label for {scan_date}",
                font=('Arial', 12, 'bold'), bg='#1a1a2e', fg='#00d4ff').pack(pady=(20, 10))
        
        tk.Label(dialog, text="Label (e.g., friend's name, strategy):",
                font=('Arial', 10), bg='#1a1a2e', fg='white').pack(pady=5)
        
        entry = tk.Entry(dialog, font=('Arial', 12), width=25, bg='#2d2d4a', fg='white',
                        insertbackground='white')
        entry.pack(pady=10)
        entry.insert(0, current_label)
        entry.select_range(0, tk.END)
        entry.focus()
        
        btn_frame = tk.Frame(dialog, bg='#1a1a2e')
        btn_frame.pack(pady=15)
        
        def on_save():
            new_label = entry.get().strip()
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute("UPDATE batches SET requested_by = ? WHERE id = ?", 
                     (new_label or None, self.selected_batch_id))
            conn.commit()
            conn.close()
            dialog.destroy()
            self.refresh_batches()
            self.status.config(text=f"✅ Label updated to '{new_label}'" if new_label else "✅ Label cleared")
        
        def on_cancel():
            dialog.destroy()
        
        tk.Button(btn_frame, text="💾 Save", command=on_save,
                 bg='#00ff88', fg='black', font=('Arial', 10, 'bold'),
                 width=10).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="Cancel", command=on_cancel,
                 bg='#555', fg='white', font=('Arial', 10),
                 width=10).pack(side=tk.LEFT, padx=10)
        
        entry.bind('<Return>', lambda e: on_save())
        dialog.bind('<Escape>', lambda e: on_cancel())
        
        dialog.wait_window()
    
    def export_batch_report(self, batch_id):
        """Export HTML report for a specific batch"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get batch info
        c.execute("SELECT batch_name, scan_datetime, scan_date FROM batches WHERE id = ?", (batch_id,))
        batch = c.fetchone()
        if not batch:
            conn.close()
            return
        
        batch_name, scan_datetime, scan_date = batch
        
        # Get predictions
        c.execute('''
            SELECT ticker, name, verdict, breakout_score, scan_price, 
                   current_price, correct_1m
            FROM predictions WHERE batch_id = ?
            ORDER BY breakout_score DESC
        ''', (batch_id,))
        
        predictions = c.fetchall()
        conn.close()
        
        # Generate HTML
        correct = sum(1 for p in predictions if p[6] == 1)
        wrong = sum(1 for p in predictions if p[6] == 0)
        total = len(predictions)
        acc = (correct / (correct + wrong) * 100) if (correct + wrong) > 0 else 0
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Batch Report - {scan_datetime}</title>
    <style>
        body {{ font-family: Arial, sans-serif; background: #1a1a2e; color: #fff; padding: 40px; }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        h1 {{ color: #00d4ff; }}
        .stats {{ display: flex; gap: 20px; margin: 20px 0; }}
        .stat {{ background: #2d2d4a; padding: 20px; border-radius: 10px; text-align: center; flex: 1; }}
        .stat-value {{ font-size: 32px; font-weight: bold; color: #4ecdc4; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th {{ background: #2d2d4a; padding: 12px; text-align: left; color: #00d4ff; }}
        td {{ padding: 10px; border-bottom: 1px solid #333; }}
        .correct {{ color: #00ff88; }}
        .wrong {{ color: #ff6b6b; }}
        .pending {{ color: #ffd93d; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Batch Report</h1>
        <p style="color: #888;">{scan_datetime}</p>
        
        <div class="stats">
            <div class="stat">
                <div class="stat-value">{total}</div>
                <div>Predictions</div>
            </div>
            <div class="stat">
                <div class="stat-value" style="color: {'#00ff88' if acc >= 60 else '#ff6b6b'}">{acc:.0f}%</div>
                <div>Accuracy</div>
            </div>
            <div class="stat">
                <div class="stat-value" style="color: #00ff88">{correct}</div>
                <div>Correct</div>
            </div>
            <div class="stat">
                <div class="stat-value" style="color: #ff6b6b">{wrong}</div>
                <div>Wrong</div>
            </div>
        </div>
        
        <table>
            <tr><th>Ticker</th><th>Verdict</th><th>Score</th><th>Entry</th><th>Current</th><th>Return</th><th>Result</th></tr>
"""
        
        for ticker, name, verdict, score, entry, current, is_correct in predictions:
            if entry and current:
                ret = ((current - entry) / entry) * 100
                ret_str = f"{ret:+.1f}%"
            else:
                ret_str = "--"
            
            if is_correct == 1:
                result = '<span class="correct">✅ Correct</span>'
            elif is_correct == 0:
                result = '<span class="wrong">❌ Wrong</span>'
            else:
                result = '<span class="pending">⏳ Pending</span>'
            
            html += f"""
            <tr>
                <td><strong>{ticker}</strong></td>
                <td>{verdict or ''}</td>
                <td>{score or 0}</td>
                <td>${entry:.2f if entry else 0}</td>
                <td>${current:.2f if current else 0}</td>
                <td>{ret_str}</td>
                <td>{result}</td>
            </tr>
"""
        
        html += """
        </table>
    </div>
</body>
</html>
"""
        
        # Save and open
        report_path = Path(__file__).parent / f"batch_report_{batch_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        with open(report_path, 'w') as f:
            f.write(html)
        
        webbrowser.open(f'file:///{report_path}')
        self.status.config(text=f"Report opened: {report_path.name}")
    
    def export_report(self):
        """Export comprehensive report of all batches"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get all batches with stats
        c.execute('''
            SELECT b.id, b.scan_datetime, b.stock_count,
                   COUNT(CASE WHEN p.correct_1m = 1 THEN 1 END) as correct,
                   COUNT(CASE WHEN p.correct_1m = 0 THEN 1 END) as wrong,
                   AVG(CASE WHEN p.current_price AND p.scan_price 
                       THEN ((p.current_price - p.scan_price) / p.scan_price * 100) END) as avg_return
            FROM batches b
            LEFT JOIN predictions p ON p.batch_id = b.id
            GROUP BY b.id
            ORDER BY b.scan_datetime DESC
        ''')
        
        batches = c.fetchall()
        
        # Overall stats
        c.execute('''
            SELECT COUNT(*),
                   SUM(CASE WHEN correct_1m = 1 THEN 1 ELSE 0 END),
                   SUM(CASE WHEN correct_1m = 0 THEN 1 ELSE 0 END)
            FROM predictions
        ''')
        total, correct, wrong = c.fetchone()
        overall_acc = (correct / (correct + wrong) * 100) if correct and wrong else 0
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Prediction Tracker - Full Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; background: #1a1a2e; color: #fff; padding: 40px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        h1 {{ color: #00d4ff; text-align: center; }}
        .summary {{ display: flex; justify-content: center; gap: 30px; margin: 30px 0; }}
        .summary-card {{ background: #2d2d4a; padding: 30px 50px; border-radius: 15px; text-align: center; }}
        .summary-value {{ font-size: 48px; font-weight: bold; color: #4ecdc4; }}
        .batch {{ background: #2d2d4a; margin: 20px 0; padding: 20px; border-radius: 10px; }}
        .batch-header {{ display: flex; justify-content: space-between; margin-bottom: 15px; }}
        .batch-title {{ color: #00d4ff; font-size: 18px; }}
        .badge {{ padding: 5px 15px; border-radius: 15px; font-weight: bold; }}
        .badge-good {{ background: #1a3d1a; color: #00ff88; }}
        .badge-bad {{ background: #3d1a1a; color: #ff6b6b; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th {{ background: #1a1a2e; padding: 10px; text-align: left; color: #888; }}
        td {{ padding: 8px 10px; border-bottom: 1px solid #333; }}
        .footer {{ text-align: center; margin-top: 40px; color: #666; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 PREDICTION TRACKER - FULL REPORT</h1>
        <p style="text-align: center; color: #888;">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
        
        <div class="summary">
            <div class="summary-card">
                <div class="summary-value">{len(batches)}</div>
                <div>Batches</div>
            </div>
            <div class="summary-card">
                <div class="summary-value">{total or 0}</div>
                <div>Predictions</div>
            </div>
            <div class="summary-card">
                <div class="summary-value" style="color: {'#00ff88' if overall_acc >= 60 else '#ff6b6b'}">{overall_acc:.0f}%</div>
                <div>Accuracy</div>
            </div>
        </div>
        
        <h2 style="color: #ffd93d;">All Batches</h2>
"""
        
        for batch_id, scan_datetime, stock_count, batch_correct, batch_wrong, avg_return in batches:
            evaluated = (batch_correct or 0) + (batch_wrong or 0)
            if evaluated > 0:
                batch_acc = batch_correct / evaluated * 100
                badge_class = "badge-good" if batch_acc >= 60 else "badge-bad"
                acc_text = f"{batch_acc:.0f}%"
            else:
                badge_class = ""
                acc_text = "Pending"
            
            ret_text = f"{avg_return:+.1f}%" if avg_return else "--"
            
            # Get predictions for this batch
            c.execute('''
                SELECT ticker, verdict, scan_price, current_price, correct_1m
                FROM predictions WHERE batch_id = ?
                ORDER BY breakout_score DESC LIMIT 10
            ''', (batch_id,))
            preds = c.fetchall()
            
            html += f"""
        <div class="batch">
            <div class="batch-header">
                <span class="batch-title">📅 {scan_datetime} ({stock_count} predictions)</span>
                <span class="badge {badge_class}">{acc_text} | Ret: {ret_text}</span>
            </div>
            <table>
                <tr><th>Ticker</th><th>Verdict</th><th>Entry</th><th>Current</th><th>Return</th><th>Result</th></tr>
"""
            for ticker, verdict, entry, current, is_correct in preds:
                if entry and current:
                    ret = ((current - entry) / entry) * 100
                    ret_str = f"{ret:+.1f}%"
                else:
                    ret_str = "--"
                
                if is_correct == 1:
                    result = '✅'
                elif is_correct == 0:
                    result = '❌'
                else:
                    result = '⏳'
                
                html += f"""
                <tr>
                    <td><strong>{ticker}</strong></td>
                    <td>{verdict or ''}</td>
                    <td>${entry:.2f if entry else 0}</td>
                    <td>${current:.2f if current else 0}</td>
                    <td>{ret_str}</td>
                    <td>{result}</td>
                </tr>
"""
            
            html += """
            </table>
        </div>
"""
        
        html += """
        <div class="footer">
            <p>Stock Scout Prediction Tracker v2.0</p>
        </div>
    </div>
</body>
</html>
"""
        
        conn.close()
        
        report_path = Path(__file__).parent / f"full_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        with open(report_path, 'w') as f:
            f.write(html)
        
        webbrowser.open(f'file:///{report_path}')
        messagebox.showinfo("Report Exported", f"Report saved to:\n{report_path}")
    
    def analyze_signals(self):
        """Analyze which signals correlate with winning predictions"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Get all predictions with outcomes
        c.execute('''
            SELECT ticker, signals, scan_price, current_price, 
                   correct_1w, correct_1m, correct_3m
            FROM predictions 
            WHERE signals IS NOT NULL AND signals != ''
        ''')
        
        predictions = c.fetchall()
        conn.close()
        
        if not predictions:
            messagebox.showinfo("No Data", "No predictions with signals found yet.")
            return
        
        # Track signal performance
        signal_stats = {}  # signal -> {'total': 0, 'wins_1w': 0, 'wins_1m': 0, 'with_outcome': 0}
        
        for ticker, signals_json, scan_price, current_price, c1w, c1m, c3m in predictions:
            try:
                # Parse signals (could be JSON array or pipe-separated string)
                if signals_json.startswith('['):
                    import json
                    signals = json.loads(signals_json)
                else:
                    signals = [s.strip() for s in signals_json.split('|') if s.strip()]
                
                # Calculate current return
                if scan_price and current_price and scan_price > 0:
                    current_return = ((current_price - scan_price) / scan_price) * 100
                    is_current_win = current_return >= 2.0
                else:
                    is_current_win = None
                
                for signal in signals:
                    # Normalize signal name (take first 40 chars, strip emoji)
                    signal = signal.strip()[:50]
                    if not signal:
                        continue
                    
                    if signal not in signal_stats:
                        signal_stats[signal] = {
                            'total': 0, 
                            'wins_1w': 0, 
                            'wins_1m': 0,
                            'wins_current': 0,
                            'with_1w': 0,
                            'with_1m': 0,
                            'with_current': 0
                        }
                    
                    signal_stats[signal]['total'] += 1
                    
                    if c1w is not None:
                        signal_stats[signal]['with_1w'] += 1
                        if c1w == 1:
                            signal_stats[signal]['wins_1w'] += 1
                    
                    if c1m is not None:
                        signal_stats[signal]['with_1m'] += 1
                        if c1m == 1:
                            signal_stats[signal]['wins_1m'] += 1
                    
                    if is_current_win is not None:
                        signal_stats[signal]['with_current'] += 1
                        if is_current_win:
                            signal_stats[signal]['wins_current'] += 1
                            
            except Exception as e:
                print(f"Error parsing signals for {ticker}: {e}")
                continue
        
        # Create analysis window
        win = tk.Toplevel(self.root)
        win.title("📊 Signal Performance Analysis")
        win.geometry("700x500")
        win.configure(bg='#1a1a2e')
        
        tk.Label(win, text="📊 SIGNAL PERFORMANCE ANALYSIS",
                font=('Arial', 16, 'bold'), bg='#1a1a2e', fg='#00d4ff').pack(pady=15)
        
        tk.Label(win, text="Which signals correlate with gains (>=2%)?",
                font=('Arial', 10), bg='#1a1a2e', fg='#888').pack()
        
        # Create treeview
        tree_frame = tk.Frame(win, bg='#1a1a2e')
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        columns = ('signal', 'count', 'win_rate_now', '1w_rate', '1m_rate')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
        
        tree.heading('signal', text='Signal')
        tree.heading('count', text='Count')
        tree.heading('win_rate_now', text='Current Win%')
        tree.heading('1w_rate', text='1W Win%')
        tree.heading('1m_rate', text='1M Win%')
        
        tree.column('signal', width=300)
        tree.column('count', width=70)
        tree.column('win_rate_now', width=100)
        tree.column('1w_rate', width=100)
        tree.column('1m_rate', width=100)
        
        scroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Sort by current win rate (or count if no outcomes yet)
        sorted_signals = []
        for signal, stats in signal_stats.items():
            if stats['with_current'] > 0:
                win_rate = (stats['wins_current'] / stats['with_current']) * 100
            else:
                win_rate = -1  # No data yet
            sorted_signals.append((signal, stats, win_rate))
        
        sorted_signals.sort(key=lambda x: (x[2], x[1]['total']), reverse=True)
        
        # Populate tree
        for signal, stats, _ in sorted_signals:
            if stats['with_current'] > 0:
                current_rate = f"{(stats['wins_current']/stats['with_current'])*100:.0f}%"
            else:
                current_rate = "⏳"
            
            if stats['with_1w'] > 0:
                w1_rate = f"{(stats['wins_1w']/stats['with_1w'])*100:.0f}%"
            else:
                w1_rate = "⏳"
            
            if stats['with_1m'] > 0:
                m1_rate = f"{(stats['wins_1m']/stats['with_1m'])*100:.0f}%"
            else:
                m1_rate = "⏳"
            
            # Determine tag based on win rate
            if stats['with_current'] >= 3:
                rate = stats['wins_current'] / stats['with_current']
                if rate >= 0.6:
                    tag = 'good'
                elif rate < 0.4:
                    tag = 'bad'
                else:
                    tag = 'neutral'
            else:
                tag = 'pending'
            
            tree.insert('', tk.END, values=(
                signal[:45], stats['total'], current_rate, w1_rate, m1_rate
            ), tags=(tag,))
        
        tree.tag_configure('good', foreground='#00ff88')
        tree.tag_configure('bad', foreground='#ff6b6b')
        tree.tag_configure('neutral', foreground='#ffd93d')
        tree.tag_configure('pending', foreground='#888')
        
        # Summary
        total_signals = len(signal_stats)
        total_occurrences = sum(s['total'] for s in signal_stats.values())
        
        tk.Label(win, text=f"📝 {total_signals} unique signals across {total_occurrences} occurrences",
                font=('Arial', 10), bg='#1a1a2e', fg='#888').pack(pady=5)
        
        tk.Label(win, text="⏳ = Awaiting outcome data (check back after 1 week)",
                font=('Arial', 9), bg='#1a1a2e', fg='#666').pack()
        
        tk.Button(win, text="Close", command=win.destroy,
                 bg='#3d3d5a', fg='white', font=('Arial', 10),
                 padx=20, pady=5).pack(pady=15)


def main():
    root = tk.Tk()
    app = PredictionTracker(root)
    root.mainloop()


if __name__ == "__main__":
    main()
