"""
Automated Stock Analyzer
Runs scans automatically and generates reports on schedule
"""

import schedule
import time
from datetime import datetime, time as dt_time
import subprocess
import sys
from pathlib import Path
import json


class AutomatedScanner:
    """Manages automated scanning schedule"""
    
    def __init__(self):
        self.log_file = Path("automation_logs") / "scheduler.log"
        self.log_file.parent.mkdir(exist_ok=True)
        self.config_file = Path("automation_config.json")
        self.load_config()
    
    def load_config(self):
        """Load automation configuration"""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        else:
            # Default configuration
            self.config = {
                'morning_scan_time': '09:45',  # 15 min after market open
                'evening_analysis_time': '17:30',  # After market close
                'weekly_validation_day': 'Monday',  # Day to run validation
                'weekly_validation_time': '08:00',
                'enabled': True,
                'email_notifications': False,
                'email_address': None
            }
            self.save_config()
    
    def save_config(self):
        """Save automation configuration"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def log(self, message):
        """Log a message with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        print(log_entry.strip())
        
        with open(self.log_file, 'a') as f:
            f.write(log_entry)
    
    def run_batch_scan(self):
        """Run the batch scanner"""
        self.log("Starting batch scan...")
        
        try:
            # Run batch scanner
            result = subprocess.run(
                [sys.executable, 'run_batch_scan.py'],
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )
            
            if result.returncode == 0:
                self.log("[OK] Batch scan completed successfully")
                
                # Send notification if enabled
                if self.config.get('email_notifications'):
                    self.send_notification("Batch Scan Complete", "Morning scan finished successfully")
            else:
                self.log(f"[X] Batch scan failed: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            self.log("[X] Batch scan timed out after 1 hour")
        except Exception as e:
            self.log(f"[X] Error running batch scan: {e}")
    
    def run_early_growth_analysis(self):
        """Run the early growth detector"""
        self.log("Starting early growth analysis...")
        
        try:
            result = subprocess.run(
                [sys.executable, 'early_growth_detector.py'],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                self.log("[OK] Early growth analysis completed successfully")
                
                if self.config.get('email_notifications'):
                    self.send_notification("Early Growth Analysis Complete", "Evening analysis finished")
            else:
                self.log(f"[X] Early growth analysis failed: {result.stderr}")
                
        except Exception as e:
            self.log(f"[X] Error running early growth analysis: {e}")
    
    def run_performance_validation(self):
        """Run performance validation"""
        self.log("Starting performance validation...")
        
        try:
            result = subprocess.run(
                [sys.executable, 'performance_tracker.py'],
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            
            if result.returncode == 0:
                self.log("[OK] Performance validation completed successfully")
                
                if self.config.get('email_notifications'):
                    self.send_notification("Performance Validation Complete", "Weekly validation finished")
            else:
                self.log(f"[X] Performance validation failed: {result.stderr}")
                
        except Exception as e:
            self.log(f"[X] Error running performance validation: {e}")
    
    def send_notification(self, subject, message):
        """Send email notification (placeholder for future implementation)"""
        # TODO: Implement email notifications
        self.log(f"Notification: {subject} - {message}")
    
    def setup_schedule(self):
        """Configure the schedule based on config"""
        self.log("Setting up schedule...")
        
        # Morning scan (market hours)
        morning_time = self.config['morning_scan_time']
        schedule.every().monday.at(morning_time).do(self.run_batch_scan)
        schedule.every().tuesday.at(morning_time).do(self.run_batch_scan)
        schedule.every().wednesday.at(morning_time).do(self.run_batch_scan)
        schedule.every().thursday.at(morning_time).do(self.run_batch_scan)
        schedule.every().friday.at(morning_time).do(self.run_batch_scan)
        
        # Evening analysis (after market close)
        evening_time = self.config['evening_analysis_time']
        schedule.every().monday.at(evening_time).do(self.run_early_growth_analysis)
        schedule.every().tuesday.at(evening_time).do(self.run_early_growth_analysis)
        schedule.every().wednesday.at(evening_time).do(self.run_early_growth_analysis)
        schedule.every().thursday.at(evening_time).do(self.run_early_growth_analysis)
        schedule.every().friday.at(evening_time).do(self.run_early_growth_analysis)
        
        # Weekly validation
        validation_day = self.config['weekly_validation_day'].lower()
        validation_time = self.config['weekly_validation_time']
        getattr(schedule.every(), validation_day).at(validation_time).do(self.run_performance_validation)
        
        self.log(f"[OK] Schedule configured:")
        self.log(f"  - Morning scans: Weekdays at {morning_time}")
        self.log(f"  - Evening analysis: Weekdays at {evening_time}")
        self.log(f"  - Weekly validation: {validation_day.title()}s at {validation_time}")
    
    def run(self):
        """Start the automated scanner"""
        print()
        print("=" * 100)
        print(" " * 35 + "AUTOMATED STOCK ANALYZER")
        print(" " * 30 + "Running in Background Mode")
        print("=" * 100)
        print()
        
        if not self.config['enabled']:
            print("❌ Automation is disabled in config")
            return
        
        self.setup_schedule()
        
        print("[OK] Automation started successfully")
        print()
        print("📅 Schedule:")
        print(f"  Morning Scans: Weekdays at {self.config['morning_scan_time']}")
        print(f"  Evening Analysis: Weekdays at {self.config['evening_analysis_time']}")
        print(f"  Weekly Validation: {self.config['weekly_validation_day']}s at {self.config['weekly_validation_time']}")
        print()
        print("💡 Press Ctrl+C to stop")
        print()
        print("📝 Logs: automation_logs/scheduler.log")
        print()
        
        # Keep running
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            print("\n\n[OK] Automation stopped")
            self.log("Automation stopped by user")


def main():
    scanner = AutomatedScanner()
    scanner.run()


if __name__ == "__main__":
    main()
