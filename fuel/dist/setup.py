"""
setup.py  —  Run this if START.bat doesn't work.
Usage:  python setup.py
"""
import subprocess, sys, os

REQUIRED = [
    "Flask>=2.3.0",
    "Flask-SQLAlchemy>=3.0.0",
    "SQLAlchemy>=2.0.0",
    "Werkzeug>=2.3.0",
]

def run(cmd):
    return subprocess.call(cmd, shell=True)

print("=" * 50)
print("  Fuel Distribution — Setup & Launch")
print("=" * 50)
print(f"\nPython: {sys.version}\n")

print("[1/2] Installing / upgrading packages...")
pkgs = " ".join(f'"{p}"' for p in REQUIRED)
ret = run(f'{sys.executable} -m pip install {pkgs} --upgrade')
if ret != 0:
    print("\nERROR: pip install failed. Try manually:")
    print("  pip install Flask Flask-SQLAlchemy SQLAlchemy Werkzeug --upgrade")
    sys.exit(1)

print("\n[2/2] Launching app...")
print("\n  → Open http://127.0.0.1:5000")
print("  → Admin: admin@gmail.com / admin123")
print("  → Press Ctrl+C to stop\n")

os.chdir(os.path.dirname(os.path.abspath(__file__)))
run(f'{sys.executable} app.py')
