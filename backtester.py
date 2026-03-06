"""
Stock Scout Backtester v1.0
Test our prediction logic against historical data
Completely standalone - does not modify any other files
"""

import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import yfinance as yf
from datetime import datetime, timedelta
import threading
import random
import json
from pathlib import Path


class Backtester:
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
            self.root = ttkb.Window(themename="superhero")
            self.standalone = True
        
        if self.standalone:
            self.root.title("📊 Stock Scout Backtester - Test Your Strategy")
            self.root.geometry("1200x800")
            try:
                self.root.configure(bg='#1a1a2e')
            except:
                pass
        
        # Results storage
        self.backtest_results = []
        self.running = False
        
        # Build UI
        self.build_ui()
    
    def build_ui(self):
        """Build the backtester interface"""
        
        # ═══════════════════════════════════════════════════════════════
        # HEADER - Clean styling
        # ═══════════════════════════════════════════════════════════════
        header = tk.Frame(self.root, bg='#1a1f2e')
        header.pack(fill=tk.X, padx=15, pady=12)
        
        tk.Label(header, text="📊 BACKTESTER", font=('Segoe UI', 18, 'bold'),
                bg='#1a1f2e', fg='#00d4aa').pack(side=tk.LEFT)
        
        self.status = tk.Label(header, text="Ready to backtest", font=('Segoe UI', 9),
                              bg='#1a1f2e', fg='#64748b')
        self.status.pack(side=tk.RIGHT)
        
        # ML Analyzer button
        tk.Button(header, text="🧠 ML Analyzer", command=self.open_ml_analyzer,
                 bg='#00d4aa', fg='#0f1419', font=('Segoe UI', 9, 'bold'),
                 relief=tk.FLAT, cursor='hand2',
                 padx=12, pady=4).pack(side=tk.RIGHT, padx=8)
        
        # ═══════════════════════════════════════════════════════════════
        # CONTROL PANEL
        # ═══════════════════════════════════════════════════════════════
        control = tk.Frame(self.root, bg='#242d3d')
        control.pack(fill=tk.X, padx=15, pady=8)
        
        # Left side - Settings
        settings = tk.Frame(control, bg='#242d3d')
        settings.pack(side=tk.LEFT, padx=12, pady=10)
        
        tk.Label(settings, text="Test Settings", font=('Segoe UI', 11, 'bold'),
                bg='#242d3d', fg='#f1f5f9').grid(row=0, column=0, columnspan=4, pady=(0,10))
        
        # Number of stocks
        tk.Label(settings, text="Stocks to test:", bg='#242d3d', fg='#94a3b8',
                font=('Segoe UI', 9)).grid(row=1, column=0, sticky='e', padx=5)
        self.stock_count = tk.StringVar(value="50")
        ttk.Combobox(settings, textvariable=self.stock_count, values=["25", "50", "100", "200"],
                    width=8).grid(row=1, column=1, padx=5)
        
        # Lookback period
        tk.Label(settings, text="Go back:", bg='#242d3d', fg='#94a3b8',
                font=('Segoe UI', 9)).grid(row=1, column=2, sticky='e', padx=5)
        self.lookback = tk.StringVar(value="3 months")
        ttk.Combobox(settings, textvariable=self.lookback, 
                    values=["1 month", "2 months", "3 months", "6 months"],
                    width=12).grid(row=1, column=3, padx=5)
        
        # Hold period
        tk.Label(settings, text="Hold for:", bg='#242d3d', fg='#94a3b8',
                font=('Segoe UI', 9)).grid(row=2, column=0, sticky='e', padx=5, pady=5)
        self.hold_period = tk.StringVar(value="1 week")
        ttk.Combobox(settings, textvariable=self.hold_period,
                    values=["1 week", "2 weeks", "1 month"],
                    width=12).grid(row=2, column=1, padx=5)
        
        # Stock source
        tk.Label(settings, text="Stock source:", bg='#242d3d', fg='#94a3b8',
                font=('Segoe UI', 9)).grid(row=2, column=2, sticky='e', padx=5)
        self.stock_source = tk.StringVar(value="S&P 500")
        ttk.Combobox(settings, textvariable=self.stock_source,
                    values=["S&P 500", "NASDAQ 100", "Random from cache", "From Prediction Tracker"],
                    width=18).grid(row=2, column=3, padx=5)
        
        # Right side - Run button
        btn_frame = tk.Frame(control, bg='#242d3d')
        btn_frame.pack(side=tk.RIGHT, padx=15, pady=10)
        
        self.run_btn = tk.Button(btn_frame, text="🚀 RUN BACKTEST", 
                                command=self.run_backtest,
                                bg='#00d4aa', fg='#0f1419', font=('Segoe UI', 12, 'bold'),
                                relief=tk.FLAT, cursor='hand2',
                                padx=25, pady=8)
        self.run_btn.pack()
        
        self.stop_btn = tk.Button(btn_frame, text="⏹ Stop", 
                                 command=self.stop_backtest,
                                 bg='#ef4444', fg='white', font=('Segoe UI', 9),
                                 relief=tk.FLAT,
                                 state=tk.DISABLED)
        self.stop_btn.pack(pady=5)
        
        # Progress bar
        self.progress = ttk.Progressbar(self.root, mode='determinate', length=400)
        self.progress.pack(pady=8)
        
        # ═══════════════════════════════════════════════════════════════
        # RESULTS SUMMARY
        # ═══════════════════════════════════════════════════════════════
        summary_frame = tk.Frame(self.root, bg='#1a1f2e')
        summary_frame.pack(fill=tk.X, padx=15, pady=8)
        
        # Summary cards
        self.summary_cards = tk.Frame(summary_frame, bg='#1a1f2e')
        self.summary_cards.pack(fill=tk.X)
        
        self.total_label = self.create_summary_card(self.summary_cards, "Total Tests", "0", '#3b82f6')
        self.accuracy_label = self.create_summary_card(self.summary_cards, "Accuracy", "0%", '#22c55e')
        self.avg_return_label = self.create_summary_card(self.summary_cards, "Avg Return", "0%", '#f59e0b')
        self.win_rate_label = self.create_summary_card(self.summary_cards, "Win Rate", "0%", '#8b5cf6')
        self.best_label = self.create_summary_card(self.summary_cards, "Best Pick", "-", '#00d4aa')
        self.worst_label = self.create_summary_card(self.summary_cards, "Worst Pick", "-", '#ef4444')
        
        # ═══════════════════════════════════════════════════════════════
        # RESULTS TABLE
        # ═══════════════════════════════════════════════════════════════
        table_frame = tk.Frame(self.root, bg='#1a1f2e')
        table_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=8)
        
        tk.Label(table_frame, text="📋 Backtest Results", font=('Segoe UI', 11, 'bold'),
                bg='#1a1f2e', fg='#f1f5f9').pack(anchor='w')
        
        # Treeview for results
        columns = ('ticker', 'date', 'verdict', 'score', 'entry', 'exit', 'return', 'correct')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        self.tree.heading('ticker', text='Ticker')
        self.tree.heading('date', text='Test Date')
        self.tree.heading('verdict', text='Verdict')
        self.tree.heading('score', text='Score')
        self.tree.heading('entry', text='Entry $')
        self.tree.heading('exit', text='Exit $')
        self.tree.heading('return', text='Return %')
        self.tree.heading('correct', text='Correct?')
        
        self.tree.column('ticker', width=80)
        self.tree.column('date', width=100)
        self.tree.column('verdict', width=120)
        self.tree.column('score', width=60)
        self.tree.column('entry', width=80)
        self.tree.column('exit', width=80)
        self.tree.column('return', width=80)
        self.tree.column('correct', width=80)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Footer explanation
        explain = tk.Label(self.root, 
                          text="💡 Backtest runs our scanner on historical data to see if predictions would have been accurate",
                          font=('Segoe UI', 8, 'italic'), bg='#1a1f2e', fg='#64748b')
        explain.pack(pady=5)
    
    def create_summary_card(self, parent, title, value, color):
        """Create a summary statistic card"""
        card = tk.Frame(parent, bg='#242d3d', padx=15, pady=10)
        card.pack(side=tk.LEFT, padx=4, expand=True, fill=tk.X)
        
        tk.Label(card, text=title, font=('Segoe UI', 9), bg='#242d3d', fg='#94a3b8').pack()
        label = tk.Label(card, text=value, font=('Segoe UI', 16, 'bold'), bg='#242d3d', fg=color)
        label.pack()
        
        return label
    
    def get_stock_list(self):
        """Get list of stocks to backtest based on source selection"""
        source = self.stock_source.get()
        
        # S&P 500 sample (top companies)
        sp500_sample = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'TSLA', 'BRK-B', 'UNH', 'JNJ',
            'JPM', 'V', 'PG', 'XOM', 'HD', 'CVX', 'MA', 'ABBV', 'MRK', 'PEP',
            'KO', 'COST', 'AVGO', 'LLY', 'TMO', 'WMT', 'MCD', 'CSCO', 'ACN', 'DHR',
            'ABT', 'VZ', 'NEE', 'ADBE', 'NKE', 'TXN', 'PM', 'WFC', 'BMY', 'UPS',
            'RTX', 'ORCL', 'MS', 'HON', 'COP', 'QCOM', 'LOW', 'UNP', 'INTC', 'AMD',
            'CAT', 'BA', 'GS', 'SBUX', 'PLD', 'INTU', 'IBM', 'DE', 'SPGI', 'GILD',
            'AXP', 'BLK', 'MDLZ', 'AMT', 'ADI', 'ISRG', 'SYK', 'LMT', 'BKNG', 'ADP',
            'TJX', 'CVS', 'MMC', 'CI', 'PGR', 'REGN', 'VRTX', 'CB', 'ZTS', 'SO',
            'TMUS', 'CME', 'DUK', 'BDX', 'BSX', 'CL', 'ITW', 'MO', 'EOG', 'SLB'
        ]
        
        # NASDAQ 100 sample (tech-heavy)
        nasdaq_sample = [
            'AAPL', 'MSFT', 'AMZN', 'NVDA', 'META', 'GOOGL', 'GOOG', 'TSLA', 'AVGO', 'ADBE',
            'COST', 'PEP', 'CSCO', 'NFLX', 'CMCSA', 'TMUS', 'AMD', 'INTC', 'TXN', 'QCOM',
            'INTU', 'AMGN', 'HON', 'AMAT', 'BKNG', 'ISRG', 'SBUX', 'GILD', 'MDLZ', 'ADI',
            'ADP', 'VRTX', 'REGN', 'LRCX', 'PYPL', 'PANW', 'MU', 'KLAC', 'SNPS', 'CDNS',
            'MELI', 'ORLY', 'ASML', 'MAR', 'MNST', 'CSX', 'FTNT', 'CTAS', 'ABNB', 'DXCM'
        ]
        
        if source == "S&P 500":
            return sp500_sample
        elif source == "NASDAQ 100":
            return nasdaq_sample
        elif source == "Random from cache":
            # Load from cache folder
            cache_dir = Path(__file__).parent.parent / 'cache'
            if not cache_dir.exists():
                cache_dir = Path(__file__).parent / 'cache'
            if cache_dir.exists():
                files = list(cache_dir.glob('*.json'))
                tickers = [f.stem for f in files if '.' not in f.stem]  # Skip foreign
                return tickers
            return sp500_sample
        elif source == "From Prediction Tracker":
            # Load unique tickers from prediction tracker database
            return self.get_tracker_stocks()
        else:
            return sp500_sample
    
    def get_tracker_stocks(self):
        """Load all unique tickers from the prediction tracker database"""
        import sqlite3
        
        db_path = Path(__file__).parent / "predictions.db"
        if not db_path.exists():
            messagebox.showwarning("No Data", "Prediction tracker database not found.\nRun some scans first!")
            return []
        
        try:
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            
            # Get unique tickers from predictions
            c.execute("SELECT DISTINCT ticker FROM predictions ORDER BY ticker")
            tickers = [row[0] for row in c.fetchall()]
            
            conn.close()
            
            if not tickers:
                messagebox.showwarning("No Data", "No predictions found in tracker.\nRun some scans and log them first!")
                return []
            
            self.status.config(text=f"📊 Loaded {len(tickers)} stocks from Prediction Tracker")
            return tickers
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load from tracker: {e}")
            return []
    
    def analyze_stock_historical(self, ticker, test_date):
        """
        Analyze a stock as if we were on test_date
        Returns the same signals our scanner uses
        """
        try:
            stock = yf.Ticker(ticker)
            
            # Get historical data ending at test_date
            end_date = test_date
            start_date = test_date - timedelta(days=90)
            
            hist = stock.history(start=start_date, end=end_date)
            
            if len(hist) < 20:
                return None
            
            # Calculate signals as they would have appeared on test_date
            current_price = hist['Close'].iloc[-1]
            volume = hist['Volume'].iloc[-1]
            avg_volume = hist['Volume'].tail(20).mean()
            
            # Moving averages
            sma_20 = hist['Close'].tail(20).mean()
            sma_50 = hist['Close'].tail(50).mean() if len(hist) >= 50 else sma_20
            
            # 52-week high (using available data)
            high_52w = hist['High'].max()
            
            # 2-week momentum
            price_2w_ago = hist['Close'].iloc[-10] if len(hist) >= 10 else hist['Close'].iloc[0]
            momentum = ((current_price - price_2w_ago) / price_2w_ago) * 100
            
            # Calculate scores (same logic as scout_simple.py)
            breakout_score = 0
            risk_score = 0
            signals = []
            
            # Volume surge
            if avg_volume > 0 and volume > avg_volume * 1.5:
                breakout_score += 25
                signals.append("📊 Volume Surge")
            
            # Near 52-week high
            if high_52w > 0 and current_price >= high_52w * 0.9:
                breakout_score += 20
                signals.append("📈 Near 52W High")
            
            # Strong momentum
            if momentum > 10:
                breakout_score += 25
                signals.append("🔥 Strong Momentum")
            elif momentum > 5:
                breakout_score += 15
                signals.append("↗️ Good Momentum")
            
            # MA Cross bullish
            if sma_20 > sma_50:
                breakout_score += 15
                signals.append("✅ MA Cross Bullish")
            
            # Risk factors
            if sma_50 > 0 and current_price > sma_50 * 1.3:
                risk_score += 30
                signals.append("⚠️ Overextended")
            
            if volume < avg_volume * 0.5:
                risk_score += 15
                signals.append("🔻 Low Volume")
            
            # Determine verdict
            net_score = breakout_score - risk_score
            if net_score >= 40:
                verdict = "🚀 STRONG BUY"
            elif net_score >= 20:
                verdict = "📈 BUY"
            elif net_score >= 0:
                verdict = "👁️ WATCH"
            elif net_score >= -20:
                verdict = "⚠️ CAUTION"
            else:
                verdict = "🛑 AVOID"
            
            return {
                'ticker': ticker,
                'price': current_price,
                'breakout_score': breakout_score,
                'risk_score': risk_score,
                'net_score': net_score,
                'verdict': verdict,
                'signals': signals
            }
            
        except Exception as e:
            return None
    
    def get_future_price(self, ticker, test_date, hold_days):
        """Get the price after hold_days from test_date"""
        try:
            stock = yf.Ticker(ticker)
            future_date = test_date + timedelta(days=hold_days + 5)  # Extra buffer for weekends
            
            hist = stock.history(start=test_date, end=future_date)
            
            if len(hist) >= hold_days:
                return hist['Close'].iloc[hold_days - 1]
            elif len(hist) > 0:
                return hist['Close'].iloc[-1]
            return None
        except:
            return None
    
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
    
    def run_backtest(self):
        """Run the backtest in a background thread"""
        if self.running:
            return
        
        self.running = True
        self.run_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        
        # Clear previous results
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.backtest_results = []
        
        def backtest_thread():
            try:
                # Parse settings
                num_stocks = int(self.stock_count.get())
                
                lookback_map = {
                    "1 month": 30,
                    "2 months": 60,
                    "3 months": 90,
                    "6 months": 180
                }
                lookback_days = lookback_map.get(self.lookback.get(), 90)
                
                hold_map = {
                    "1 week": 7,
                    "2 weeks": 14,
                    "1 month": 30
                }
                hold_days = hold_map.get(self.hold_period.get(), 7)
                
                # Calculate test date
                test_date = datetime.now() - timedelta(days=lookback_days)
                
                # Get stocks
                all_stocks = self.get_stock_list()
                random.shuffle(all_stocks)
                stocks_to_test = all_stocks[:num_stocks]
                
                self.status.config(text=f"Testing {len(stocks_to_test)} stocks from {test_date.strftime('%Y-%m-%d')}...")
                self.progress['maximum'] = len(stocks_to_test)
                
                results = []
                
                for i, ticker in enumerate(stocks_to_test):
                    if not self.running:
                        break
                    
                    self.status.config(text=f"Testing {ticker} ({i+1}/{len(stocks_to_test)})")
                    self.progress['value'] = i + 1
                    self.root.update()
                    
                    # Analyze stock at test_date
                    analysis = self.analyze_stock_historical(ticker, test_date)
                    
                    if analysis:
                        # Get future price
                        future_price = self.get_future_price(ticker, test_date, hold_days)
                        
                        if future_price:
                            entry_price = analysis['price']
                            exit_price = future_price
                            pct_return = ((exit_price - entry_price) / entry_price) * 100
                            
                            # Determine if prediction was correct
                            verdict = analysis['verdict']
                            is_buy = verdict in ["🚀 STRONG BUY", "📈 BUY"]
                            is_avoid = verdict in ["🛑 AVOID", "⚠️ CAUTION"]
                            
                            if is_buy and pct_return >= 2:
                                correct = "✅ YES"
                            elif is_avoid and pct_return <= -2:
                                correct = "✅ YES"
                            elif is_buy and pct_return <= -5:
                                correct = "❌ NO"
                            elif is_avoid and pct_return >= 5:
                                correct = "❌ NO"
                            else:
                                correct = "⏳ NEUTRAL"
                            
                            result = {
                                'ticker': ticker,
                                'date': test_date.strftime('%Y-%m-%d'),
                                'verdict': verdict,
                                'score': analysis['net_score'],
                                'entry': round(entry_price, 2),
                                'exit': round(exit_price, 2),
                                'return': round(pct_return, 2),
                                'correct': correct
                            }
                            
                            results.append(result)
                            
                            # Add to tree
                            self.tree.insert('', 'end', values=(
                                result['ticker'],
                                result['date'],
                                result['verdict'],
                                result['score'],
                                f"${result['entry']}",
                                f"${result['exit']}",
                                f"{result['return']:+.1f}%",
                                result['correct']
                            ))
                
                self.backtest_results = results
                self.update_summary()
                
                self.status.config(text=f"✅ Backtest complete! Tested {len(results)} stocks")
                
            except Exception as e:
                self.status.config(text=f"Error: {e}")
                messagebox.showerror("Error", str(e))
            
            finally:
                self.running = False
                self.run_btn.config(state=tk.NORMAL)
                self.stop_btn.config(state=tk.DISABLED)
        
        thread = threading.Thread(target=backtest_thread, daemon=True)
        thread.start()
    
    def stop_backtest(self):
        """Stop the running backtest"""
        self.running = False
        self.status.config(text="⏹ Stopped")
    
    def update_summary(self):
        """Update summary statistics"""
        if not self.backtest_results:
            return
        
        results = self.backtest_results
        
        # Total tests
        total = len(results)
        self.total_label.config(text=str(total))
        
        # Accuracy (correct predictions)
        correct_count = len([r for r in results if r['correct'] == "✅ YES"])
        wrong_count = len([r for r in results if r['correct'] == "❌ NO"])
        if correct_count + wrong_count > 0:
            accuracy = (correct_count / (correct_count + wrong_count)) * 100
            self.accuracy_label.config(text=f"{accuracy:.1f}%")
        
        # Average return
        avg_return = sum(r['return'] for r in results) / len(results)
        self.avg_return_label.config(text=f"{avg_return:+.2f}%")
        
        # Win rate (any positive return)
        winners = len([r for r in results if r['return'] > 0])
        win_rate = (winners / total) * 100
        self.win_rate_label.config(text=f"{win_rate:.1f}%")
        
        # Best pick
        best = max(results, key=lambda x: x['return'])
        self.best_label.config(text=f"{best['ticker']} +{best['return']:.1f}%")
        
        # Worst pick
        worst = min(results, key=lambda x: x['return'])
        self.worst_label.config(text=f"{worst['ticker']} {worst['return']:.1f}%")
        
        # Color code accuracy
        accuracy_val = float(self.accuracy_label.cget('text').replace('%', ''))
        if accuracy_val >= 60:
            self.accuracy_label.config(fg='#00ff88')
        elif accuracy_val >= 50:
            self.accuracy_label.config(fg='#f39c12')
        else:
            self.accuracy_label.config(fg='#e74c3c')
        
        # Show detailed breakdown
        self.show_breakdown()
    
    def show_breakdown(self):
        """Show detailed breakdown of results"""
        if not self.backtest_results:
            return
        
        results = self.backtest_results
        
        # Count by verdict
        buy_calls = [r for r in results if 'BUY' in r['verdict']]
        avoid_calls = [r for r in results if 'AVOID' in r['verdict'] or 'CAUTION' in r['verdict']]
        watch_calls = [r for r in results if 'WATCH' in r['verdict']]
        
        # Count outcomes
        correct = len([r for r in results if r['correct'] == "✅ YES"])
        wrong = len([r for r in results if r['correct'] == "❌ NO"])
        neutral = len([r for r in results if r['correct'] == "⏳ NEUTRAL"])
        
        # BUY accuracy
        buy_correct = len([r for r in buy_calls if r['correct'] == "✅ YES"])
        buy_wrong = len([r for r in buy_calls if r['correct'] == "❌ NO"])
        buy_neutral = len([r for r in buy_calls if r['correct'] == "⏳ NEUTRAL"])
        buy_avg_return = sum(r['return'] for r in buy_calls) / len(buy_calls) if buy_calls else 0
        
        # AVOID accuracy
        avoid_correct = len([r for r in avoid_calls if r['correct'] == "✅ YES"])
        avoid_wrong = len([r for r in avoid_calls if r['correct'] == "❌ NO"])
        avoid_neutral = len([r for r in avoid_calls if r['correct'] == "⏳ NEUTRAL"])
        avoid_avg_return = sum(r['return'] for r in avoid_calls) / len(avoid_calls) if avoid_calls else 0
        
        # Build breakdown message
        breakdown = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
              DETAILED BREAKDOWN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

OVERALL OUTCOMES:
  ✅ Correct: {correct}
  ❌ Wrong: {wrong}
  ⏳ Neutral: {neutral} ({neutral/len(results)*100:.0f}% of total)

BUY/STRONG BUY CALLS ({len(buy_calls)} total):
  ✅ Correct (≥+2%): {buy_correct}
  ❌ Wrong (≤-5%): {buy_wrong}
  ⏳ Neutral: {buy_neutral}
  📊 Avg Return: {buy_avg_return:+.2f}%

AVOID/CAUTION CALLS ({len(avoid_calls)} total):
  ✅ Correct (≤-2%): {avoid_correct}
  ❌ Wrong (≥+5%): {avoid_wrong}
  ⏳ Neutral: {avoid_neutral}
  📊 Avg Return: {avoid_avg_return:+.2f}%

WATCH CALLS ({len(watch_calls)} total):
  (Not counted in accuracy - neutral calls)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
        
        # Show in popup
        breakdown_window = tk.Toplevel(self.root)
        breakdown_window.title("📊 Backtest Breakdown")
        breakdown_window.geometry("450x500")
        breakdown_window.configure(bg='#1a1a2e')
        
        text = tk.Text(breakdown_window, bg='#1a1a2e', fg='#e0e0e0',
                      font=('Consolas', 11), wrap=tk.WORD, padx=20, pady=20)
        text.pack(fill=tk.BOTH, expand=True)
        text.insert('1.0', breakdown)
        text.config(state=tk.DISABLED)


def main():
    root = ttkb.Window(themename="superhero")
    app = Backtester(root)
    root.mainloop()


if __name__ == "__main__":
    main()
