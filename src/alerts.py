import threading
import time
from container_manager import list_containers
from metrics_fetcher import get_container_stats

# Thresholds for alerts
CPU_THRESHOLD = 80.0     # percent
MEM_THRESHOLD = 75.0     # percent

class AlertManager:
    def __init__(self, alert_callback, check_interval=5):
        """
        alert_callback: function(alert_message) to send alerts to GUI or other systems
        check_interval: seconds between checks
        """
        self.alert_callback = alert_callback
        self.check_interval = check_interval
        self.running = False
        self.thread = None
        self.alerted_containers = set()

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self.monitor_loop, daemon=True)
            self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()

    def monitor_loop(self):
        while self.running:
            containers = list_containers()
            for container in containers:
                container_id = container.id
                try:
                    stats = get_container_stats(container_id)
                    if "error" in stats:
                        continue
                    cpu = stats.get("cpu_percent", 0)
                    mem = stats.get("mem_percent", 0)
                    status = container.status

                    alert_messages = []

                    if cpu >= CPU_THRESHOLD:
                        alert_messages.append(f"High CPU usage: {cpu}%")
                    if mem >= MEM_THRESHOLD:
                        alert_messages.append(f"High Memory usage: {mem}%")
                    if status != "running":
                        alert_messages.append(f"Container status: {status}")

                    if alert_messages:
                        alert_text = f"Alert for container {container.name[:12]} ({container.short_id}): " + "; ".join(alert_messages)
                        # Avoid repeated alerts flooding
                        if container_id not in self.alerted_containers:
                            self.alert_callback(alert_text)
                            self.alerted_containers.add(container_id)
                    else:
                        # Clear alert state if container returned to normal
                        if container_id in self.alerted_containers:
                            self.alerted_containers.remove(container_id)

                except Exception:
                    continue

            time.sleep(self.check_interval)
