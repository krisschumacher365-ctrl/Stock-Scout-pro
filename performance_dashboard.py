"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                       PERFORMANCE DASHBOARD                                   ║
║                  Track ML Effectiveness & Win Rates                           ║
║                                                                               ║
║   Shows: Win rates by ML score, Signal performance, Recent trends            ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta


class PerformanceDashboard:
    """Read-only dashboard showing ML and prediction performance."""
    
    def __init__(self, parent=None, standalone=True):
        self.predictions_db = Path(__file__).parent / "predictions.db"
        self.ml_db = Path(__file__).parent / "ml_insights.db"
        
        if standalone:
            self.root = ttkb.Window(themename="superhero")
            self.root.title("📊 Performance Dashboard")
            self.root.geometry("1200x800")
            self.main_frame = self.root
        else:
            self.root = parent.winfo_toplevel()
            self.main_frame = parent
            
        self.standalone = standalone
        self.setup_ui()
        self.refresh_data()
        
    def setup_ui(self):
        """Build the dashboard UI."""
        # ═══════════════════════════════════════════════════════════════
        # HEADER
        # ═══════════════════════════════════════════════════════════════
        header = ttkb.Frame(self.main_frame, bootstyle="dark")
        header.pack(fill="x", padx=0, pady=0)
        
        title = ttkb.Label(
            header,
            text="📊 PERFORMANCE DASHBOARD",
            font=("Segoe UI", 18, "bold"),
            bootstyle="inverse-dark"
        )
        title.pack(side="left", padx=20, pady=10)
        
        # Refresh button
        refresh_btn = ttkb.Button(
            header,
            text="🔄 Refresh",
            bootstyle="success-outline",
            command=self.refresh_data
        )
        refresh_btn.pack(side="right", padx=20, pady=10)
        
        # ═══════════════════════════════════════════════════════════════
        # MAIN CONTENT - Two columns
        # ═══════════════════════════════════════════════════════════════
        content = ttkb.Frame(self.main_frame)
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Left column - Stats cards
        left_col = ttkb.Frame(content)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Right column - Signal performance
        right_col = ttkb.Frame(content)
        right_col.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        # ═══════════════════════════════════════════════════════════════
        # LEFT: Summary Stats
        # ═══════════════════════════════════════════════════════════════
        summary_frame = ttkb.LabelFrame(left_col, text="📈 Overall Summary")
        summary_frame.pack(fill="x", pady=(0, 10))
        
        self.summary_text = tk.Text(
            summary_frame,
            height=8,
            font=("Consolas", 11),
            bg="#1a1a2e",
            fg="#ffffff",
            wrap="word"
        )
        self.summary_text.pack(fill="x", padx=10, pady=10)
        
        # ═══════════════════════════════════════════════════════════════
        # LEFT: ML Score Breakdown
        # ═══════════════════════════════════════════════════════════════
        ml_frame = ttkb.LabelFrame(left_col, text="🧠 Win Rate by ML Score Range")
        ml_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        self.ml_text = tk.Text(
            ml_frame,
            font=("Consolas", 11),
            bg="#1a1a2e",
            fg="#ffffff",
            wrap="word"
        )
        self.ml_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # ═══════════════════════════════════════════════════════════════
        # RIGHT: Signal Performance
        # ═══════════════════════════════════════════════════════════════
        signal_frame = ttkb.LabelFrame(right_col, text="📊 Signal Performance (from ML Learning)")
        signal_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        # Treeview for signals
        columns = ("signal", "seen", "wins", "win_rate", "avg_return", "effect")
        self.signal_tree = ttkb.Treeview(
            signal_frame,
            columns=columns,
            show="headings",
            bootstyle="dark"
        )
        
        self.signal_tree.heading("signal", text="Signal")
        self.signal_tree.heading("seen", text="Times Seen")
        self.signal_tree.heading("wins", text="Wins")
        self.signal_tree.heading("win_rate", text="Win Rate")
        self.signal_tree.heading("avg_return", text="Avg Return")
        self.signal_tree.heading("effect", text="ML Effect")
        
        self.signal_tree.column("signal", width=180)
        self.signal_tree.column("seen", width=80, anchor="center")
        self.signal_tree.column("wins", width=60, anchor="center")
        self.signal_tree.column("win_rate", width=80, anchor="center")
        self.signal_tree.column("avg_return", width=90, anchor="center")
        self.signal_tree.column("effect", width=80, anchor="center")
        
        scrollbar = ttkb.Scrollbar(signal_frame, orient="vertical", command=self.signal_tree.yview)
        self.signal_tree.configure(yscrollcommand=scrollbar.set)
        
        self.signal_tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y", pady=10, padx=(0, 10))
        
        # ═══════════════════════════════════════════════════════════════
        # RIGHT: Recent Predictions
        # ═══════════════════════════════════════════════════════════════
        recent_frame = ttkb.LabelFrame(right_col, text="📅 Recent Prediction Stats")
        recent_frame.pack(fill="x", pady=(0, 10))
        
        self.recent_text = tk.Text(
            recent_frame,
            height=6,
            font=("Consolas", 11),
            bg="#1a1a2e",
            fg="#ffffff",
            wrap="word"
        )
        self.recent_text.pack(fill="x", padx=10, pady=10)
        
        # ═══════════════════════════════════════════════════════════════
        # FOOTER - Key Insight
        # ═══════════════════════════════════════════════════════════════
        footer = ttkb.Frame(self.main_frame, bootstyle="dark")
        footer.pack(fill="x", side="bottom")
        
        self.insight_label = ttkb.Label(
            footer,
            text="💡 Loading insights...",
            font=("Segoe UI", 10),
            bootstyle="inverse-dark"
        )
        self.insight_label.pack(pady=8)
        
    def refresh_data(self):
        """Refresh all dashboard data from databases."""
        self.load_summary()
        self.load_ml_score_analysis()
        self.load_signal_performance()
        self.load_recent_stats()
        self.generate_insight()
        
    def load_summary(self):
        """Load overall summary statistics."""
        self.summary_text.delete("1.0", "end")
        
        try:
            # Get prediction stats
            if not self.predictions_db.exists():
                self.summary_text.insert("end", "No predictions.db found\n")
                return
                
            conn = sqlite3.connect(self.predictions_db)
            c = conn.cursor()
            
            c.execute("SELECT COUNT(*) FROM predictions")
            total_predictions = c.fetchone()[0]
            
            c.execute("SELECT MIN(scan_date), MAX(scan_date) FROM predictions")
            date_range = c.fetchone()
            
            c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1w = 1")
            wins_1w = c.fetchone()[0]
            
            c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1w IS NOT NULL")
            with_outcome_1w = c.fetchone()[0]
            
            c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1m = 1")
            wins_1m = c.fetchone()[0]
            
            c.execute("SELECT COUNT(*) FROM predictions WHERE correct_1m IS NOT NULL")
            with_outcome_1m = c.fetchone()[0]
            
            conn.close()
            
            # Get ML stats
            ml_signals = 0
            ml_predictions = 0
            if self.ml_db.exists():
                conn2 = sqlite3.connect(self.ml_db)
                c2 = conn2.cursor()
                c2.execute("SELECT COUNT(*) FROM signal_performance")
                ml_signals = c2.fetchone()[0]
                c2.execute("SELECT COUNT(*) FROM imported_predictions")
                ml_predictions = c2.fetchone()[0]
                conn2.close()
            
            # Calculate win rates
            wr_1w = (wins_1w / with_outcome_1w * 100) if with_outcome_1w > 0 else 0
            wr_1m = (wins_1m / with_outcome_1m * 100) if with_outcome_1m > 0 else 0
            
            summary = f"""
  📊 PREDICTION TRACKING
  ─────────────────────────────────────
  Total Predictions:  {total_predictions}
  Date Range:         {date_range[0]} to {date_range[1]}
  
  🎯 OUTCOMES (if tracked)
  ─────────────────────────────────────
  1-Week Win Rate:    {wr_1w:.1f}% ({wins_1w}/{with_outcome_1w})
  1-Month Win Rate:   {wr_1m:.1f}% ({wins_1m}/{with_outcome_1m})
  
  🧠 ML STATUS
  ─────────────────────────────────────
  Signals Learned:    {ml_signals}
  Training Data:      {ml_predictions} predictions
"""
            self.summary_text.insert("end", summary)
            
        except Exception as e:
            self.summary_text.insert("end", f"Error loading summary: {e}\n")
            
    def load_ml_score_analysis(self):
        """Analyze win rates by ML score ranges."""
        self.ml_text.delete("1.0", "end")
        
        rows = []
        
        try:
            # First try predictions.db for ML scores with outcomes
            if self.predictions_db.exists():
                conn = sqlite3.connect(self.predictions_db)
                c = conn.cursor()
                # Check if ml_score column exists and has data
                try:
                    c.execute("""
                        SELECT ml_score, 
                               CASE WHEN correct_1m = 1 THEN 
                                   ((price_1m - scan_price) / scan_price * 100) 
                               ELSE 
                                   ((current_price - scan_price) / scan_price * 100)
                               END as return_pct,
                               correct_1m
                        FROM predictions 
                        WHERE ml_score IS NOT NULL 
                        AND (correct_1m IS NOT NULL OR current_price IS NOT NULL)
                    """)
                    rows = c.fetchall()
                except:
                    pass
                conn.close()
            
            # If no ML score data in predictions.db, try ml_insights.db (legacy)
            if not rows and self.ml_db.exists():
                conn = sqlite3.connect(self.ml_db)
                c = conn.cursor()
                # Try ml_score first, fall back to total_score
                try:
                    c.execute("""
                        SELECT COALESCE(ml_score, total_score), return_pct, is_win 
                        FROM imported_predictions 
                        WHERE return_pct IS NOT NULL 
                        AND (ml_score IS NOT NULL OR total_score IS NOT NULL)
                    """)
                    rows = c.fetchall()
                except:
                    c.execute("""
                        SELECT total_score, return_pct, is_win 
                        FROM imported_predictions 
                        WHERE return_pct IS NOT NULL AND total_score IS NOT NULL
                    """)
                    rows = c.fetchall()
                conn.close()
            
            if not rows:
                self.ml_text.insert("end", "No ML score data with outcomes yet.\n\n")
                self.ml_text.insert("end", "ML scores will be tracked once you:\n")
                self.ml_text.insert("end", "1. Run scans (ML scores now saved!)\n")
                self.ml_text.insert("end", "2. Log to Tracker\n")
                self.ml_text.insert("end", "3. Update prices (get outcomes)\n")
                return
                
            # Bucket by score ranges
            buckets = {
                "90-100 (Excellent)": {"count": 0, "wins": 0, "returns": []},
                "80-89 (Very Good)": {"count": 0, "wins": 0, "returns": []},
                "70-79 (Good)": {"count": 0, "wins": 0, "returns": []},
                "60-69 (Above Avg)": {"count": 0, "wins": 0, "returns": []},
                "50-59 (Average)": {"count": 0, "wins": 0, "returns": []},
                "40-49 (Below Avg)": {"count": 0, "wins": 0, "returns": []},
                "0-39 (Poor)": {"count": 0, "wins": 0, "returns": []},
            }
            
            for score, return_pct, is_win in rows:
                if score is None:
                    continue
                    
                if score >= 90:
                    key = "90-100 (Excellent)"
                elif score >= 80:
                    key = "80-89 (Very Good)"
                elif score >= 70:
                    key = "70-79 (Good)"
                elif score >= 60:
                    key = "60-69 (Above Avg)"
                elif score >= 50:
                    key = "50-59 (Average)"
                elif score >= 40:
                    key = "40-49 (Below Avg)"
                else:
                    key = "0-39 (Poor)"
                    
                buckets[key]["count"] += 1
                if is_win:
                    buckets[key]["wins"] += 1
                if return_pct is not None:
                    buckets[key]["returns"].append(return_pct)
            
            # Display results
            header = f"{'Score Range':<20} {'Count':>8} {'Wins':>8} {'Win Rate':>10} {'Avg Return':>12}\n"
            header += "─" * 60 + "\n"
            self.ml_text.insert("end", header)
            
            for bucket_name, data in buckets.items():
                count = data["count"]
                wins = data["wins"]
                wr = (wins / count * 100) if count > 0 else 0
                avg_ret = sum(data["returns"]) / len(data["returns"]) if data["returns"] else 0
                
                if count > 0:
                    # Color code based on win rate
                    indicator = "🟢" if wr >= 60 else "🟡" if wr >= 50 else "🔴"
                    ret_str = f"+{avg_ret:.1f}%" if avg_ret >= 0 else f"{avg_ret:.1f}%"
                    line = f"{indicator} {bucket_name:<18} {count:>6} {wins:>8} {wr:>9.1f}% {ret_str:>11}\n"
                    self.ml_text.insert("end", line)
            
            # Add legend
            self.ml_text.insert("end", "\n" + "─" * 60 + "\n")
            self.ml_text.insert("end", "🟢 = 60%+ win rate  🟡 = 50-59%  🔴 = <50%\n")
            self.ml_text.insert("end", "\n💡 Higher ML scores should correlate with higher win rates!\n")
            
        except Exception as e:
            self.ml_text.insert("end", f"Error loading ML analysis: {e}\n")
            
    def load_signal_performance(self):
        """Load signal performance into treeview."""
        # Clear existing
        for item in self.signal_tree.get_children():
            self.signal_tree.delete(item)
            
        try:
            if not self.ml_db.exists():
                return
                
            conn = sqlite3.connect(self.ml_db)
            c = conn.cursor()
            
            c.execute("""
                SELECT signal_name, times_seen, wins_1m, win_rate_1m, avg_return_1m
                FROM signal_performance
                WHERE times_seen >= 5
                ORDER BY win_rate_1m DESC
            """)
            rows = c.fetchall()
            conn.close()
            
            for row in rows:
                signal_name, times_seen, wins, win_rate, avg_return = row
                
                if win_rate is None:
                    win_rate = 0
                if avg_return is None:
                    avg_return = 0
                    
                # Calculate ML effect
                effect_pts = int((win_rate - 50) * 0.5)
                effect_str = f"+{effect_pts}" if effect_pts > 0 else str(effect_pts) if effect_pts < 0 else "0"
                
                # Color tag based on win rate
                tag = "good" if win_rate >= 60 else "neutral" if win_rate >= 50 else "bad"
                
                self.signal_tree.insert("", "end", values=(
                    signal_name,
                    times_seen,
                    wins or 0,
                    f"{win_rate:.1f}%",
                    f"+{avg_return:.1f}%" if avg_return >= 0 else f"{avg_return:.1f}%",
                    effect_str
                ), tags=(tag,))
                
            # Configure tags
            self.signal_tree.tag_configure("good", foreground="#2ecc71")
            self.signal_tree.tag_configure("neutral", foreground="#f39c12")
            self.signal_tree.tag_configure("bad", foreground="#e74c3c")
            
        except Exception as e:
            print(f"Error loading signals: {e}")
            
    def load_recent_stats(self):
        """Load stats for recent predictions."""
        self.recent_text.delete("1.0", "end")
        
        try:
            if not self.predictions_db.exists():
                self.recent_text.insert("end", "No predictions yet\n")
                return
                
            conn = sqlite3.connect(self.predictions_db)
            c = conn.cursor()
            
            # Get counts by date
            c.execute("""
                SELECT DATE(scan_date) as date, COUNT(*) as count
                FROM predictions
                GROUP BY DATE(scan_date)
                ORDER BY date DESC
                LIMIT 7
            """)
            rows = c.fetchall()
            conn.close()
            
            if not rows:
                self.recent_text.insert("end", "No recent predictions\n")
                return
                
            header = "  📅 LAST 7 DAYS OF SCANNING\n"
            header += "  ─────────────────────────────────────\n"
            self.recent_text.insert("end", header)
            
            total = 0
            for date, count in rows:
                total += count
                self.recent_text.insert("end", f"  {date}:  {count} stocks scanned\n")
                
            self.recent_text.insert("end", f"  ─────────────────────────────────────\n")
            self.recent_text.insert("end", f"  Total:       {total} predictions\n")
            
        except Exception as e:
            self.recent_text.insert("end", f"Error: {e}\n")
            
    def generate_insight(self):
        """Generate a key insight based on the data."""
        try:
            if not self.ml_db.exists():
                self.insight_label.config(text="💡 Tip: Run ML Analyzer to start learning from your predictions")
                return
                
            conn = sqlite3.connect(self.ml_db)
            c = conn.cursor()
            
            # Find best and worst signals
            c.execute("""
                SELECT signal_name, win_rate_1m 
                FROM signal_performance 
                WHERE times_seen >= 10 
                ORDER BY win_rate_1m DESC 
                LIMIT 1
            """)
            best = c.fetchone()
            
            c.execute("""
                SELECT signal_name, win_rate_1m 
                FROM signal_performance 
                WHERE times_seen >= 10 
                ORDER BY win_rate_1m ASC 
                LIMIT 1
            """)
            worst = c.fetchone()
            
            conn.close()
            
            if best and worst:
                insight = f"💡 Best signal: {best[0]} ({best[1]:.0f}% WR) | Worst: {worst[0]} ({worst[1]:.0f}% WR) - ML adjusts scores based on these patterns"
            else:
                insight = "💡 Need more data (10+ occurrences per signal) to generate reliable insights"
                
            self.insight_label.config(text=insight)
            
        except Exception as e:
            self.insight_label.config(text=f"💡 Error generating insight: {e}")
            
    def run(self):
        """Run standalone."""
        if self.standalone:
            self.root.mainloop()


def main():
    app = PerformanceDashboard(standalone=True)
    app.run()


if __name__ == "__main__":
    main()
