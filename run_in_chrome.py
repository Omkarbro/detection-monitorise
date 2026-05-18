"""
Auto-start Detection & Monitoring System and open in Chrome
"""

import sys
import os
import time
import webbrowser
import subprocess
from threading import Thread

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def start_dashboard():
    """Start the web dashboard"""
    print("[*] Starting Web Dashboard on http://localhost:8000...")
    os.system('C:/Users/ASUS/AppData/Local/Python/pythoncore-3.14-64/python.exe dashboard.py')

def start_main_system():
    """Start the main monitoring system"""
    print("[*] Starting Detection & Monitoring System...")
    os.system('C:/Users/ASUS/AppData/Local/Python/pythoncore-3.14-64/python.exe src/main_system.py')

def open_chrome():
    """Wait and open Chrome"""
    time.sleep(3)  # Wait for services to start
    
    print("[*] Opening Chrome browser...")
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    
    try:
        # Try default Chrome path
        webbrowser.open('http://localhost:8000')
    except:
        try:
            # Try alternative path
            subprocess.Popen([chrome_path, 'http://localhost:8000'])
        except:
            print("[!] Chrome not found. Please open browser manually:")
            print("    http://localhost:8000")

if __name__ == '__main__':
    print("=" * 70)
    print("Detection & Monitoring System - Chrome Launcher")
    print("=" * 70)
    print()
    
    # Start services in background threads
    dashboard_thread = Thread(target=start_dashboard, daemon=True)
    system_thread = Thread(target=start_main_system, daemon=True)
    chrome_thread = Thread(target=open_chrome, daemon=True)
    
    dashboard_thread.start()
    time.sleep(1)
    system_thread.start()
    chrome_thread.start()
    
    # Keep running
    try:
        print("\n[✓] Services running...")
        print("[✓] Dashboard: http://localhost:8000")
        print("[✓] Press Ctrl+C to stop\n")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[!] Shutting down...")
