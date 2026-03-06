"""
QUANTUM STOCK ANALYZER - Command Terminal
Futuristic market intelligence system
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from pathlib import Path
import json
from datetime import datetime
import subprocess
import sys
import threading


class StockAnalyzerDashboard:
    """Quantum Market Intelligence Terminal"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("◢ QUANTUM STOCK ANALYZER ◣")
        self.root.geometry("1400x900")
        
        # Futuristic color scheme (Star Wars/Dune inspired)
        self.colors = {
            'bg_dark': '#0a0e27',           # Deep space blue
            'bg_medium': '#1a1f3a',         # Darker blue
            'bg_light': '#2a3f5f',          # Medium blue
            'accent_cyan': '#00d9ff',       # Bright cyan (hologram blue)
            'accent_orange': '#ff6b35',     # Warning orange
            'accent_green': '#00ff41',      # Matrix green
            'accent_gold': '#ffd700',       # Imperial gold
            'text_bright': '#e0e6ed',       # Bright text
            'text_dim': '#8892b0',          # Dim text
            'glow_blue': '#4da6ff',         # Glowing blue
            'danger_red': '#ff004d',        # Alert red
        }
        
        self.config_file = Path("automation_config.json")
        self.load_config()
        
        # Apply futuristic theme
        self.setup_theme()
        self.setup_ui()
        
    def load_config(self):
        """Load automation configuration"""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        else:
            self.config = {
                'morning_scan_time': '09:45',
                'evening_analysis_time': '17:30',
                'weekly_validation_day': 'Monday',
                'weekly_validation_time': '08:00',
                'enabled': True,
                'email_notifications': False,
                'email_address': None
            }
    
    def save_config(self):
        """Save automation configuration"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
        messagebox.showinfo("Success", "Configuration saved!")
    
    def load_initial_data(self):
        """Load initial data after UI is fully setup"""
        self.load_latest_results()
        self.load_performance_data()

    def set_status(self, message):
        """Safely set status text if status_var exists"""
        try:
            if hasattr(self, 'status_var') and self.status_var is not None:
                self.status_var.set(f"◢ SYSTEM: {message}")
        except Exception:
            # Silently ignore status updates during early init or if tkinter isn't available
            pass
    
    def setup_theme(self):
        """Configure futuristic theme"""
        # Configure root window
        self.root.configure(bg=self.colors['bg_dark'])
        
        # Create custom ttk style
        style = ttk.Style()
        style.theme_use('clam')  # Base theme
        
        # Configure Notebook (tabs)
        style.configure('TNotebook', 
                       background=self.colors['bg_dark'],
                       borderwidth=0)
        style.configure('TNotebook.Tab',
                       background=self.colors['bg_medium'],
                       foreground=self.colors['text_bright'],
                       padding=[20, 10],
                       borderwidth=0,
                       font=('Consolas', 10, 'bold'))
        style.map('TNotebook.Tab',
                 background=[('selected', self.colors['bg_light'])],
                 foreground=[('selected', self.colors['accent_cyan'])])
        
        # Configure Frames
        style.configure('TFrame',
                       background=self.colors['bg_dark'])
        style.configure('Dark.TFrame',
                       background=self.colors['bg_medium'])
        
        # Configure Labels
        style.configure('TLabel',
                       background=self.colors['bg_dark'],
                       foreground=self.colors['text_bright'],
                       font=('Consolas', 10))
        style.configure('Title.TLabel',
                       background=self.colors['bg_dark'],
                       foreground=self.colors['accent_cyan'],
                       font=('Orbitron', 24, 'bold'))
        style.configure('Subtitle.TLabel',
                       background=self.colors['bg_dark'],
                       foreground=self.colors['accent_gold'],
                       font=('Consolas', 11, 'bold'))
        style.configure('Status.TLabel',
                       background=self.colors['bg_medium'],
                       foreground=self.colors['accent_green'],
                       font=('Consolas', 9),
                       padding=5)
        
        # Configure Buttons
        style.configure('Quantum.TButton',
                       background=self.colors['bg_light'],
                       foreground=self.colors['accent_cyan'],
                       borderwidth=2,
                       relief='flat',
                       font=('Consolas', 10, 'bold'),
                       padding=10)
        style.map('Quantum.TButton',
                 background=[('active', self.colors['glow_blue'])],
                 foreground=[('active', self.colors['bg_dark'])])
        
        # Configure LabelFrame
        style.configure('TLabelframe',
                       background=self.colors['bg_dark'],
                       foreground=self.colors['accent_cyan'],
                       borderwidth=2,
                       relief='solid')
        style.configure('TLabelframe.Label',
                       background=self.colors['bg_dark'],
                       foreground=self.colors['accent_cyan'],
                       font=('Consolas', 11, 'bold'))
        
        # Configure Entry
        style.configure('TEntry',
                       fieldbackground=self.colors['bg_medium'],
                       foreground=self.colors['text_bright'],
                       borderwidth=1,
                       insertcolor=self.colors['accent_cyan'])
        
        # Configure Combobox
        style.configure('TCombobox',
                       fieldbackground=self.colors['bg_medium'],
                       background=self.colors['bg_light'],
                       foreground=self.colors['text_bright'],
                       borderwidth=1)
        
        # Configure Checkbutton
        style.configure('TCheckbutton',
                       background=self.colors['bg_dark'],
                       foreground=self.colors['text_bright'],
                       font=('Consolas', 10))

    
    def setup_ui(self):
        """Create the quantum interface"""
        
        # Header with glowing title
        header = tk.Frame(self.root, bg=self.colors['bg_dark'], height=80)
        header.pack(fill='x', padx=0, pady=0)
        
        title = tk.Label(header,
                        text="◢◤ QUANTUM MARKET INTELLIGENCE ◥◣",
                        font=('Orbitron', 26, 'bold'),
                        fg=self.colors['accent_cyan'],
                        bg=self.colors['bg_dark'])
        title.pack(pady=15)
        
        subtitle = tk.Label(header,
                           text="▓▒░ REAL-TIME ANALYSIS TERMINAL ░▒▓",
                           font=('Consolas', 10),
                           fg=self.colors['accent_gold'],
                           bg=self.colors['bg_dark'])
        subtitle.pack()
        
        # Separator line
        separator = tk.Frame(self.root, bg=self.colors['accent_cyan'], height=2)
        separator.pack(fill='x')
        
        # Status bar (create first so it exists for all tabs)
        self.status_var = tk.StringVar(value="◢ SYSTEM: READY")
        status_bar = tk.Label(self.root,
                             textvariable=self.status_var,
                             bg=self.colors['bg_medium'],
                             fg=self.colors['accent_green'],
                             font=('Consolas', 9),
                             anchor='w',
                             padx=10,
                             pady=5)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Create notebook (tabs)
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Tab 1: Quick Actions
        quick_tab = tk.Frame(notebook, bg=self.colors['bg_dark'])
        notebook.add(quick_tab, text='║ COMMAND CENTER ║')
        self.setup_quick_actions_tab(quick_tab)
        
        # Tab 2: Latest Results
        results_tab = tk.Frame(notebook, bg=self.colors['bg_dark'])
        notebook.add(results_tab, text='║ SCAN RESULTS ║')
        self.setup_results_tab(results_tab)
        
        # Tab 3: Automation Settings
        settings_tab = tk.Frame(notebook, bg=self.colors['bg_dark'])
        notebook.add(settings_tab, text='║ AUTOMATION ║')
        self.setup_settings_tab(settings_tab)
        
        # Tab 4: Performance Tracking
        performance_tab = tk.Frame(notebook, bg=self.colors['bg_dark'])
        notebook.add(performance_tab, text='║ ANALYTICS ║')
        self.setup_performance_tab(performance_tab)
        
        # Load initial data after all tabs are created
        self.root.after(100, self.load_initial_data)
    
    def setup_quick_actions_tab(self, parent):
        """Setup quantum command center"""
        
        # Title
        title = tk.Label(parent,
                        text="▓▒░ MISSION CONTROL ░▒▓",
                        font=('Orbitron', 20, 'bold'),
                        fg=self.colors['accent_cyan'],
                        bg=self.colors['bg_dark'])
        title.pack(pady=20)
        
        # Buttons container
        btn_container = tk.Frame(parent, bg=self.colors['bg_dark'])
        btn_container.pack(pady=20)
        
        # Button styling function
        def create_quantum_button(parent, text, command, row, col, color='accent_cyan'):
            btn = tk.Button(parent,
                           text=text,
                           command=command,
                           bg=self.colors['bg_light'],
                           fg=self.colors[color],
                           activebackground=self.colors[color],
                           activeforeground=self.colors['bg_dark'],
                           font=('Consolas', 11, 'bold'),
                           relief='flat',
                           bd=2,
                           highlightthickness=2,
                           highlightbackground=self.colors[color],
                           highlightcolor=self.colors[color],
                           width=32,
                           height=4,
                           cursor='hand2')
            btn.grid(row=row, column=col, padx=15, pady=15)
            
            # Hover effects
            def on_enter(e):
                btn['bg'] = self.colors[color]
                btn['fg'] = self.colors['bg_dark']
            
            def on_leave(e):
                btn['bg'] = self.colors['bg_light']
                btn['fg'] = self.colors[color]
            
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
            
            return btn
        
        # Create command buttons
        create_quantum_button(btn_container,
                             "◢ INITIATE BATCH SCAN\n━━━━━━━━━━━━━━━━━━\nMarket Hours Required",
                             self.run_batch_scan, 0, 0, 'accent_cyan')
        
        create_quantum_button(btn_container,
                             "◢ EARLY GROWTH SCAN\n━━━━━━━━━━━━━━━━━━\nAnytime Operation",
                             self.run_early_growth, 0, 1, 'accent_green')
        
        create_quantum_button(btn_container,
                             "◢ VALIDATE PREDICTIONS\n━━━━━━━━━━━━━━━━━━\n24+ Hours Post-Scan",
                             self.run_validation, 1, 0, 'accent_gold')
        
        create_quantum_button(btn_container,
                             "◢ VIEW REPORTS\n━━━━━━━━━━━━━━━━━━\nHolographic Display",
                             self.view_latest_report, 1, 1, 'glow_blue')
        
        create_quantum_button(btn_container,
                             "◢ ACTIVATE AUTOMATION\n━━━━━━━━━━━━━━━━━━\nBackground Protocol",
                             self.start_automation, 2, 0, 'accent_orange')
        
        # Terminal output section
        terminal_label = tk.Label(parent,
                                 text="▓▒░ SYSTEM TERMINAL ░▒▓",
                                 font=('Consolas', 12, 'bold'),
                                 fg=self.colors['accent_green'],
                                 bg=self.colors['bg_dark'])
        terminal_label.pack(pady=(30, 10))
        
        # Terminal frame with border
        terminal_frame = tk.Frame(parent, bg=self.colors['accent_green'], bd=2)
        terminal_frame.pack(padx=20, pady=5, fill='both', expand=True)
        
        self.log_text = scrolledtext.ScrolledText(terminal_frame,
                                                   bg=self.colors['bg_medium'],
                                                   fg=self.colors['accent_green'],
                                                   font=('Consolas', 9),
                                                   insertbackground=self.colors['accent_green'],
                                                   selectbackground=self.colors['glow_blue'],
                                                   selectforeground=self.colors['bg_dark'],
                                                   height=15,
                                                   width=140,
                                                   relief='flat')
        self.log_text.pack(padx=2, pady=2, fill='both', expand=True)
    
    def setup_results_tab(self, parent):
        """Setup quantum scan results display"""
        
        # Title
        title = tk.Label(parent,
                        text="▓▒░ MARKET SCAN RESULTS ░▒▓",
                        font=('Orbitron', 20, 'bold'),
                        fg=self.colors['accent_cyan'],
                        bg=self.colors['bg_dark'])
        title.pack(pady=20)
        
        # Refresh button
        refresh_btn = tk.Button(parent,
                               text="◢ REFRESH DATA ◣",
                               command=self.load_latest_results,
                               bg=self.colors['bg_light'],
                               fg=self.colors['accent_gold'],
                               activebackground=self.colors['accent_gold'],
                               activeforeground=self.colors['bg_dark'],
                               font=('Consolas', 10, 'bold'),
                               relief='flat',
                               bd=2,
                               highlightthickness=2,
                               highlightbackground=self.colors['accent_gold'],
                               cursor='hand2',
                               padx=20,
                               pady=8)
        refresh_btn.pack(pady=10)
        
        # Results display with holographic effect
        results_frame = tk.Frame(parent, bg=self.colors['accent_cyan'], bd=2)
        results_frame.pack(padx=20, pady=10, fill='both', expand=True)
        
        self.results_text = scrolledtext.ScrolledText(results_frame,
                                                       bg=self.colors['bg_medium'],
                                                       fg=self.colors['text_bright'],
                                                       font=('Consolas', 9),
                                                       insertbackground=self.colors['accent_cyan'],
                                                       selectbackground=self.colors['glow_blue'],
                                                       selectforeground=self.colors['bg_dark'],
                                                       height=32,
                                                       width=150,
                                                       relief='flat')
        self.results_text.pack(padx=2, pady=2, fill='both', expand=True)
    
    def setup_settings_tab(self, parent):
        """Setup quantum automation config"""
        
        # Title
        title = tk.Label(parent,
                        text="▓▒░ AUTOMATION PROTOCOLS ░▒▓",
                        font=('Orbitron', 20, 'bold'),
                        fg=self.colors['accent_cyan'],
                        bg=self.colors['bg_dark'])
        title.pack(pady=20)
        
        # Settings container with border
        settings_container = tk.Frame(parent, bg=self.colors['accent_gold'], bd=2)
        settings_container.pack(padx=40, pady=20, fill='x')
        
        settings_frame = tk.Frame(settings_container, bg=self.colors['bg_medium'], padx=30, pady=20)
        settings_frame.pack(padx=2, pady=2, fill='x')
        
        # Label styling
        def create_label(parent, text, row, col=0):
            lbl = tk.Label(parent, text=text,
                          bg=self.colors['bg_medium'],
                          fg=self.colors['text_bright'],
                          font=('Consolas', 10))
            lbl.grid(row=row, column=col, sticky='w', pady=8, padx=5)
            return lbl
        
        def create_entry(parent, var, row, col=1, width=12):
            entry = tk.Entry(parent, textvariable=var,
                           bg=self.colors['bg_light'],
                           fg=self.colors['text_bright'],
                           font=('Consolas', 10),
                           insertbackground=self.colors['accent_cyan'],
                           relief='flat',
                           bd=1,
                           width=width)
            entry.grid(row=row, column=col, sticky='w', pady=8, padx=5)
            return entry
        
        # Schedule settings
        create_label(settings_frame, "◢ Morning Scan Time (HH:MM):", 0)
        self.morning_time_var = tk.StringVar(value=self.config['morning_scan_time'])
        create_entry(settings_frame, self.morning_time_var, 0)
        create_label(settings_frame, "   Initiate: 09:45 EST", 0, 2)
        
        create_label(settings_frame, "◢ Evening Analysis Time (HH:MM):", 1)
        self.evening_time_var = tk.StringVar(value=self.config['evening_analysis_time'])
        create_entry(settings_frame, self.evening_time_var, 1)
        create_label(settings_frame, "   Initiate: 17:30 EST", 1, 2)
        
        create_label(settings_frame, "◢ Weekly Validation Day:", 2)
        self.validation_day_var = tk.StringVar(value=self.config['weekly_validation_day'])
        day_combo = ttk.Combobox(settings_frame,
                                textvariable=self.validation_day_var,
                                values=['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
                                width=10,
                                state='readonly')
        day_combo.grid(row=2, column=1, sticky='w', pady=8, padx=5)
        
        create_label(settings_frame, "◢ Validation Time (HH:MM):", 3)
        self.validation_time_var = tk.StringVar(value=self.config['weekly_validation_time'])
        create_entry(settings_frame, self.validation_time_var, 3)
        
        # Enable automation checkbox
        self.enabled_var = tk.BooleanVar(value=self.config['enabled'])
        enabled_check = tk.Checkbutton(settings_frame,
                                      text="◢ ENABLE QUANTUM AUTOMATION",
                                      variable=self.enabled_var,
                                      bg=self.colors['bg_medium'],
                                      fg=self.colors['accent_green'],
                                      selectcolor=self.colors['bg_light'],
                                      activebackground=self.colors['bg_medium'],
                                      activeforeground=self.colors['accent_green'],
                                      font=('Consolas', 11, 'bold'))
        enabled_check.grid(row=4, column=0, columnspan=3, sticky='w', pady=15)
        
        # Save button
        save_btn = tk.Button(settings_frame,
                            text="◢ SAVE CONFIGURATION ◣",
                            command=self.save_settings,
                            bg=self.colors['bg_light'],
                            fg=self.colors['accent_gold'],
                            activebackground=self.colors['accent_gold'],
                            activeforeground=self.colors['bg_dark'],
                            font=('Consolas', 11, 'bold'),
                            relief='flat',
                            bd=2,
                            highlightthickness=2,
                            highlightbackground=self.colors['accent_gold'],
                            cursor='hand2',
                            padx=30,
                            pady=10)
        save_btn.grid(row=5, column=0, columnspan=3, pady=20)
        
        # Instructions with quantum styling
        instructions_frame = tk.Frame(parent, bg=self.colors['accent_cyan'], bd=2)
        instructions_frame.pack(padx=40, pady=20, fill='both', expand=True)
        
        instructions = """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                           ◢◤ AUTOMATION PROTOCOL BRIEFING ◥◣
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

▓ MISSION SEQUENCE:
  1. Configure scan times using quantum chronometers above
  2. Engage 'Save Configuration' to commit protocols
  3. Navigate to Command Center tab
  4. Activate 'Start Automation' for background operations
  5. System will execute scans per configured schedule

▓ OPERATIONAL PARAMETERS:
  - Morning scans: Require active market hours (09:30 - 16:00 EST)
  - Evening analysis: Operational at all times (uses cached data)
  - Automation runs continuously in background mode
  
▓ ADVANCED DIRECTIVE:
  - Windows Task Scheduler integration available for system boot initialization
  - Navigate to Task Scheduler > Create Task > automation.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        """
        
        instructions_text = tk.Text(instructions_frame,
                                   bg=self.colors['bg_medium'],
                                   fg=self.colors['accent_cyan'],
                                   font=('Consolas', 9),
                                   height=18,
                                   width=110,
                                   wrap='word',
                                   relief='flat')
        instructions_text.pack(padx=2, pady=2, fill='both', expand=True)
        instructions_text.insert('1.0', instructions)
        instructions_text.config(state='disabled')
    
    def setup_performance_tab(self, parent):
        """Setup quantum analytics dashboard"""
        
        # Title
        title = tk.Label(parent,
                        text="▓▒░ PREDICTIVE ANALYTICS ░▒▓",
                        font=('Orbitron', 20, 'bold'),
                        fg=self.colors['accent_cyan'],
                        bg=self.colors['bg_dark'])
        title.pack(pady=20)
        
        # Stats container with glowing border
        stats_container = tk.Frame(parent, bg=self.colors['accent_gold'], bd=2)
        stats_container.pack(padx=40, pady=10, fill='x')
        
        stats_inner = tk.Frame(stats_container, bg=self.colors['bg_medium'], padx=20, pady=15)
        stats_inner.pack(padx=2, pady=2, fill='x')
        
        stats_label = tk.Label(stats_inner,
                              text="◢ SYSTEM PERFORMANCE METRICS ◣",
                              font=('Consolas', 12, 'bold'),
                              fg=self.colors['accent_gold'],
                              bg=self.colors['bg_medium'])
        stats_label.pack(pady=(0, 10))
        
        self.stats_text = tk.Text(stats_inner,
                                 bg=self.colors['bg_light'],
                                 fg=self.colors['text_bright'],
                                 font=('Consolas', 10),
                                 height=10,
                                 width=130,
                                 relief='flat',
                                 bd=0)
        self.stats_text.pack(fill='x')
        
        # Recent predictions section
        pred_label = tk.Label(parent,
                             text="◢ PREDICTION DATASTREAM ◣",
                             font=('Consolas', 12, 'bold'),
                             fg=self.colors['accent_cyan'],
                             bg=self.colors['bg_dark'])
        pred_label.pack(pady=(20, 10))
        
        # Predictions display
        pred_container = tk.Frame(parent, bg=self.colors['accent_cyan'], bd=2)
        pred_container.pack(padx=40, pady=5, fill='both', expand=True)
        
        self.predictions_text = scrolledtext.ScrolledText(pred_container,
                                                          bg=self.colors['bg_medium'],
                                                          fg=self.colors['text_bright'],
                                                          font=('Consolas', 9),
                                                          height=16,
                                                          width=130,
                                                          insertbackground=self.colors['accent_cyan'],
                                                          selectbackground=self.colors['glow_blue'],
                                                          selectforeground=self.colors['bg_dark'],
                                                          relief='flat')
        self.predictions_text.pack(padx=2, pady=2, fill='both', expand=True)
        
        # Refresh button
        refresh_btn = tk.Button(parent,
                               text="◢ REFRESH ANALYTICS ◣",
                               command=self.load_performance_data,
                               bg=self.colors['bg_light'],
                               fg=self.colors['accent_gold'],
                               activebackground=self.colors['accent_gold'],
                               activeforeground=self.colors['bg_dark'],
                               font=('Consolas', 10, 'bold'),
                               relief='flat',
                               bd=2,
                               highlightthickness=2,
                               highlightbackground=self.colors['accent_gold'],
                               cursor='hand2',
                               padx=20,
                               pady=8)
        refresh_btn.pack(pady=15)
    
    def run_batch_scan(self):
        """Run batch scan in background thread"""
        self.log_text.insert('end', f"\n{'='*80}\n")
        self.log_text.insert('end', f"Starting batch scan... {datetime.now().strftime('%H:%M:%S')}\n")
        self.log_text.insert('end', f"{'='*80}\n")
        self.set_status("Running batch scan...")
        
        def task():
            try:
                result = subprocess.run(
                    [sys.executable, 'run_batch_scan.py'],
                    capture_output=True,
                    text=True,
                    timeout=3600
                )
                
                self.log_text.insert('end', result.stdout)
                if result.stderr:
                    self.log_text.insert('end', f"\nErrors:\n{result.stderr}")
                
                if result.returncode == 0:
                    self.log_text.insert('end', "\n✓ Batch scan completed successfully!\n")
                    self.set_status("Batch scan completed")
                    messagebox.showinfo("Success", "Batch scan completed successfully!")
                else:
                    self.log_text.insert('end', "\n✗ Batch scan failed\n")
                    self.set_status("Batch scan failed")
                    
            except Exception as e:
                self.log_text.insert('end', f"\n✗ Error: {e}\n")
                self.set_status("Error")
            
            self.log_text.see('end')
        
        thread = threading.Thread(target=task, daemon=True)
        thread.start()
    
    def run_early_growth(self):
        """Run early growth analysis"""
        self.log_text.insert('end', f"\n{'='*80}\n")
        self.log_text.insert('end', f"Starting early growth analysis... {datetime.now().strftime('%H:%M:%S')}\n")
        self.log_text.insert('end', f"{'='*80}\n")
        self.set_status("Running early growth analysis...")
        
        def task():
            try:
                result = subprocess.run(
                    [sys.executable, 'early_growth_detector.py'],
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                self.log_text.insert('end', result.stdout)
                if result.stderr:
                    self.log_text.insert('end', f"\nErrors:\n{result.stderr}")
                
                if result.returncode == 0:
                    self.log_text.insert('end', "\n✓ Early growth analysis completed!\n")
                    self.set_status("Early growth analysis completed")
                    messagebox.showinfo("Success", "Early growth analysis completed!")
                else:
                    self.log_text.insert('end', "\n✗ Early growth analysis failed\n")
                    self.set_status("Analysis failed")
                    
            except Exception as e:
                self.log_text.insert('end', f"\n✗ Error: {e}\n")
                self.set_status("Error")
            
            self.log_text.see('end')
        
        thread = threading.Thread(target=task, daemon=True)
        thread.start()
    
    def run_validation(self):
        """Run performance validation"""
        self.log_text.insert('end', f"\n{'='*80}\n")
        self.log_text.insert('end', f"Starting performance validation... {datetime.now().strftime('%H:%M:%S')}\n")
        self.log_text.insert('end', f"{'='*80}\n")
        self.set_status("Running validation...")
        
        def task():
            try:
                result = subprocess.run(
                    [sys.executable, 'performance_tracker.py'],
                    capture_output=True,
                    text=True,
                    timeout=600
                )
                
                self.log_text.insert('end', result.stdout)
                if result.stderr:
                    self.log_text.insert('end', f"\nErrors:\n{result.stderr}")
                
                if result.returncode == 0:
                    self.log_text.insert('end', "\n✓ Performance validation completed!\n")
                    self.set_status("Validation completed")
                    messagebox.showinfo("Success", "Performance validation completed!")
                else:
                    self.log_text.insert('end', "\n✗ Validation failed\n")
                    self.set_status("Validation failed")
                    
            except Exception as e:
                self.log_text.insert('end', f"\n✗ Error: {e}\n")
                self.set_status("Error")
            
            self.log_text.see('end')
        
        thread = threading.Thread(target=task, daemon=True)
        thread.start()
    
    def view_latest_report(self):
        """Open latest HTML report"""
        reports_dir = Path("reports")
        if not reports_dir.exists():
            messagebox.showwarning("No Reports", "No reports found. Run a scan first.")
            return
        
        # Find latest HTML report
        html_files = list(reports_dir.glob("qualified_stocks_*.html"))
        if not html_files:
            messagebox.showwarning("No Reports", "No HTML reports found.")
            return
        
        latest = max(html_files, key=lambda p: p.stat().st_mtime)
        
        # Open in default browser
        import webbrowser
        webbrowser.open(latest.absolute().as_uri())
        self.set_status(f"Opened report: {latest.name}")
    
    def start_automation(self):
        """Start automation in background"""
        response = messagebox.askyesno(
            "Start Automation",
            "This will start the automated scanner in the background.\n\n"
            "Scans will run automatically on schedule.\n\n"
            "Continue?"
        )
        
        if response:
            try:
                # Start automation in separate process
                subprocess.Popen([sys.executable, 'automated_scanner.py'])
                messagebox.showinfo(
                    "Automation Started",
                    "Automation has been started in the background!\n\n"
                    "Check automation_logs/scheduler.log for details."
                )
                self.set_status("Automation started")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to start automation: {e}")
    
    def save_settings(self):
        """Save automation settings"""
        self.config['morning_scan_time'] = self.morning_time_var.get()
        self.config['evening_analysis_time'] = self.evening_time_var.get()
        self.config['weekly_validation_day'] = self.validation_day_var.get()
        self.config['weekly_validation_time'] = self.validation_time_var.get()
        self.config['enabled'] = self.enabled_var.get()
        
        self.save_config()
        self.set_status("Settings saved")
    
    def load_latest_results(self):
        """Load and display latest results"""
        self.results_text.delete('1.0', 'end')
        
        # Check for latest batch results
        batch_dir = Path("batch_results")
        if batch_dir.exists():
            json_files = list(batch_dir.glob("merged_results_*.json"))
            if json_files:
                latest = max(json_files, key=lambda p: p.stat().st_mtime)
                
                with open(latest, 'r') as f:
                    data = json.load(f)
                
                self.results_text.insert('end', f"Latest Results: {latest.name}\n")
                self.results_text.insert('end', f"Scan Date: {data.get('scan_date', 'Unknown')}\n")
                self.results_text.insert('end', f"Total Qualified Stocks: {len(data.get('qualified_stocks', []))}\n")
                self.results_text.insert('end', "\n" + "="*100 + "\n\n")
                
                # Show top 20 stocks
                stocks = data.get('qualified_stocks', [])
                self.results_text.insert('end', "Top 20 Stocks:\n\n")
                
                for i, stock in enumerate(stocks[:20], 1):
                    self.results_text.insert('end', f"{i}. {stock['ticker']} - {stock.get('name', 'N/A')}\n")
                    self.results_text.insert('end', f"   Score: {stock.get('final_score', 0):.1f} | ")
                    self.results_text.insert('end', f"Price: ${stock.get('current_price', 0):.2f} | ")
                    self.results_text.insert('end', f"Predicted Return: {stock.get('predicted_return', 0):.1f}%\n")
                    self.results_text.insert('end', f"   Reason: {stock.get('recommendation_reason', 'N/A')}\n\n")
                
                self.set_status(f"Loaded {len(stocks)} results from {latest.name}")
                return
        
        self.results_text.insert('end', "No results found. Run a scan first.")
        self.set_status("No results available")
    
    def load_performance_data(self):
        """Load and display performance data"""
        self.stats_text.delete('1.0', 'end')
        self.predictions_text.delete('1.0', 'end')
        
        # Load predictions
        pred_file = Path("performance_logs") / "predictions.json"
        if pred_file.exists():
            with open(pred_file, 'r') as f:
                predictions = json.load(f)
            
            total = len(predictions)
            validated = sum(1 for p in predictions if p.get('validated', False))
            
            self.stats_text.insert('end', f"Total Predictions: {total}\n")
            self.stats_text.insert('end', f"Validated Predictions: {validated}\n")
            self.stats_text.insert('end', f"Pending Validation: {total - validated}\n\n")
            
            if validated > 0:
                accurate = sum(1 for p in predictions if p.get('accurate', False))
                accuracy = (accurate / validated) * 100
                self.stats_text.insert('end', f"Accuracy Rate: {accuracy:.1f}%\n")
            else:
                self.stats_text.insert('end', "No validated predictions yet.\n")
                self.stats_text.insert('end', "Run validation after 1+ day to see accuracy.\n")
            
            # Show recent predictions
            self.predictions_text.insert('end', "Recent Predictions:\n\n")
            
            for i, pred in enumerate(sorted(predictions, key=lambda x: x.get('prediction_date', ''), reverse=True)[:15], 1):
                self.predictions_text.insert('end', f"{i}. {pred['ticker']} - {pred.get('name', 'N/A')}\n")
                self.predictions_text.insert('end', f"   Date: {pred['prediction_date']} | ")
                self.predictions_text.insert('end', f"Initial Price: ${pred['initial_price']:.2f} | ")
                
                # Handle predicted_return which might be string or number
                pred_return = pred.get('predicted_return', 0)
                if isinstance(pred_return, str):
                    pred_return = pred_return.replace('%', '').replace('+', '')
                    try:
                        pred_return = float(pred_return)
                    except:
                        pred_return = 0
                
                self.predictions_text.insert('end', f"Predicted: +{pred_return:.1f}%\n")
                
                if pred.get('validated'):
                    actual = pred.get('actual_return_1w', 0)
                    status = "[OK] Accurate" if pred.get('accurate') else "[X] Inaccurate"
                    self.predictions_text.insert('end', f"   Actual Return (1w): {actual:+.1f}% | Status: {status}\n")
                else:
                    self.predictions_text.insert('end', f"   Status: Pending validation\n")
                
                self.predictions_text.insert('end', "\n")
            
            self.set_status(f"Loaded {total} predictions")
        else:
            self.stats_text.insert('end', "No predictions found. Run a scan first.")
            self.set_status("No performance data available")
    
    def run(self):
        """Start the dashboard"""
        self.root.mainloop()


def main():
    app = StockAnalyzerDashboard()
    app.run()


if __name__ == "__main__":
    main()
