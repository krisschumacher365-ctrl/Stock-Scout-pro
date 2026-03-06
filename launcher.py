#!/usr/bin/env python3
"""
Stock Scout Pro - Launcher
==========================
Simple launcher script for Stock Scout Pro.
Run this file to start the application.

Usage:
    python launcher.py           # Launch main scanner
    python launcher.py --ml      # Launch ML Analyzer only
"""

import sys
import subprocess
from pathlib import Path

def check_dependencies():
    """Check if required packages are installed"""
    required = ['ttkbootstrap', 'yfinance', 'pandas', 'requests', 'bs4']
    missing = []
    
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    
    if missing:
        print("❌ Missing packages:", ", ".join(missing))
        print("\nInstall with: pip install -r requirements.txt")
        return False
    
    return True

def launch_main():
    """Launch the main Stock Scout application"""
    script_dir = Path(__file__).parent
    main_script = script_dir / "scout_simple.py"
    
    if not main_script.exists():
        print(f"❌ Error: {main_script} not found!")
        return False
    
    print("🚀 Launching Stock Scout Pro...")
    
    # Import and run
    from scout_simple import StockScout
    app = StockScout()
    app.run()

def launch_ml():
    """Launch the ML Analyzer standalone"""
    script_dir = Path(__file__).parent
    ml_script = script_dir / "ml_analyzer.py"
    
    if not ml_script.exists():
        print(f"❌ Error: {ml_script} not found!")
        return False
    
    print("🧠 Launching ML Analyzer...")
    
    # Import and run
    from ml_analyzer import MLAnalyzerUI
    import tkinter as tk
    
    root = tk.Tk()
    app = MLAnalyzerUI(root=root, standalone=True)
    root.mainloop()

def main():
    """Main entry point"""
    print("=" * 50)
    print("  🚀 STOCK SCOUT PRO - Launcher")
    print("=" * 50)
    print()
    
    # Check dependencies first
    if not check_dependencies():
        sys.exit(1)
    
    # Parse args
    if len(sys.argv) > 1:
        if sys.argv[1] in ['--ml', '-m', 'ml']:
            launch_ml()
        elif sys.argv[1] in ['--help', '-h']:
            print(__doc__)
        else:
            print(f"Unknown option: {sys.argv[1]}")
            print("Use --help for options")
    else:
        # Default: launch main app
        launch_main()

if __name__ == "__main__":
    main()
