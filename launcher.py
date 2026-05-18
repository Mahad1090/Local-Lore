#!/usr/bin/env python3
"""
Launcher for portable offline LLM chat application.
Starts Ollama, Flask app, and opens browser with no visible terminal windows.
"""

import os
import sys
import subprocess
import time
import requests
import webbrowser
import atexit
from pathlib import Path

# Resolve paths relative to executable
if getattr(sys, 'frozen', False):
    # Running as PyInstaller bundle
    base_dir = Path(sys._MEIPASS)
    exec_dir = Path(sys.executable).parent
else:
    # Running as normal Python script
    base_dir = Path(__file__).parent
    exec_dir = Path(sys.executable).parent

OLLAMA_EXE = base_dir / 'ollama' / 'ollama.exe'
APP_PY = base_dir / 'app.py'

# Subprocesses to track
ollama_proc = None
flask_proc = None


def cleanup():
    """Kill all subprocesses on exit."""
    global ollama_proc, flask_proc
    
    if flask_proc and flask_proc.poll() is None:
        print("Stopping Flask app...")
        flask_proc.terminate()
        try:
            flask_proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            flask_proc.kill()
    
    if ollama_proc and ollama_proc.poll() is None:
        print("Stopping Ollama...")
        ollama_proc.terminate()
        try:
            ollama_proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            ollama_proc.kill()


atexit.register(cleanup)


def wait_for_service(url, timeout=30, interval=0.5):
    """Poll URL until it responds or timeout."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            resp = requests.get(url, timeout=2)
            if resp.status_code in (200, 404):  # 404 means server is up
                return True
        except requests.RequestException:
            pass
        time.sleep(interval)
    return False


def main():
    global ollama_proc, flask_proc
    
    print("=" * 60)
    print("MyAI - Portable Offline LLM Chat")
    print("=" * 60)
    
    # Start Ollama
    if not OLLAMA_EXE.exists():
        print(f"ERROR: Ollama not found at {OLLAMA_EXE}")
        print("Please place ollama.exe in the ollama/ folder.")
        input("Press Enter to exit...")
        sys.exit(1)
    
    print(f"\n1. Starting Ollama from {OLLAMA_EXE}...")
    try:
        # CREATE_NO_WINDOW = 0x08000000 (Windows-only)
        ollama_proc = subprocess.Popen(
            [str(OLLAMA_EXE), 'serve'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=0x08000000,
            cwd=str(OLLAMA_EXE.parent)
        )
    except Exception as e:
        print(f"ERROR: Failed to start Ollama: {e}")
        sys.exit(1)
    
    print("   Waiting for Ollama to be ready", end="", flush=True)
    if not wait_for_service("http://localhost:11434"):
        print("\n   ERROR: Ollama failed to start or is unresponsive.")
        sys.exit(1)
    print(" ✓ Ready")
    
    # Start Flask app
    print(f"\n2. Starting Flask app...")
    try:
        flask_proc = subprocess.Popen(
            [sys.executable, str(APP_PY)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=str(base_dir),
            creationflags=0x08000000
        )
    except Exception as e:
        print(f"ERROR: Failed to start Flask: {e}")
        sys.exit(1)
    
    print("   Waiting for Flask to be ready", end="", flush=True)
    if not wait_for_service("http://localhost:5000"):
        print("\n   ERROR: Flask failed to start or is unresponsive.")
        sys.exit(1)
    print(" ✓ Ready")
    
    # Open browser
    print(f"\n3. Opening browser...")
    webbrowser.open("http://localhost:5000")
    print("   Browser opened at http://localhost:5000")
    
    print("\n" + "=" * 60)
    print("MyAI is now running. Close this window to shut down.")
    print("=" * 60 + "\n")
    
    # Keep launcher alive
    try:
        while True:
            time.sleep(1)
            # Check if processes are still alive
            if ollama_proc and ollama_proc.poll() is not None:
                print("ERROR: Ollama process died unexpectedly!")
                sys.exit(1)
            if flask_proc and flask_proc.poll() is not None:
                print("ERROR: Flask process died unexpectedly!")
                sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nShutting down...")


if __name__ == '__main__':
    main()
