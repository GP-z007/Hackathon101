import json
import threading
import os
from datetime import datetime

class StorageManager:
    def __init__(self, filename="container_manager_storage.json"):
        self.filename = filename
        self.lock = threading.Lock()
        self._data = {
            "alerts": [],
            "user_preferences": {},
        }
        self.load()

    def load(self):
        if os.path.exists(self.filename):
            try:
                with open(self.filename, "r") as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {"alerts": [], "user_preferences": {}}

    def save(self):
        with self.lock:
            try:
                with open(self.filename, "w") as f:
                    json.dump(self._data, f, indent=2)
            except Exception as e:
                print(f"Error saving storage file: {e}")

    def add_alert(self, alert_message):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.lock:
            self._data["alerts"].append({"timestamp": timestamp, "message": alert_message})
            # Optional: limit stored alerts to last 1000 entries
            if len(self._data["alerts"]) > 1000:
                self._data["alerts"] = self._data["alerts"][-1000:]
        self.save()

    def get_alerts(self):
        with self.lock:
            return list(self._data.get("alerts", []))

    def save_user_preference(self, key, value):
        with self.lock:
            self._data["user_preferences"][key] = value
        self.save()

    def load_user_preference(self, key, default=None):
        with self.lock:
            return self._data["user_preferences"].get(key, default)
