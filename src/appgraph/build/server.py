"""The generated backend as a live server, for integration tests (moved from spl/tools.py)."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def start_backend_server(output_dir: str | Path, port: int | str) -> int:
    """Start `uvicorn app.main:app` in the backend folder, detached (it outlives the step that starts it); log to
    server.log; return the PID. Uses this interpreter's uvicorn, not whichever is first on PATH."""
    log = open(Path(output_dir) / "server.log", "w")
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)],
                            cwd=str(output_dir), stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return proc.pid


def wait_for_http(url: str, timeout_s: float) -> bool:
    deadline = time.time() + float(timeout_s)
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except (urllib.error.URLError, ConnectionError, OSError):
            time.sleep(0.5)
    return False


def stop_process(pid: int | str) -> str:
    try:
        os.kill(int(pid), signal.SIGTERM)
        return "stopped"
    except (ProcessLookupError, ValueError):
        return "not_running"


def run_acceptance_test(test_path: str | Path, timeout: float = 60) -> str:
    """'PASS' or 'FAIL: <output tail>'."""
    proc = subprocess.run([sys.executable, str(test_path)], capture_output=True, text=True, timeout=timeout)
    return "PASS" if proc.returncode == 0 else f"FAIL: {(proc.stdout + proc.stderr)[-2000:]}"
