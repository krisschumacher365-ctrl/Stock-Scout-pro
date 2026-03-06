"""
Create Desktop Shortcut for Quantum Stock Analyzer
"""

import os
import winshell
from pathlib import Path
from win32com.client import Dispatch

def create_desktop_shortcut():
    """Create a desktop shortcut for the dashboard"""
    
    # Get paths
    desktop = winshell.desktop()
    analyzer_dir = Path(__file__).parent
    batch_file = analyzer_dir / "launch_dashboard.bat"
    
    # Create shortcut
    shell = Dispatch('WScript.Shell')
    shortcut_path = os.path.join(desktop, "Quantum Stock Analyzer.lnk")
    shortcut = shell.CreateShortCut(shortcut_path)
    
    # Set properties
    shortcut.Targetpath = str(batch_file)
    shortcut.WorkingDirectory = str(analyzer_dir)
    shortcut.Description = "Quantum Market Intelligence Terminal"
    
    # Try to use a stock market icon from Windows
    # Using the default calculator icon as placeholder (looks like a display)
    shortcut.IconLocation = r"C:\Windows\System32\calc.exe,0"
    
    shortcut.save()
    
    print(f"✓ Desktop shortcut created: {shortcut_path}")
    print()
    print("To customize the icon:")
    print("1. Right-click the shortcut → Properties")
    print("2. Click 'Change Icon'")
    print("3. Browse to a custom .ico file or choose from Windows icons")
    print()
    print("Suggested icon locations:")
    print("  - C:\\Windows\\System32\\imageres.dll (lots of icons)")
    print("  - C:\\Windows\\System32\\shell32.dll (classic icons)")

if __name__ == "__main__":
    try:
        create_desktop_shortcut()
    except ImportError:
        print("Installing required packages...")
        import subprocess
        subprocess.run(["pip", "install", "pywin32", "winshell"], check=True)
        print("\nPackages installed! Run this script again.")
    except Exception as e:
        print(f"Error: {e}")
        print()
        print("MANUAL SHORTCUT CREATION:")
        print("1. Right-click on your desktop → New → Shortcut")
        print(f"2. Location: C:\\Users\\kriss\\stocks\\stock-analyzer\\launch_dashboard.bat")
        print("3. Name: Quantum Stock Analyzer")
        print("4. Right-click shortcut → Properties → Change Icon")
        print("5. Browse: C:\\Windows\\System32\\imageres.dll")
        print("   (Choose icon #109 for chart/graph or #174 for computer)")
