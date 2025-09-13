import threading
import time
from container_manager import list_containers
from metrics_fetcher import get_container_stats

CPU_THRESHOLD = 80.0
MEM_THRESHOLD = 75.0

class AlertManager:
    def __init__(self, alert_callback, check_interval=5):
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
            for container in list_containers():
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
                        if container_id not in self.alerted_containers:
                            self.alert_callback(alert_text)
                            self.alerted_containers.add(container_id)
                    else:
                        if container_id in self.alerted_containers:
                            self.alerted_containers.remove(container_id)
                except Exception as e:
                    self.alert_callback(f"Error fetching stats for container {container.name}: {str(e)}")
            time.sleep(self.check_interval)
