import json
import threading
import os
from datetime import datetime

LOG_FILE = "activity_log.json"
_log_lock = threading.Lock()

def _load_logs():
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r") as f:
                logs = json.load(f)
                print(f"[DEBUG] Loaded {len(logs)} audit log entries")
                return logs
        except Exception as e:
            print(f"[ERROR] Failed to load audit logs: {e}")
            return []
    else:
        print(f"[DEBUG] Log file {LOG_FILE} does not exist yet.")
    return []

def _save_logs(entries):
    with _log_lock:
        try:
            with open(LOG_FILE, "w") as f:
                json.dump(entries, f, indent=2)
            print(f"[DEBUG] Saved {len(entries)} audit log entries")
        except Exception as e:
            print(f"[ERROR] Failed to save audit logs: {e}")

def log_action(user: str, action: str, details: str, success: bool = True):
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": user,
        "action": action,
        "details": details,
        "success": success
    }
    print(f"[DEBUG] Logging action: user={user}, action={action}, success={success}")
    logs = _load_logs()
    logs.append(entry)
    if len(logs) > 5000:
        logs = logs[-5000:]  # keep last 5000
        print("[DEBUG] Audit log size limit exceeded, trimming old entries")
    _save_logs(logs)

def get_logs():
    logs = _load_logs()
    return logs
