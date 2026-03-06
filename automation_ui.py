"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                         AUTOMATION UI                                         ║
║                    Schedule & Run Scans Automatically                         ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import ttkbootstrap as ttkb
from ttkbootstrap.constants import *
import json
from pathlib import Path
from datetime import datetime, timedelta
import threading
import time
import subprocess
import sys
import os

# Import unified theme
try:
    from ui_theme import COLORS, FONTS, PADDING
except ImportError:
    COLORS = {
        'bg_darkest': '#0f1419',
        'bg_dark': '#1a1f2e',
        'bg_medium': '#242d3d',
        'primary': '#00d4aa',
        'text_primary': '#f1f5f9',
    }
    FONTS = {'body': ('Segoe UI', 11)}
    PADDING = {'md': 12}


class AutomationUI:
    """
    Automation control panel for Stock Scout Pro.
    Allows scheduling and running scans automatically.
    """
    
    def __init__(self, parent=None, standalone=True):
        if standalone:
            self.root = ttkb.Window(themename="superhero")
            self.root.title("⚡ Stock Scout - Automation")
            self.root.geometry("1200x800")
            self.parent = self.root
        else:
            self.root = None
            self.parent = parent
            
        self.config_file = Path("automation_config.json")
        self.log_file = Path("automation_logs") / "scheduler.log"
        self.log_file.parent.mkdir(exist_ok=True)
        
        # State
        self.automation_running = False
        self.scheduler_thread = None
        self.next_scan_time = None
        self.scan_results = []
        
        self.load_config()
        self.setup_ui()
        
        # Start status update timer
        if standalone:
            self.update_status_display()
            self.root.mainloop()
        else:
            self.parent.after(1000, self.update_status_display)
    
    def load_config(self):
        """Load automation configuration."""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
            # Add defaults for new fields
            if 'auto_ml_learning' not in self.config:
                self.config['auto_ml_learning'] = True
        else:
            self.config = {
                'morning_scan_time': '07:45',
                'evening_analysis_time': '17:30',
                'weekly_validation_day': 'Monday',
                'weekly_validation_time': '08:00',
                'enabled': False,
                'scan_type': 'prebreakout',  # prebreakout for ML predictions, breakout for manual research
                'auto_refresh_tracker': True,
                'auto_ml_learning': True,  # Auto-run ML pipeline after scans
                'scan_interval_minutes': 60,  # For continuous scanning
                'continuous_mode': False,
            }
            self.save_config()
    
    def save_config(self):
        """Save automation configuration."""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def setup_ui(self):
        """Build the automation UI."""
        main_frame = ttkb.Frame(self.parent)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # ═══════════════════════════════════════════════════════════════
        # HEADER
        # ═══════════════════════════════════════════════════════════════
        header = ttkb.Frame(main_frame)
        header.pack(fill="x", pady=(0, 20))
        
        title = ttkb.Label(
            header,
            text="⚡ Automation Control Center",
            font=("Segoe UI", 20, "bold")
        )
        title.pack(side="left")
        
        # Status indicator
        self.status_indicator = ttkb.Label(
            header,
            text="● STOPPED",
            font=("Segoe UI", 12, "bold"),
            bootstyle="danger"
        )
        self.status_indicator.pack(side="right", padx=10)
        
        # ═══════════════════════════════════════════════════════════════
        # TWO COLUMN LAYOUT
        # ═══════════════════════════════════════════════════════════════
        columns = ttkb.Frame(main_frame)
        columns.pack(fill="both", expand=True)
        
        # Left column - Controls
        left_col = ttkb.Frame(columns)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Right column - Logs
        right_col = ttkb.Frame(columns)
        right_col.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        # ═══════════════════════════════════════════════════════════════
        # QUICK ACTIONS (Left column)
        # ═══════════════════════════════════════════════════════════════
        actions_frame = ttkb.LabelFrame(left_col, text=" ⚡ Quick Actions ")
        actions_frame.pack(fill="x", pady=(0, 15), padx=5)
        
        btn_row1 = ttkb.Frame(actions_frame)
        btn_row1.pack(fill="x", pady=(10, 5), padx=10)
        
        self.start_btn = ttkb.Button(
            btn_row1,
            text="▶ Start Automation",
            bootstyle="success",
            command=self.start_automation,
            width=20
        )
        self.start_btn.pack(side="left", padx=5)
        
        self.stop_btn = ttkb.Button(
            btn_row1,
            text="■ Stop Automation",
            bootstyle="danger",
            command=self.stop_automation,
            width=20,
            state="disabled"
        )
        self.stop_btn.pack(side="left", padx=5)
        
        btn_row2 = ttkb.Frame(actions_frame)
        btn_row2.pack(fill="x", pady=5)
        
        ttkb.Button(
            btn_row2,
            text="🔍 Run Pre-Breakout Scan Now",
            bootstyle="info-outline",
            command=lambda: self.run_scan_now('prebreakout'),
            width=25
        ).pack(side="left", padx=5)
        
        ttkb.Button(
            btn_row2,
            text="💥 Run Breakout Scan Now",
            bootstyle="warning-outline",
            command=lambda: self.run_scan_now('breakout'),
            width=25
        ).pack(side="left", padx=5)
        
        btn_row3 = ttkb.Frame(actions_frame)
        btn_row3.pack(fill="x", pady=5)
        
        ttkb.Button(
            btn_row3,
            text="🔄 Run Both Scans Now",
            bootstyle="primary",
            command=lambda: self.run_scan_now('both'),
            width=25
        ).pack(side="left", padx=5)
        
        ttkb.Button(
            btn_row3,
            text="📊 Refresh Tracker",
            bootstyle="secondary-outline",
            command=self.refresh_tracker,
            width=25
        ).pack(side="left", padx=5)
        
        # ═══════════════════════════════════════════════════════════════
        # SCHEDULE SETTINGS (Left column)
        # ═══════════════════════════════════════════════════════════════
        schedule_frame = ttkb.LabelFrame(left_col, text=" 📅 Schedule Settings ")
        schedule_frame.pack(fill="x", pady=(0, 15), padx=5)
        
        # Scan type selection
        type_row = ttkb.Frame(schedule_frame)
        type_row.pack(fill="x", pady=(10, 5), padx=10)
        
        ttkb.Label(type_row, text="Scan Type:", font=("Segoe UI", 11)).pack(side="left")
        
        self.scan_type_var = tk.StringVar(value=self.config.get('scan_type', 'prebreakout'))
        type_combo = ttkb.Combobox(
            type_row,
            textvariable=self.scan_type_var,
            values=['prebreakout', 'breakout', 'both'],
            state='readonly',
            width=15
        )
        type_combo.pack(side="left", padx=10)
        type_combo.bind('<<ComboboxSelected>>', self.on_config_change)
        
        # Morning scan time
        morning_row = ttkb.Frame(schedule_frame)
        morning_row.pack(fill="x", pady=5)
        
        ttkb.Label(morning_row, text="Morning Scan:", font=("Segoe UI", 11)).pack(side="left")
        
        self.morning_time_var = tk.StringVar(value=self.config.get('morning_scan_time', '07:45'))
        morning_entry = ttkb.Entry(morning_row, textvariable=self.morning_time_var, width=10)
        morning_entry.pack(side="left", padx=10)
        morning_entry.bind('<FocusOut>', self.on_config_change)
        
        ttkb.Label(morning_row, text="(HH:MM, 24hr)", font=("Segoe UI", 9)).pack(side="left")
        
        # Evening scan time
        evening_row = ttkb.Frame(schedule_frame)
        evening_row.pack(fill="x", pady=5)
        
        ttkb.Label(evening_row, text="Evening Scan:", font=("Segoe UI", 11)).pack(side="left")
        
        self.evening_time_var = tk.StringVar(value=self.config.get('evening_analysis_time', '17:30'))
        evening_entry = ttkb.Entry(evening_row, textvariable=self.evening_time_var, width=10)
        evening_entry.pack(side="left", padx=10)
        evening_entry.bind('<FocusOut>', self.on_config_change)
        
        ttkb.Label(evening_row, text="(HH:MM, 24hr)", font=("Segoe UI", 9)).pack(side="left")
        
        # Continuous mode
        continuous_row = ttkb.Frame(schedule_frame)
        continuous_row.pack(fill="x", pady=10)
        
        self.continuous_var = tk.BooleanVar(value=self.config.get('continuous_mode', False))
        continuous_check = ttkb.Checkbutton(
            continuous_row,
            text="Continuous Mode (scan every X minutes)",
            variable=self.continuous_var,
            bootstyle="round-toggle",
            command=self.on_config_change
        )
        continuous_check.pack(side="left")
        
        self.interval_var = tk.StringVar(value=str(self.config.get('scan_interval_minutes', 60)))
        interval_entry = ttkb.Entry(continuous_row, textvariable=self.interval_var, width=5)
        interval_entry.pack(side="left", padx=10)
        interval_entry.bind('<FocusOut>', self.on_config_change)
        
        ttkb.Label(continuous_row, text="minutes", font=("Segoe UI", 9)).pack(side="left")
        
        # Auto-refresh tracker
        refresh_row = ttkb.Frame(schedule_frame)
        refresh_row.pack(fill="x", pady=5)
        
        self.auto_refresh_var = tk.BooleanVar(value=self.config.get('auto_refresh_tracker', True))
        refresh_check = ttkb.Checkbutton(
            refresh_row,
            text="Auto-refresh Tracker after each scan",
            variable=self.auto_refresh_var,
            bootstyle="round-toggle",
            command=self.on_config_change
        )
        refresh_check.pack(side="left")
        
        # Auto ML learning
        ml_row = ttkb.Frame(schedule_frame)
        ml_row.pack(fill="x", pady=5)
        
        self.auto_ml_var = tk.BooleanVar(value=self.config.get('auto_ml_learning', True))
        ml_check = ttkb.Checkbutton(
            ml_row,
            text="Auto-run ML pipeline (import → prices → learn)",
            variable=self.auto_ml_var,
            bootstyle="round-toggle",
            command=self.on_config_change
        )
        ml_check.pack(side="left")
        
        # ═══════════════════════════════════════════════════════════════
        # STATUS PANEL (Left column)
        # ═══════════════════════════════════════════════════════════════
        status_frame = ttkb.LabelFrame(left_col, text=" 📊 Status ")
        status_frame.pack(fill="both", expand=True, padx=5)
        
        self.status_text = ttkb.Label(
            status_frame,
            text="Automation is stopped.\nClick 'Start Automation' to begin scheduled scans.",
            font=("Segoe UI", 11),
            justify="left"
        )
        self.status_text.pack(anchor="w", pady=(10, 5), padx=10)
        
        self.next_scan_label = ttkb.Label(
            status_frame,
            text="Next scan: --",
            font=("Segoe UI", 11, "bold"),
            bootstyle="info"
        )
        self.next_scan_label.pack(anchor="w", pady=10)
        
        self.last_scan_label = ttkb.Label(
            status_frame,
            text="Last scan: Never",
            font=("Segoe UI", 10)
        )
        self.last_scan_label.pack(anchor="w", pady=5)
        
        # Recent results
        results_label = ttkb.Label(
            status_frame,
            text="Recent Scan Results:",
            font=("Segoe UI", 11, "bold")
        )
        results_label.pack(anchor="w", pady=(15, 5))
        
        self.results_list = tk.Listbox(
            status_frame,
            height=6,
            font=("Consolas", 10),
            bg="#1a1f2e",
            fg="#f1f5f9",
            selectmode="single"
        )
        self.results_list.pack(fill="x", pady=5)
        
        # ═══════════════════════════════════════════════════════════════
        # LOGS PANEL (Right column)
        # ═══════════════════════════════════════════════════════════════
        logs_frame = ttkb.LabelFrame(right_col, text=" 📝 Activity Log ")
        logs_frame.pack(fill="both", expand=True, padx=5)
        
        # Log controls
        log_controls = ttkb.Frame(logs_frame)
        log_controls.pack(fill="x", pady=(10, 10), padx=10)
        
        ttkb.Button(
            log_controls,
            text="🔄 Refresh",
            bootstyle="info-outline",
            command=self.refresh_logs,
            width=10
        ).pack(side="left", padx=2)
        
        ttkb.Button(
            log_controls,
            text="🗑 Clear",
            bootstyle="secondary-outline",
            command=self.clear_logs,
            width=10
        ).pack(side="left", padx=2)
        
        # Log display
        self.log_text = scrolledtext.ScrolledText(
            logs_frame,
            font=("Consolas", 9),
            bg="#0f1419",
            fg="#94a3b8",
            height=25,
            wrap="word"
        )
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Load existing logs
        self.refresh_logs()
    
    def on_config_change(self, event=None):
        """Save config when settings change."""
        self.config['scan_type'] = self.scan_type_var.get()
        self.config['morning_scan_time'] = self.morning_time_var.get()
        self.config['evening_analysis_time'] = self.evening_time_var.get()
        self.config['continuous_mode'] = self.continuous_var.get()
        self.config['auto_refresh_tracker'] = self.auto_refresh_var.get()
        self.config['auto_ml_learning'] = self.auto_ml_var.get()
        
        try:
            self.config['scan_interval_minutes'] = int(self.interval_var.get())
        except ValueError:
            self.config['scan_interval_minutes'] = 60
            
        self.save_config()
        self.log_message("Configuration updated")
    
    def log_message(self, message):
        """Log a message with timestamp (thread-safe)."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        # Thread-safe UI update
        def update_ui():
            try:
                self.log_text.insert("end", log_entry)
                self.log_text.see("end")
            except:
                pass
        
        target = self.root if self.root else self.parent
        if target:
            target.after(0, update_ui)
        
        # Save to file
        try:
            with open(self.log_file, 'a') as f:
                f.write(log_entry)
        except:
            pass
    
    def refresh_logs(self):
        """Refresh log display from file."""
        self.log_text.delete("1.0", "end")
        
        if self.log_file.exists():
            try:
                with open(self.log_file, 'r') as f:
                    # Read last 100 lines
                    lines = f.readlines()[-100:]
                    self.log_text.insert("end", "".join(lines))
                    self.log_text.see("end")
            except Exception as e:
                self.log_text.insert("end", f"Error reading logs: {e}")
    
    def clear_logs(self):
        """Clear log file and display."""
        if messagebox.askyesno("Clear Logs", "Clear all automation logs?"):
            try:
                with open(self.log_file, 'w') as f:
                    f.write("")
                self.log_text.delete("1.0", "end")
                self.log_message("Logs cleared")
            except Exception as e:
                messagebox.showerror("Error", f"Could not clear logs: {e}")
    
    def start_automation(self):
        """Start the automation scheduler."""
        if self.automation_running:
            return
        
        # Initialize scan lock if not present
        if not hasattr(self, '_scan_lock'):
            self._scan_lock = threading.Lock()
            self._scan_running = False
            
        self.automation_running = True
        self.config['enabled'] = True
        self.save_config()
        
        # Update UI
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_indicator.config(text="● RUNNING", bootstyle="success")
        
        self.log_message("Automation started")
        
        # Wait for old scheduler thread to finish before starting a new one
        if hasattr(self, 'scheduler_thread') and self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5)
        
        # Start scheduler thread
        self.scheduler_thread = threading.Thread(target=self.scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        
        self.update_status_display()
    
    def stop_automation(self):
        """Stop the automation scheduler."""
        self.automation_running = False
        self.config['enabled'] = False
        self.save_config()
        
        # Update UI
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_indicator.config(text="● STOPPED", bootstyle="danger")
        self.next_scan_label.config(text="Next scan: --")
        
        self.log_message("Automation stopped")
    
    def scheduler_loop(self):
        """Background thread that runs scheduled scans."""
        last_scan_minute = None  # Track last scan to avoid duplicates
        
        while self.automation_running:
            now = datetime.now()
            current_minute = now.strftime("%Y-%m-%d %H:%M")
            
            if self.config.get('continuous_mode', False):
                # Continuous mode - run at intervals
                interval = self.config.get('scan_interval_minutes', 60)
                self.next_scan_time = now + timedelta(minutes=interval)
                
                # Wait for interval (check every 30 seconds if still running)
                wait_seconds = interval * 60
                for _ in range(wait_seconds // 30):
                    if not self.automation_running:
                        return
                    time.sleep(30)
                
                if self.automation_running:
                    self.run_scheduled_scan()
            else:
                # Schedule mode - check for scheduled times
                current_hour = now.hour
                current_min = now.minute
                
                morning_time = self.config.get('morning_scan_time', '07:45')
                evening_time = self.config.get('evening_analysis_time', '17:30')
                
                # Parse config times (handle "5:10" or "05:10" format)
                def parse_time(time_str):
                    try:
                        parts = time_str.split(':')
                        return int(parts[0]), int(parts[1])
                    except:
                        return None, None
                
                morning_h, morning_m = parse_time(morning_time)
                evening_h, evening_m = parse_time(evening_time)
                
                # Check if it's time to run (and we haven't already run this minute)
                is_morning = (current_hour == morning_h and current_min == morning_m)
                is_evening = (current_hour == evening_h and current_min == evening_m)
                should_scan = is_morning or is_evening
                already_scanned = (current_minute == last_scan_minute)
                
                if should_scan and not already_scanned:
                    self.log_message(f"Scheduled scan triggered ({current_hour}:{current_min:02d})")
                    last_scan_minute = current_minute
                    self.run_scheduled_scan()
                else:
                    # Calculate next scan time
                    self.calculate_next_scan_time()
                
                time.sleep(10)  # Check every 10 seconds for more responsive triggering
    
    def calculate_next_scan_time(self):
        """Calculate when the next scheduled scan will run."""
        now = datetime.now()
        morning = self.config.get('morning_scan_time', '07:45')
        evening = self.config.get('evening_analysis_time', '17:30')
        
        try:
            morning_dt = datetime.strptime(f"{now.strftime('%Y-%m-%d')} {morning}", "%Y-%m-%d %H:%M")
            evening_dt = datetime.strptime(f"{now.strftime('%Y-%m-%d')} {evening}", "%Y-%m-%d %H:%M")
            
            if now < morning_dt:
                self.next_scan_time = morning_dt
            elif now < evening_dt:
                self.next_scan_time = evening_dt
            else:
                # Next morning
                self.next_scan_time = morning_dt + timedelta(days=1)
        except:
            self.next_scan_time = None
    
    def run_scheduled_scan(self):
        """Run a scheduled scan."""
        scan_type = self.config.get('scan_type', 'both')
        self.log_message(f"Starting scheduled {scan_type} scan...")
        
        try:
            self.run_scan_now(scan_type, scheduled=True)
        except Exception as e:
            self.log_message(f"ERROR: Scheduled scan failed - {e}")
    
    def _update_scanning_indicator(self, is_scanning):
        """Update UI to show scanning state (thread-safe)."""
        def update():
            if is_scanning:
                self.status_indicator.config(text="● SCANNING...", bootstyle="warning")
                self.status_text.config(
                    text="🔄 SCAN IN PROGRESS\n"
                         f"Type: {self.config.get('scan_type', 'both')}\n"
                         "Please wait..."
                )
            else:
                self.status_indicator.config(text="● RUNNING", bootstyle="success")
                self.status_text.config(
                    text=f"Automation is running.\n"
                         f"Mode: {'Continuous' if self.config.get('continuous_mode') else 'Scheduled'}\n"
                         f"Scan type: {self.config.get('scan_type', 'both')}"
                )
        
        target = self.root if self.root else self.parent
        if target:
            target.after(0, update)
    
    def run_scan_now(self, scan_type='both', scheduled=False):
        """Run a scan immediately."""
        # Prevent concurrent scans
        if not hasattr(self, '_scan_lock'):
            self._scan_lock = threading.Lock()
            self._scan_running = False
        
        if self._scan_running:
            source = "Scheduled" if scheduled else "Manual"
            self.log_message(f"{source} scan skipped - another scan is already running")
            return
        
        source = "Scheduled" if scheduled else "Manual"
        self.log_message(f"{source} {scan_type} scan started...")
        
        # Update UI to show scanning
        self._update_scanning_indicator(True)
        self._scan_running = True
        
        # Run in background thread
        thread = threading.Thread(
            target=self._execute_scan,
            args=(scan_type, source),
            daemon=True
        )
        thread.start()
    
    def _execute_scan(self, scan_type, source):
        """Execute the scan in background."""
        try:
            script_dir = Path(__file__).parent
            
            results = []
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'
            
            # Run as a SINGLE scan (headless_scanner handles both types in one pass)
            # This avoids scanning the same stocks twice when scan_type='both'
            self.log_message(f"Running {scan_type} scan (500 stocks, full analysis)...")
            result = subprocess.run(
                [sys.executable, str(script_dir / 'headless_scanner.py'), '--scan', scan_type, '--max', '500', '--auto'],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace',
                timeout=5400,  # 90 min timeout (prebreakout ~25-50 min, both ~50-80 min)
                cwd=str(script_dir),
                env=env
            )
            # Check for actual success by looking for success markers in output
            output = result.stdout or ''
            if 'Logged' in output and 'Tracker' in output:
                results.append(f"{scan_type}: SUCCESS")
                self.log_message(f"{scan_type} scan completed successfully")
            elif result.returncode == 0:
                results.append(f"{scan_type}: SUCCESS")
                self.log_message(f"{scan_type} scan completed successfully")
            else:
                results.append(f"{scan_type}: FAILED")
                error_info = result.stderr[:200] if result.stderr else result.stdout[:200] if result.stdout else "Unknown error"
                self.log_message(f"{scan_type} scan failed: {error_info}")
            
            # Update results list
            timestamp = datetime.now().strftime("%H:%M:%S")
            result_str = f"{timestamp} - {source}: {', '.join(results)}"
            self.scan_results.insert(0, result_str)
            self.scan_results = self.scan_results[:10]  # Keep last 10
            
            # Update UI (thread-safe)
            if self.root:
                self.root.after(0, self._update_results_list)
            else:
                self.parent.after(0, self._update_results_list)
            
            # Auto-refresh tracker if enabled
            if self.config.get('auto_refresh_tracker', True):
                self.log_message("Auto-refreshing tracker...")
                self.refresh_tracker()
            
            # Run ML pipeline to import, fetch prices, and update weights
            if self.config.get('auto_ml_learning', True):
                self.run_ml_pipeline()
                
            self.log_message(f"{source} scan completed: {', '.join(results)}")
            
            # Update last scan time
            self.last_scan_time = datetime.now()
            
            # Reset scanning indicator
            self._update_scanning_indicator(False)
            self._scan_running = False
            
        except subprocess.TimeoutExpired:
            self.log_message("ERROR: Scan timed out after 90 minutes")
            self._update_scanning_indicator(False)
            self._scan_running = False
        except Exception as e:
            self.log_message(f"ERROR: Scan failed - {e}")
            self._update_scanning_indicator(False)
            self._scan_running = False
    
    def _update_results_list(self):
        """Update the results listbox (must run on main thread)."""
        self.results_list.delete(0, "end")
        for result in self.scan_results:
            self.results_list.insert("end", result)
    
    def refresh_tracker(self):
        """Refresh the prediction tracker."""
        try:
            # Try to find and call parent's tracker refresh
            parent = self.parent
            while parent:
                if hasattr(parent, 'master'):
                    parent = parent.master
                    if hasattr(parent, 'loaded_modules'):
                        tracker = parent.loaded_modules.get('tracker')
                        if tracker and hasattr(tracker, 'refresh_batches'):
                            tracker.refresh_batches()
                            self.log_message("Tracker refreshed")
                            return
                else:
                    break
            
            self.log_message("Tracker refresh requested (not embedded)")
        except Exception as e:
            self.log_message(f"Could not refresh tracker: {e}")
    
    def run_ml_pipeline(self):
        """Run the full ML pipeline: import → fetch prices → analyze."""
        self.log_message("Starting ML pipeline...")
        
        try:
            from ml_analyzer import MLAnalyzer
            analyzer = MLAnalyzer()
            
            # Step 1: Import new scan results
            self.log_message("ML: Importing new scan results...")
            import_result = analyzer.import_batch_results()
            if isinstance(import_result, dict):
                imported = import_result.get('imported', 0)
                self.log_message(f"ML: Imported {imported} new predictions")
            
            # Step 2: Fetch prices for old predictions (1W/1M)
            self.log_message("ML: Fetching prices for outcomes...")
            try:
                price_result = analyzer.update_imported_prices()
                if isinstance(price_result, dict):
                    fetched = price_result.get('updated', 0)
                    self.log_message(f"ML: Updated {fetched} price outcomes")
            except Exception as e:
                self.log_message(f"ML: Price fetch skipped - {str(e)[:50]}")
            
            # Step 2b: Also import tracker predictions into ML insights
            self.log_message("ML: Importing tracker predictions...")
            try:
                tracker_result = analyzer.import_tracker_predictions()
                if isinstance(tracker_result, dict):
                    imported_t = tracker_result.get('imported', 0)
                    if imported_t > 0:
                        self.log_message(f"ML: Imported {imported_t} tracker predictions")
            except Exception as e:
                self.log_message(f"ML: Tracker import skipped - {str(e)[:50]}")
            
            # Step 3: Run analysis to update signal weights
            self.log_message("ML: Analyzing patterns and updating weights...")
            try:
                analysis = analyzer.generate_insights_report()
                if isinstance(analysis, dict):
                    predictions_count = len(analyzer.get_predictions_with_outcomes())
                    patterns = analysis.get('patterns', [])
                    patterns_count = len(patterns) if isinstance(patterns, list) else 0
                    news_learnings = analysis.get('news_learnings', 0)
                    self.log_message(f"ML: Analyzed {predictions_count} predictions, found {patterns_count} patterns")
                    if news_learnings > 0:
                        self.log_message(f"ML: News scorer learned from {news_learnings} outcomes")
            except Exception as e:
                self.log_message(f"ML: Analysis error - {str(e)[:50]}")
            
            self.log_message("ML pipeline complete")
            
        except Exception as e:
            self.log_message(f"ML pipeline error: {str(e)[:100]}")
    
    def update_status_display(self):
        """Update status display periodically."""
        if self.automation_running:
            if self.next_scan_time:
                time_str = self.next_scan_time.strftime("%H:%M:%S")
                remaining = self.next_scan_time - datetime.now()
                mins = int(remaining.total_seconds() // 60)
                self.next_scan_label.config(text=f"Next scan: {time_str} ({mins} min)")
            
            self.status_text.config(
                text=f"Automation is running.\n"
                     f"Mode: {'Continuous' if self.config.get('continuous_mode') else 'Scheduled'}\n"
                     f"Scan type: {self.config.get('scan_type', 'both')}"
            )
        else:
            self.status_text.config(
                text="Automation is stopped.\nClick 'Start Automation' to begin scheduled scans."
            )
        
        # Update last scan time
        if hasattr(self, 'last_scan_time') and self.last_scan_time:
            time_str = self.last_scan_time.strftime("%Y-%m-%d %H:%M:%S")
            self.last_scan_label.config(text=f"Last scan: {time_str}")
        
        # Schedule next update
        target = self.root if self.root else self.parent
        if target:
            target.after(5000, self.update_status_display)


def main():
    app = AutomationUI(standalone=True)


if __name__ == "__main__":
    main()
