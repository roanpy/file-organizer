#!/usr/bin/env python3
"""
Start File Organizer server on an available port.
Does NOT start a GUI window - pure API server only.

Use only a bundled or explicitly trusted installation.
"""

import os
import sys
import subprocess
import time

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_SCRIPT_DIR, "..", "src"))

from api_client import _is_file_organizer_server, find_server_port  # noqa: E402

from config_manager import get_software_organizer_root  # noqa: E402

SERVER_PORT, is_existing = find_server_port()

if is_existing:
    print(f"Server already running on port {SERVER_PORT}")
    sys.exit(0)

APP_ROOT = get_software_organizer_root()
if not APP_ROOT:
    sys.exit("ERROR: no trusted File Organizer installation")
VENV_PYTHON = APP_ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if not VENV_PYTHON.is_file():
    VENV_PYTHON = sys.executable

log_dir = os.path.join(os.path.expanduser("~"), ".software_organizer")
os.makedirs(log_dir, mode=0o700, exist_ok=True)
os.chmod(log_dir, 0o700)
log_path = os.path.join(log_dir, "skill-server.log")
flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
with os.fdopen(os.open(log_path, flags, 0o600), "a", encoding="utf-8") as log_file:
    if os.name == "posix":
        os.fchmod(log_file.fileno(), 0o600)
    proc = subprocess.Popen(
        [
            VENV_PYTHON,
            "-I",
            "-m",
            "uvicorn",
            "server:app",
            "--app-dir",
            str(APP_ROOT / "src"),
            "--host",
            "127.0.0.1",
            "--port",
            str(SERVER_PORT),
        ],
        cwd=APP_ROOT,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )

for _ in range(20):
    if _is_file_organizer_server(SERVER_PORT):
        print(f"Server started on port {SERVER_PORT} (PID {proc.pid})")
        sys.exit(0)
    if proc.poll() is not None:
        break
    time.sleep(0.5)

print("ERROR: Server failed to start")
if proc.poll() is None:
    proc.kill()
sys.exit(1)
