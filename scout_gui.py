"""
Stock Scout GUI - Complete Stock Analysis Dashboard
- Start scans manually
- View reports in-app
- Track watchlist performance
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import threading
import webbrowser
from pathlib import Path
from datetime import datetime, timedelta
import os
import sys

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))


class StockScoutGUI:
    """Main GUI Application"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Stock Scout - Breakout Hunter")
        self.root.geometry("1400x900")
        self.root.configure(bg='#1a1a2e')
        
        # Data paths
        self.reports_dir = Path("breakout_alerts")
        self.watchlist_file = Path("watchlist.json")
        self.reports_html_dir = Path("reports")
        
        # Ensure directories exist
        self.reports_dir.mkdir(exist_ok=True)
        self.reports_html_dir.mkdir(exist_ok=True)
        
        # Load watchlist
        self.watchlist = self.load_watchlist()
        
        # Current scan results
        self.current_results = []
        
        # Build UI
        self.setup_styles()
        self.build_ui()
        
        # Load latest report on startup
        self.root.after(500, self.load_latest_report)
    
    def setup_styles(self):
        """Setup custom styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Colors
        self.colors = {
            'bg': '#1a1a2e',
            'bg_light': '#16213e',
            'accent': '#00d4ff',
            'green': '#00ff88',
            'red': '#ff4444',
            'yellow': '#ffcc00',
            'text': '#ffffff',
            'text_dim': '#888888'
        }
        
        # Configure styles
        style.configure('TFrame', background=self.colors['bg'])
        style.configure('TLabel', background=self.colors['bg'], foreground=self.colors['text'])
        style.configure('TButton', padding=10)
        style.configure('Header.TLabel', font=('Segoe UI', 24, 'bold'), foreground=self.colors['accent'])
        style.configure('SubHeader.TLabel', font=('Segoe UI', 14), foreground=self.colors['text_dim'])
        
        # Treeview style
        style.configure('Treeview', 
                       background=self.colors['bg_light'],
                       foreground=self.colors['text'],
                       fieldbackground=self.colors['bg_light'],
                       rowheight=30)
        style.configure('Treeview.Heading',
                       background=self.colors['bg'],
                       foreground=self.colors['accent'],
                       font=('Segoe UI', 10, 'bold'))
        style.map('Treeview', background=[('selected', self.colors['accent'])])
    
    def build_ui(self):
        """Build the main UI"""
        # Main container
        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        header_frame = ttk.Frame(main)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(header_frame, text="🎯 STOCK SCOUT", style='Header.TLabel').pack(side=tk.LEFT)
        
        self.status_label = ttk.Label(header_frame, text="Ready", style='SubHeader.TLabel')
        self.status_label.pack(side=tk.RIGHT)
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Update Notebook style for better tab highlighting
        style = ttk.Style()
        style.configure('TNotebook.Tab', padding=[10, 5], font=('Segoe UI', 10, 'bold'))
        style.map('TNotebook.Tab', background=[('selected', '#4CAF50')], foreground=[('selected', 'white')])

        # Define tabs before adding them to the notebook
        scanner_tab = ttk.Frame(self.notebook)
        results_tab = ttk.Frame(self.notebook)
        watchlist_tab = ttk.Frame(self.notebook)
        history_tab = ttk.Frame(self.notebook)

        # Add tabs to the notebook with icons and text
        self.notebook.add(scanner_tab, text="  🔍 Scanner  ")
        self.notebook.add(results_tab, text="  📊 Results  ")
        self.notebook.add(watchlist_tab, text="  ⭐ Watchlist  ")
        self.notebook.add(history_tab, text="  📜 Reports History  ")

        # Combine less frequently used tabs into a dropdown menu
        self.dropdown_menu = tk.Menu(self.notebook, tearoff=0)
        self.dropdown_menu.add_command(label="How It Works")
        self.dropdown_menu.add_command(label="Stock Education")
        self.dropdown_menu.add_command(label="Macro")

        self.dropdown_button = ttk.Menubutton(header_frame, text="More", menu=self.dropdown_menu, style='TButton')
        self.dropdown_button.pack(side=tk.RIGHT, padx=5)
        
        # Tab 1: Scanner
        self.build_scanner_tab(scanner_tab)
        
        # Tab 2: Results
        self.build_results_tab(results_tab)
        
        # Tab 3: Watchlist
        self.build_watchlist_tab(watchlist_tab)
        
        # Tab 4: Reports History
        self.build_history_tab(history_tab)
    
    def build_scanner_tab(self, tab):
        """Build the scanner control tab"""
        # Left panel - Controls
        left = ttk.Frame(tab, width=300)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        left.pack_propagate(False)
        
        ttk.Label(left, text="SCAN CONTROLS", font=('Segoe UI', 14, 'bold')).pack(pady=(0, 20))
        
        # Scan type selection
        ttk.Label(left, text="Scan Type:").pack(anchor=tk.W)
        self.scan_type = tk.StringVar(value="gems")
        
        scan_options = [
            ("Hidden Gems (Small-caps)", "gems"),
            ("Quick Breakout Hunt", "quick"),
            ("Full Daily Report", "daily"),
            ("Refresh + Hunt", "refresh")
        ]
        
        for text, value in scan_options:
            ttk.Radiobutton(left, text=text, variable=self.scan_type, value=value).pack(anchor=tk.W, pady=2)
        
        ttk.Separator(left, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=20)
        
        # Scan parameters
        ttk.Label(left, text="Max Price ($):").pack(anchor=tk.W)
        self.max_price = tk.StringVar(value="20")
        ttk.Entry(left, textvariable=self.max_price, width=10).pack(anchor=tk.W, pady=(0, 10))
        
        ttk.Label(left, text="Max Market Cap ($M):").pack(anchor=tk.W)
        self.max_mcap = tk.StringVar(value="1000")
        ttk.Entry(left, textvariable=self.max_mcap, width=10).pack(anchor=tk.W, pady=(0, 10))
        
        ttk.Label(left, text="Stocks to Analyze:").pack(anchor=tk.W)
        self.stock_count = tk.StringVar(value="40")
        ttk.Entry(left, textvariable=self.stock_count, width=10).pack(anchor=tk.W, pady=(0, 20))
        
        # Scan button
        self.scan_btn = tk.Button(left, text="🚀 START SCAN", 
                                  command=self.start_scan,
                                  bg=self.colors['green'], fg='black',
                                  font=('Segoe UI', 12, 'bold'),
                                  padx=20, pady=10)
        self.scan_btn.pack(pady=10)
        
        # Progress
        self.progress = ttk.Progressbar(left, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=10)
        
        # Single stock analysis
        ttk.Separator(left, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=20)
        ttk.Label(left, text="ANALYZE SINGLE STOCK", font=('Segoe UI', 12, 'bold')).pack(pady=(0, 10))
        
        self.single_ticker = tk.StringVar()
        ttk.Entry(left, textvariable=self.single_ticker, width=10).pack(pady=5)
        
        tk.Button(left, text="Analyze", command=self.analyze_single,
                 bg=self.colors['accent'], fg='black').pack()
        
        # Right panel - Log
        right = ttk.Frame(tab)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        ttk.Label(right, text="SCAN LOG", font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W)
        
        self.log_text = scrolledtext.ScrolledText(right, 
                                                   bg=self.colors['bg_light'],
                                                   fg=self.colors['text'],
                                                   font=('Consolas', 10),
                                                   height=30)
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=10)
    
    def build_results_tab(self, tab):
        """Build the results viewing tab"""
        # Top controls
        top = ttk.Frame(tab)
        top.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(top, text="BREAKOUT CANDIDATES", font=('Segoe UI', 14, 'bold')).pack(side=tk.LEFT)
        
        tk.Button(top, text="↻ Refresh", command=self.load_latest_report,
                 bg=self.colors['bg_light'], fg=self.colors['text']).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(top, text="📄 Open HTML", command=self.open_html_report,
                 bg=self.colors['bg_light'], fg=self.colors['text']).pack(side=tk.RIGHT, padx=5)
        
        # Filter buttons
        filter_frame = ttk.Frame(tab)
        filter_frame.pack(fill=tk.X, padx=10)
        
        self.filter_var = tk.StringVar(value="ALL")
        filters = [("All", "ALL"), ("Strong Buy", "STRONG_BUY"), ("Buy", "BUY"), 
                   ("Watch", "WATCH"), ("Avoid", "AVOID")]
        
        for text, value in filters:
            tk.Radiobutton(filter_frame, text=text, variable=self.filter_var, value=value,
                          bg=self.colors['bg'], fg=self.colors['text'], selectcolor=self.colors['bg_light'],
                          command=self.apply_filter).pack(side=tk.LEFT, padx=5)
        
        # Results treeview
        columns = ('ticker', 'price', 'breakout', 'risk', 'sentiment', 'recommendation')
        
        tree_frame = ttk.Frame(tab)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.results_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        
        # Define columns
        self.results_tree.heading('ticker', text='Ticker')
        self.results_tree.heading('price', text='Price')
        self.results_tree.heading('breakout', text='Breakout')
        self.results_tree.heading('risk', text='Risk')
        self.results_tree.heading('sentiment', text='Sentiment')
        self.results_tree.heading('recommendation', text='Recommendation')
        
        self.results_tree.column('ticker', width=100)
        self.results_tree.column('price', width=80)
        self.results_tree.column('breakout', width=80)
        self.results_tree.column('risk', width=80)
        self.results_tree.column('sentiment', width=120)
        self.results_tree.column('recommendation', width=120)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind double-click
        self.results_tree.bind('<Double-1>', self.on_result_double_click)
        
        # Right-click menu
        self.results_menu = tk.Menu(self.root, tearoff=0)
        self.results_menu.add_command(label="Add to Watchlist", command=self.add_selected_to_watchlist)
        self.results_menu.add_command(label="Deep Analysis", command=self.analyze_selected)
        self.results_tree.bind('<Button-3>', self.show_results_menu)
        
        # Detail panel
        detail_frame = ttk.Frame(tab)
        detail_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(detail_frame, text="DETAILS", font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W)
        
        self.detail_text = scrolledtext.ScrolledText(detail_frame,
                                                      bg=self.colors['bg_light'],
                                                      fg=self.colors['text'],
                                                      font=('Consolas', 10),
                                                      height=8)
        self.detail_text.pack(fill=tk.X, pady=5)
        
        self.results_tree.bind('<<TreeviewSelect>>', self.on_result_select)
    
    def build_watchlist_tab(self, tab):
        """Build the watchlist tracking tab"""
        # Top controls
        top = ttk.Frame(tab)
        top.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(top, text="MY WATCHLIST", font=('Segoe UI', 14, 'bold')).pack(side=tk.LEFT)
        
        tk.Button(top, text="↻ Update Prices", command=self.update_watchlist_prices,
                 bg=self.colors['green'], fg='black').pack(side=tk.RIGHT, padx=5)
        
        # Add ticker
        add_frame = ttk.Frame(top)
        add_frame.pack(side=tk.RIGHT, padx=20)
        
        ttk.Label(add_frame, text="Add:").pack(side=tk.LEFT)
        self.add_ticker_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.add_ticker_var, width=8).pack(side=tk.LEFT, padx=5)
        tk.Button(add_frame, text="+", command=self.add_to_watchlist_manual,
                 bg=self.colors['accent'], fg='black', width=3).pack(side=tk.LEFT)
        
        # Watchlist treeview
        columns = ('ticker', 'name', 'added_price', 'current_price', 'change', 'change_pct', 'status')
        
        tree_frame = ttk.Frame(tab)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.watchlist_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=20)
        
        self.watchlist_tree.heading('ticker', text='Ticker')
        self.watchlist_tree.heading('name', text='Name')
        self.watchlist_tree.heading('added_price', text='Added @')
        self.watchlist_tree.heading('current_price', text='Current')
        self.watchlist_tree.heading('change', text='Change $')
        self.watchlist_tree.heading('change_pct', text='Change %')
        self.watchlist_tree.heading('status', text='Status')
        
        self.watchlist_tree.column('ticker', width=80)
        self.watchlist_tree.column('name', width=200)
        self.watchlist_tree.column('added_price', width=80)
        self.watchlist_tree.column('current_price', width=80)
        self.watchlist_tree.column('change', width=80)
        self.watchlist_tree.column('change_pct', width=80)
        self.watchlist_tree.column('status', width=100)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.watchlist_tree.yview)
        self.watchlist_tree.configure(yscrollcommand=scrollbar.set)
        
        self.watchlist_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Right-click menu
        self.watchlist_menu = tk.Menu(self.root, tearoff=0)
        self.watchlist_menu.add_command(label="Remove from Watchlist", command=self.remove_from_watchlist)
        self.watchlist_menu.add_command(label="Deep Analysis", command=self.analyze_watchlist_item)
        self.watchlist_tree.bind('<Button-3>', self.show_watchlist_menu)
        
        # Load watchlist
        self.refresh_watchlist_display()
    
    def build_history_tab(self, tab):
        """Build the report history tab"""
        # Top
        top = ttk.Frame(tab)
        top.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(top, text="REPORT HISTORY", font=('Segoe UI', 14, 'bold')).pack(side=tk.LEFT)
        
        tk.Button(top, text="↻ Refresh", command=self.refresh_history,
                 bg=self.colors['bg_light'], fg=self.colors['text']).pack(side=tk.RIGHT)
        
        # List of reports
        list_frame = ttk.Frame(tab)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.history_listbox = tk.Listbox(list_frame,
                                          bg=self.colors['bg_light'],
                                          fg=self.colors['text'],
                                          font=('Consolas', 11),
                                          selectmode=tk.SINGLE,
                                          height=20)
        self.history_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.history_listbox.yview)
        self.history_listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.history_listbox.bind('<Double-1>', self.open_history_report)
        
        # Buttons
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(btn_frame, text="View JSON", command=self.view_history_json,
                 bg=self.colors['bg_light'], fg=self.colors['text']).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Open HTML", command=self.open_history_html,
                 bg=self.colors['bg_light'], fg=self.colors['text']).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Load Results", command=self.load_history_results,
                 bg=self.colors['accent'], fg='black').pack(side=tk.LEFT, padx=5)
        
        # Load history
        self.refresh_history()
    
    # ================================================================
    # SCANNING FUNCTIONS
    # ================================================================
    
    def start_scan(self):
        """Start a scan in background thread"""
        self.scan_btn.config(state=tk.DISABLED)
        self.progress.start()
        self.log("Starting scan...")
        
        thread = threading.Thread(target=self._run_scan, daemon=True)
        thread.start()
    
    def _run_scan(self):
        """Run scan in background"""
        try:
            from breakout_hunter import BreakoutHunter
            from scout import quick_hunt, discover_hidden_gems, daily_report
            
            scan_type = self.scan_type.get()
            
            if scan_type == "gems":
                self.log("Hunting for hidden gems...")
                max_price = float(self.max_price.get())
                max_mcap = float(self.max_mcap.get()) * 1e6
                count = int(self.stock_count.get())
                
                results = discover_hidden_gems(max_price=max_price, max_mcap=max_mcap, count=count)
                
            elif scan_type == "quick":
                self.log("Quick breakout hunt...")
                count = int(self.stock_count.get())
                results = quick_hunt(count)
                
            elif scan_type == "daily":
                self.log("Running full daily report...")
                results = daily_report()
                
            else:
                self.log("Refresh + Hunt...")
                from scout import refresh_and_hunt
                results = refresh_and_hunt()
            
            self.current_results = results if results else []
            
            # Generate HTML report
            self.log("Generating HTML report...")
            from generate_breakout_report import generate_html_report
            generate_html_report(results)
            
            self.log(f"✓ Scan complete! Found {len(self.current_results)} candidates")
            
            # Update UI on main thread
            self.root.after(0, self.on_scan_complete)
            
        except Exception as e:
            self.log(f"✗ Error: {e}")
            self.root.after(0, self.on_scan_error)
    
    def on_scan_complete(self):
        """Called when scan completes"""
        self.progress.stop()
        self.scan_btn.config(state=tk.NORMAL)
        self.load_latest_report()
        self.notebook.select(1)  # Switch to Results tab
        self.status_label.config(text=f"Scan complete - {len(self.current_results)} results")
    
    def on_scan_error(self):
        """Called on scan error"""
        self.progress.stop()
        self.scan_btn.config(state=tk.NORMAL)
        self.status_label.config(text="Scan error")
    
    def analyze_single(self):
        """Analyze a single stock"""
        ticker = self.single_ticker.get().upper().strip()
        if not ticker:
            return
        
        self.log(f"Analyzing {ticker}...")
        
        def task():
            try:
                from breakout_hunter import BreakoutHunter
                hunter = BreakoutHunter()
                result = hunter.full_analysis(ticker)
                
                # Format output
                bs = result.get('breakout', {}).get('breakout_score', 0)
                rs = result.get('risk', {}).get('risk_score', 0)
                rec = result.get('recommendation', 'N/A')
                
                self.log(f"\n{ticker} Analysis:")
                self.log(f"  Breakout: {bs}/100")
                self.log(f"  Risk: {rs}/100")
                self.log(f"  Recommendation: {rec}")
                
                for sig in result.get('breakout', {}).get('signals', []):
                    self.log(f"  ✓ {sig}")
                
                for rf in result.get('risk', {}).get('risk_factors', []):
                    self.log(f"  ⚠ {rf}")
                
            except Exception as e:
                self.log(f"Error: {e}")
        
        threading.Thread(target=task, daemon=True).start()
    
    def log(self, message):
        """Add message to log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        def update():
            self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
            self.log_text.see(tk.END)
        
        self.root.after(0, update)
    
    # ================================================================
    # RESULTS FUNCTIONS
    # ================================================================
    
    def load_latest_report(self):
        """Load the latest report"""
        try:
            json_files = sorted(self.reports_dir.glob("*.json"), reverse=True)
            
            if not json_files:
                return
            
            latest = json_files[0]
            
            with open(latest) as f:
                data = json.load(f)
            
            # Handle different formats
            if 'strong_buys' in data:
                self.current_results = (
                    data.get('strong_buys', []) + 
                    data.get('buys', []) + 
                    data.get('watch', []) +
                    data.get('avoid', [])
                )
            elif isinstance(data, list):
                self.current_results = data
            else:
                self.current_results = []
            
            self.populate_results_tree(self.current_results)
            self.status_label.config(text=f"Loaded: {latest.name}")
            
        except Exception as e:
            print(f"Error loading report: {e}")
    
    def populate_results_tree(self, results):
        """Populate the results treeview"""
        # Clear existing
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        # Add results
        for r in results:
            ticker = r.get('ticker', 'N/A')
            price = r.get('breakout', {}).get('price', 0)
            bs = r.get('breakout', {}).get('breakout_score', 0)
            rs = r.get('risk', {}).get('risk_score', 0)
            sentiment = r.get('news', {}).get('sentiment', {}).get('label', 'N/A')
            rec = r.get('recommendation', 'N/A')
            
            self.results_tree.insert('', tk.END, values=(
                ticker,
                f"${price:.2f}" if price else "N/A",
                f"{bs}/100",
                f"{rs}/100",
                sentiment,
                rec
            ), tags=(rec,))
        
        # Color tags
        self.results_tree.tag_configure('STRONG_BUY', foreground=self.colors['green'])
        self.results_tree.tag_configure('BUY', foreground='#00ccff')
        self.results_tree.tag_configure('WATCH', foreground=self.colors['yellow'])
        self.results_tree.tag_configure('AVOID', foreground=self.colors['red'])
    
    def apply_filter(self):
        """Apply filter to results"""
        filter_val = self.filter_var.get()
        
        if filter_val == "ALL":
            filtered = self.current_results
        else:
            filtered = [r for r in self.current_results if r.get('recommendation') == filter_val]
        
        self.populate_results_tree(filtered)
    
    def on_result_select(self, event):
        """Handle result selection"""
        selection = self.results_tree.selection()
        if not selection:
            return
        
        item = self.results_tree.item(selection[0])
        ticker = item['values'][0]
        
        # Find full result
        result = next((r for r in self.current_results if r.get('ticker') == ticker), None)
        
        if result:
            self.show_result_detail(result)
    
    def show_result_detail(self, result):
        """Show detailed result"""
        self.detail_text.delete(1.0, tk.END)
        
        ticker = result.get('ticker', 'N/A')
        breakout = result.get('breakout', {})
        risk = result.get('risk', {})
        
        text = f"═══ {ticker} ═══\n\n"
        text += f"BREAKOUT SIGNALS:\n"
        for sig in breakout.get('signals', []):
            text += f"  ✓ {sig}\n"
        
        text += f"\nRISK FACTORS:\n"
        for rf in risk.get('risk_factors', []):
            text += f"  ⚠ {rf}\n"
        
        text += f"\nCATALYSTS:\n"
        for cat in breakout.get('catalysts', []):
            text += f"  • {cat}\n"
        
        self.detail_text.insert(tk.END, text)
    
    def on_result_double_click(self, event):
        """Handle double-click on result"""
        self.add_selected_to_watchlist()
    
    def show_results_menu(self, event):
        """Show right-click menu"""
        self.results_menu.post(event.x_root, event.y_root)
    
    def add_selected_to_watchlist(self):
        """Add selected result to watchlist"""
        selection = self.results_tree.selection()
        if not selection:
            return
        
        item = self.results_tree.item(selection[0])
        ticker = item['values'][0]
        price_str = item['values'][1]
        price = float(price_str.replace('$', '')) if price_str != 'N/A' else 0
        
        self.add_to_watchlist(ticker, price)
    
    def analyze_selected(self):
        """Analyze selected stock"""
        selection = self.results_tree.selection()
        if not selection:
            return
        
        item = self.results_tree.item(selection[0])
        ticker = item['values'][0]
        
        self.single_ticker.set(ticker)
        self.notebook.select(0)  # Switch to Scanner tab
        self.analyze_single()
    
    def open_html_report(self):
        """Open the latest HTML report in browser"""
        html_files = sorted(self.reports_html_dir.glob("breakout_*.html"), reverse=True)
        
        if html_files:
            webbrowser.open(str(html_files[0]))
        else:
            messagebox.showinfo("No Report", "No HTML report found. Run a scan first.")
    
    # ================================================================
    # WATCHLIST FUNCTIONS
    # ================================================================
    
    def load_watchlist(self):
        """Load watchlist from file"""
        if self.watchlist_file.exists():
            try:
                with open(self.watchlist_file) as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def save_watchlist(self):
        """Save watchlist to file"""
        with open(self.watchlist_file, 'w') as f:
            json.dump(self.watchlist, f, indent=2, default=str)
    
    def add_to_watchlist(self, ticker, price, name=""):
        """Add stock to watchlist"""
        # Check if already exists
        if any(w['ticker'] == ticker for w in self.watchlist):
            messagebox.showinfo("Info", f"{ticker} is already in your watchlist")
            return
        
        self.watchlist.append({
            'ticker': ticker,
            'name': name,
            'added_price': price,
            'added_date': datetime.now().isoformat(),
            'current_price': price,
            'last_updated': datetime.now().isoformat()
        })
        
        self.save_watchlist()
        self.refresh_watchlist_display()
        self.log(f"Added {ticker} to watchlist @ ${price:.2f}")
    
    def add_to_watchlist_manual(self):
        """Add ticker manually"""
        ticker = self.add_ticker_var.get().upper().strip()
        if not ticker:
            return
        
        # Get current price
        def task():
            try:
                import yfinance as yf
                stock = yf.Ticker(ticker)
                info = stock.info
                price = info.get('currentPrice', info.get('regularMarketPrice', 0))
                name = info.get('longName', ticker)
                
                self.root.after(0, lambda: self.add_to_watchlist(ticker, price, name))
                self.root.after(0, lambda: self.add_ticker_var.set(''))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Could not fetch {ticker}: {e}"))
        
        threading.Thread(target=task, daemon=True).start()
    
    def remove_from_watchlist(self):
        """Remove selected from watchlist"""
        selection = self.watchlist_tree.selection()
        if not selection:
            return
        
        item = self.watchlist_tree.item(selection[0])
        ticker = item['values'][0]
        
        self.watchlist = [w for w in self.watchlist if w['ticker'] != ticker]
        self.save_watchlist()
        self.refresh_watchlist_display()
        self.log(f"Removed {ticker} from watchlist")
    
    def show_watchlist_menu(self, event):
        """Show watchlist right-click menu"""
        self.watchlist_menu.post(event.x_root, event.y_root)
    
    def analyze_watchlist_item(self):
        """Analyze selected watchlist item"""
        selection = self.watchlist_tree.selection()
        if not selection:
            return
        
        item = self.watchlist_tree.item(selection[0])
        ticker = item['values'][0]
        
        self.single_ticker.set(ticker)
        self.notebook.select(0)
        self.analyze_single()
    
    def update_watchlist_prices(self):
        """Update all watchlist prices"""
        if not self.watchlist:
            return
        
        self.log("Updating watchlist prices...")
        
        def task():
            try:
                import yfinance as yf
                
                for item in self.watchlist:
                    ticker = item['ticker']
                    try:
                        stock = yf.Ticker(ticker)
                        info = stock.info
                        price = info.get('currentPrice', info.get('regularMarketPrice', 0))
                        
                        item['current_price'] = price
                        item['last_updated'] = datetime.now().isoformat()
                        
                        if not item.get('name'):
                            item['name'] = info.get('longName', ticker)
                        
                    except Exception as e:
                        self.log(f"  Error updating {ticker}: {e}")
                
                self.save_watchlist()
                self.root.after(0, self.refresh_watchlist_display)
                self.log("✓ Watchlist updated")
                
            except Exception as e:
                self.log(f"Error: {e}")
        
        threading.Thread(target=task, daemon=True).start()
    
    def refresh_watchlist_display(self):
        """Refresh watchlist display"""
        # Clear existing
        for item in self.watchlist_tree.get_children():
            self.watchlist_tree.delete(item)
        
        # Add items
        for w in self.watchlist:
            ticker = w['ticker']
            name = w.get('name', '')[:25]
            added = w.get('added_price', 0)
            current = w.get('current_price', added)
            
            change = current - added
            change_pct = (change / added * 100) if added > 0 else 0
            
            if change > 0:
                status = "📈 UP"
                tag = 'up'
            elif change < 0:
                status = "📉 DOWN"
                tag = 'down'
            else:
                status = "➡️ FLAT"
                tag = 'flat'
            
            self.watchlist_tree.insert('', tk.END, values=(
                ticker,
                name,
                f"${added:.2f}",
                f"${current:.2f}",
                f"${change:+.2f}",
                f"{change_pct:+.1f}%",
                status
            ), tags=(tag,))
        
        # Color tags
        self.watchlist_tree.tag_configure('up', foreground=self.colors['green'])
        self.watchlist_tree.tag_configure('down', foreground=self.colors['red'])
        self.watchlist_tree.tag_configure('flat', foreground=self.colors['text_dim'])
    
    # ================================================================
    # HISTORY FUNCTIONS
    # ================================================================
    
    def refresh_history(self):
        """Refresh history list"""
        self.history_listbox.delete(0, tk.END)
        
        json_files = sorted(self.reports_dir.glob("*.json"), reverse=True)
        
        for f in json_files[:50]:  # Limit to 50
            self.history_listbox.insert(tk.END, f.name)
    
    def open_history_report(self, event):
        """Open selected history report"""
        selection = self.history_listbox.curselection()
        if not selection:
            return
        
        filename = self.history_listbox.get(selection[0])
        self.load_history_results()
    
    def view_history_json(self):
        """View raw JSON"""
        selection = self.history_listbox.curselection()
        if not selection:
            return
        
        filename = self.history_listbox.get(selection[0])
        filepath = self.reports_dir / filename
        
        webbrowser.open(str(filepath))
    
    def open_history_html(self):
        """Open corresponding HTML report"""
        selection = self.history_listbox.curselection()
        if not selection:
            return
        
        filename = self.history_listbox.get(selection[0])
        # Try to find matching HTML
        html_name = filename.replace('.json', '.html').replace('daily_report_', 'breakout_report_')
        html_path = self.reports_html_dir / html_name
        
        if html_path.exists():
            webbrowser.open(str(html_path))
        else:
            # Generate it
            from generate_breakout_report import generate_html_report
            filepath = self.reports_dir / filename
            
            with open(filepath) as f:
                data = json.load(f)
            
            if 'strong_buys' in data:
                results = data.get('strong_buys', []) + data.get('buys', []) + data.get('watch', [])
            else:
                results = data
            
            html_file = generate_html_report(results)
            webbrowser.open(str(html_file))
    
    def load_history_results(self):
        """Load selected history into results view"""
        selection = self.history_listbox.curselection()
        if not selection:
            return
        
        filename = self.history_listbox.get(selection[0])
        filepath = self.reports_dir / filename
        
        with open(filepath) as f:
            data = json.load(f)
        
        if 'strong_buys' in data:
            self.current_results = (
                data.get('strong_buys', []) + 
                data.get('buys', []) + 
                data.get('watch', []) +
                data.get('avoid', [])
            )
        elif isinstance(data, list):
            self.current_results = data
        else:
            self.current_results = []
        
        self.populate_results_tree(self.current_results)
        self.notebook.select(1)  # Switch to Results tab
        self.status_label.config(text=f"Loaded: {filename}")


def main():
    """Start the GUI"""
    root = tk.Tk()
    app = StockScoutGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
