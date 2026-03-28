"""
File storage management for sessions, cookies, screenshots, logs.
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


def ensure_dir(path: str) -> None:
    """Create directory if it doesn't exist."""
    Path(path).mkdir(parents=True, exist_ok=True)


def ensure_dirs() -> None:
    """Ensure all required directories exist."""
    base = Path(os.getenv('BASE_DIR', '.'))
    dirs = [
        os.getenv('SESSIONS_DIR', base / 'data' / 'sessions'),
        os.getenv('COOKIES_DIR', base / 'data' / 'cookies'),
        os.getenv('SCREENSHOTS_DIR', base / 'data' / 'screenshots'),
        os.getenv('LOGS_DIR', base / 'data' / 'logs'),
    ]
    for d in dirs:
        ensure_dir(str(d))


def get_cookie_path(session_id: str, filename: str = "cookies.json") -> str:
    """Get full path for cookies file."""
    base = os.getenv('COOKIES_DIR', './data/cookies')
    return os.path.join(base, f"{session_id}_{filename}")


def get_session_path(session_id: str, name: str = "session") -> str:
    """Get full path for session-related file."""
    base = os.getenv('SESSIONS_DIR', './data/sessions')
    return os.path.join(base, f"{session_id}_{name}.pkl")


def get_screenshot_path(session_id: str, suffix: str = "") -> str:
    """Get full path for screenshot file."""
    base = os.getenv('SCREENSHOTS_DIR', './data/screenshots')
    timestamp = int(time.time())
    filename = f"{session_id}_{timestamp}{suffix}.png"
    return os.path.join(base, filename)


def get_log_path(session_id: str, log_type: str = "bot") -> str:
    """Get full path for log file."""
    base = os.getenv('LOGS_DIR', './data/logs')
    return os.path.join(base, f"{session_id}_{log_type}.log")
