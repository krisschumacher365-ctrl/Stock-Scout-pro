"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                         STOCK SCOUT PRO                                       ║
║                    Unified Trading Analysis Suite                             ║
║                                                                               ║
║   Combines: Scanner | Tracker | Backtester | ML Analyzer                      ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import ttk, messagebox
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import sys
import os
import threading

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import unified theme
try:
    from ui_theme import COLORS, FONTS, PADDING, configure_ttk_styles
except ImportError:
    # Fallback colors if theme not available
    COLORS = {
        'bg_darkest': '#0f1419',
        'bg_dark': '#1a1f2e',
        'bg_medium': '#242d3d',
        'bg_light': '#2d3748',
        'primary': '#00d4aa',
        'text_primary': '#f1f5f9',
        'text_secondary': '#94a3b8',
    }
    FONTS = {
        'heading_xl': ('Segoe UI', 24, 'bold'),
        'heading_lg': ('Segoe UI', 18, 'bold'),
        'heading_sm': ('Segoe UI', 12, 'bold'),
        'body': ('Segoe UI', 11),
        'tab': ('Segoe UI', 10, 'bold'),
    }
    PADDING = {'md': 12, 'lg': 16}


class StockScoutPro:
    """Unified launcher for all Stock Scout tools."""
    
    def __init__(self):
        self.root = ttkb.Window(themename="superhero")
        self.root.title("📈 Stock Scout Pro - Unified Trading Suite")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 700)
        
        # Track loaded modules
        self.loaded_modules = {}
        self.module_frames = {}
        
        self.setup_ui()
        
    def setup_ui(self):
        """Build the main UI with notebook tabs."""
        
        # ═══════════════════════════════════════════════════════════════
        # HEADER - Cleaner, more minimal
        # ═══════════════════════════════════════════════════════════════
        header = ttkb.Frame(self.root, bootstyle="dark")
        header.pack(fill="x", padx=0, pady=0)
        
        # Left side - Logo and title
        left_header = ttkb.Frame(header, bootstyle="dark")
        left_header.pack(side="left", padx=20, pady=12)
        
        title_label = ttkb.Label(
            left_header,
            text="📈 STOCK SCOUT PRO",
            font=("Segoe UI", 18, "bold"),
            bootstyle="inverse-dark"
        )
        title_label.pack(side="left")
        
        subtitle = ttkb.Label(
            left_header,
            text="Scanner • Tracker • Backtester • ML Analyzer",
            font=("Segoe UI", 9),
            bootstyle="inverse-secondary"
        )
        subtitle.pack(side="left", padx=15)
        
        # Right side - Status indicator
        self.status_label = ttkb.Label(
            header,
            text="Ready",
            font=("Segoe UI", 9, "bold"),
            bootstyle="inverse-success",
            padding=(10, 5)
        )
        self.status_label.pack(side="right", padx=20, pady=10)
        
        # ═══════════════════════════════════════════════════════════════
        # NOTEBOOK (Tabs) - Cleaner styling
        # ═══════════════════════════════════════════════════════════════
        style = ttkb.Style()
        style.configure('TNotebook.Tab', font=('Segoe UI', 11, 'bold'), padding=[18, 8])
        
        self.notebook = ttkb.Notebook(self.root, bootstyle="dark")
        self.notebook.pack(fill="both", expand=True, padx=8, pady=(5, 8))
        
        # Create tab frames
        self.scanner_frame = ttkb.Frame(self.notebook)
        self.tracker_frame = ttkb.Frame(self.notebook)
        self.backtester_frame = ttkb.Frame(self.notebook)
        self.ml_frame = ttkb.Frame(self.notebook)
        self.dashboard_frame = ttkb.Frame(self.notebook)
        self.automation_frame = ttkb.Frame(self.notebook)
        
        # Add tabs with cleaner icons and spacing
        self.notebook.add(self.scanner_frame, text=" 🔍 Scanner ")
        self.notebook.add(self.tracker_frame, text=" 📊 Tracker ")
        self.notebook.add(self.backtester_frame, text=" ⏪ Backtester ")
        self.notebook.add(self.ml_frame, text=" 🧠 ML Analyzer ")
        self.notebook.add(self.dashboard_frame, text=" 📈 Dashboard ")
        self.notebook.add(self.automation_frame, text=" ⚡ Automation ")
        
        # Bind tab change to lazy loading
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        
        # Add loading placeholders to each tab
        self.add_loading_placeholder(self.scanner_frame, "Scanner", self.load_scanner)
        self.add_loading_placeholder(self.tracker_frame, "Tracker", self.load_tracker)
        self.add_loading_placeholder(self.backtester_frame, "Backtester", self.load_backtester)
        self.add_loading_placeholder(self.ml_frame, "ML Analyzer", self.load_ml_analyzer)
        self.add_loading_placeholder(self.dashboard_frame, "Dashboard", self.load_dashboard)
        self.add_loading_placeholder(self.automation_frame, "Automation", self.load_automation)
        
        # Load scanner by default (first tab)
        self.root.after(100, self.load_scanner)
        
        # ═══════════════════════════════════════════════════════════════
        # FOOTER - Minimal status bar
        # ═══════════════════════════════════════════════════════════════
        footer = ttkb.Frame(self.root, bootstyle="dark")
        footer.pack(fill="x", side="bottom")
        
        self.footer_status = ttkb.Label(
            footer,
            text="💡 Modules load on demand for faster startup",
            font=("Segoe UI", 8),
            bootstyle="inverse-secondary"
        )
        self.footer_status.pack(pady=4)
        
    def add_loading_placeholder(self, parent, name, load_func):
        """Add a placeholder with load button before module is loaded."""
        placeholder = ttkb.Frame(parent)
        placeholder.pack(fill="both", expand=True)
        
        # Center container
        center = ttkb.Frame(placeholder)
        center.place(relx=0.5, rely=0.5, anchor="center")
        
        icon_map = {
            "Scanner": "🔍",
            "Tracker": "📊", 
            "Backtester": "⏪",
            "ML Analyzer": "🧠",
            "Dashboard": "📈",
            "Automation": "⚡"
        }
        
        icon = ttkb.Label(
            center,
            text=icon_map.get(name, "📦"),
            font=("Segoe UI", 48)
        )
        icon.pack(pady=10)
        
        title = ttkb.Label(
            center,
            text=f"{name}",
            font=("Segoe UI", 24, "bold")
        )
        title.pack(pady=5)
        
        desc = ttkb.Label(
            center,
            text="Click button or switch to this tab to load",
            font=("Segoe UI", 12)
        )
        desc.pack(pady=5)
        
        load_btn = ttkb.Button(
            center,
            text=f"Load {name}",
            bootstyle="success-outline",
            command=load_func,
            width=20
        )
        load_btn.pack(pady=20)
        
        # Store reference to placeholder for removal later
        self.module_frames[name] = placeholder
        
    def on_tab_changed(self, event):
        """Handle tab changes - lazy load modules and refresh data."""
        tab_id = self.notebook.select()
        tab_text = self.notebook.tab(tab_id, "text").strip()
        
        if "Scanner" in tab_text and "scanner" not in self.loaded_modules:
            self.load_scanner()
        elif "Tracker" in tab_text:
            if "tracker" not in self.loaded_modules:
                self.load_tracker()
            else:
                # Auto-refresh tracker data when switching to tab
                try:
                    tracker = self.loaded_modules.get("tracker")
                    if tracker and hasattr(tracker, 'refresh_batches'):
                        tracker.refresh_batches()
                        self.footer_status.config(text="📊 Tracker refreshed with latest data")
                except Exception as e:
                    pass  # Silently ignore refresh errors
        elif "Backtester" in tab_text and "backtester" not in self.loaded_modules:
            self.load_backtester()
        elif "ML" in tab_text and "ml" not in self.loaded_modules:
            self.load_ml_analyzer()
        elif "Dashboard" in tab_text and "dashboard" not in self.loaded_modules:
            self.load_dashboard()
        elif "Automation" in tab_text and "automation" not in self.loaded_modules:
            self.load_automation()
            
    def load_scanner(self):
        """Load the Scanner module."""
        if "scanner" in self.loaded_modules:
            return
            
        self.status_label.config(text="Loading Scanner...", bootstyle="inverse-warning")
        self.root.update()
        
        try:
            # Clear placeholder
            if "Scanner" in self.module_frames:
                self.module_frames["Scanner"].destroy()
            
            # Import and embed scanner
            from scout_simple import StockScout
            
            # Create scanner instance embedded in our frame
            scanner = StockScout(parent=self.scanner_frame, standalone=False)
            
            self.loaded_modules["scanner"] = scanner
            self.status_label.config(text="Scanner loaded ✓", bootstyle="inverse-success")
            self.footer_status.config(text="🔍 Scanner ready - Find pre-breakout and breakout setups")
            
        except Exception as e:
            self.show_load_error(self.scanner_frame, "Scanner", str(e))
            self.status_label.config(text="Scanner failed", bootstyle="inverse-danger")
            
    def load_tracker(self):
        """Load the Tracker module."""
        if "tracker" in self.loaded_modules:
            return
            
        self.status_label.config(text="Loading Tracker...", bootstyle="inverse-warning")
        self.root.update()
        
        try:
            # Clear placeholder
            if "Tracker" in self.module_frames:
                self.module_frames["Tracker"].destroy()
            
            # Import and embed tracker
            from prediction_tracker import PredictionTracker
            
            tracker = PredictionTracker(parent=self.tracker_frame, standalone=False)
            
            self.loaded_modules["tracker"] = tracker
            self.status_label.config(text="Tracker loaded ✓", bootstyle="inverse-success")
            self.footer_status.config(text="📊 Tracker ready - Monitor your predictions and accuracy")
            
        except Exception as e:
            self.show_load_error(self.tracker_frame, "Tracker", str(e))
            self.status_label.config(text="Tracker failed", bootstyle="inverse-danger")
            
    def load_backtester(self):
        """Load the Backtester module."""
        if "backtester" in self.loaded_modules:
            return
            
        self.status_label.config(text="Loading Backtester...", bootstyle="inverse-warning")
        self.root.update()
        
        try:
            # Clear placeholder
            if "Backtester" in self.module_frames:
                self.module_frames["Backtester"].destroy()
            
            # Import and embed backtester
            from backtester import Backtester
            
            backtester = Backtester(parent=self.backtester_frame, standalone=False)
            
            self.loaded_modules["backtester"] = backtester
            self.status_label.config(text="Backtester loaded ✓", bootstyle="inverse-success")
            self.footer_status.config(text="⏪ Backtester ready - Test strategies on historical data")
            
        except Exception as e:
            self.show_load_error(self.backtester_frame, "Backtester", str(e))
            self.status_label.config(text="Backtester failed", bootstyle="inverse-danger")
            
    def load_ml_analyzer(self):
        """Load the ML Analyzer module."""
        if "ml" in self.loaded_modules:
            return
            
        self.status_label.config(text="Loading ML Analyzer...", bootstyle="inverse-warning")
        self.root.update()
        
        try:
            # Clear placeholder
            if "ML Analyzer" in self.module_frames:
                self.module_frames["ML Analyzer"].destroy()
            
            # Import and embed ML analyzer
            from ml_analyzer import MLAnalyzerUI
            
            ml = MLAnalyzerUI(parent=self.ml_frame, standalone=False)
            
            self.loaded_modules["ml"] = ml
            self.status_label.config(text="ML Analyzer loaded ✓", bootstyle="inverse-success")
            self.footer_status.config(text="🧠 ML Analyzer ready - Learn from past predictions")
            
        except Exception as e:
            self.show_load_error(self.ml_frame, "ML Analyzer", str(e))
            self.status_label.config(text="ML failed", bootstyle="inverse-danger")
            
    def load_dashboard(self):
        """Load the Performance Dashboard module."""
        if "dashboard" in self.loaded_modules:
            return
            
        self.status_label.config(text="Loading Dashboard...", bootstyle="inverse-warning")
        self.root.update()
        
        try:
            # Clear placeholder
            if "Dashboard" in self.module_frames:
                self.module_frames["Dashboard"].destroy()
            
            # Import and embed dashboard
            from performance_dashboard import PerformanceDashboard
            
            dashboard = PerformanceDashboard(parent=self.dashboard_frame, standalone=False)
            
            self.loaded_modules["dashboard"] = dashboard
            self.status_label.config(text="Dashboard loaded ✓", bootstyle="inverse-success")
            self.footer_status.config(text="📈 Dashboard ready - Track your ML and prediction performance")
            
        except Exception as e:
            self.show_load_error(self.dashboard_frame, "Dashboard", str(e))
            self.status_label.config(text="Dashboard failed", bootstyle="inverse-danger")
    
    def load_automation(self):
        """Load the Automation module."""
        if "automation" in self.loaded_modules:
            return
            
        self.status_label.config(text="Loading Automation...", bootstyle="inverse-warning")
        self.root.update()
        
        try:
            # Clear placeholder
            if "Automation" in self.module_frames:
                self.module_frames["Automation"].destroy()
            
            # Import and embed automation
            from automation_ui import AutomationUI
            
            automation = AutomationUI(parent=self.automation_frame, standalone=False)
            
            self.loaded_modules["automation"] = automation
            self.status_label.config(text="Automation loaded ✓", bootstyle="inverse-success")
            self.footer_status.config(text="⚡ Automation ready - Schedule and run scans automatically")
            
        except Exception as e:
            self.show_load_error(self.automation_frame, "Automation", str(e))
            self.status_label.config(text="Automation failed", bootstyle="inverse-danger")
            
    def show_load_error(self, parent, name, error):
        """Show error message when module fails to load."""
        error_frame = ttkb.Frame(parent)
        error_frame.pack(fill="both", expand=True)
        
        center = ttkb.Frame(error_frame)
        center.place(relx=0.5, rely=0.5, anchor="center")
        
        icon = ttkb.Label(center, text="⚠️", font=("Segoe UI", 48))
        icon.pack(pady=10)
        
        title = ttkb.Label(
            center,
            text=f"Failed to load {name}",
            font=("Segoe UI", 18, "bold"),
            bootstyle="danger"
        )
        title.pack(pady=5)
        
        error_text = ttkb.Label(
            center,
            text=f"Error: {error}",
            font=("Consolas", 10),
            wraplength=600
        )
        error_text.pack(pady=10)
        
        hint = ttkb.Label(
            center,
            text="You can still run this module standalone:\n"
                 f"python {name.lower().replace(' ', '_')}.py",
            font=("Segoe UI", 10)
        )
        hint.pack(pady=10)
        
    def run(self):
        """Start the application."""
        self.root.mainloop()


def main():
    app = StockScoutPro()
    app.run()


if __name__ == "__main__":
    main()
