import schedule
import time
from threading import Thread
from container_manager import start_container, stop_container
import logging

logging.basicConfig(level=logging.INFO)

class SchedulerManager:
    def __init__(self):
        self.jobs = {}
        self.running = False
        self.thread = None

    def add_job(self, container_id: str, action: str, schedule_time: str, job_id: str):
        """
        Add a scheduled job.

        container_id: ID or name of the container.
        action: 'start' or 'stop'.
        schedule_time: time string in 'HH:MM' 24-hour format.
        job_id: unique identifier for the scheduled job.
        """
        if job_id in self.jobs:
            self.remove_job(job_id)

        def job_action():
            logging.info(f"Executing scheduled job {job_id}: {action} container {container_id}")
            if action == "start":
                msg = start_container(container_id)
            elif action == "stop":
                msg = stop_container(container_id)
            else:
                msg = f"Unknown action {action}"
            logging.info(f"Job {job_id} result: {msg}")

        job = schedule.every().day.at(schedule_time).do(job_action)
        self.jobs[job_id] = job

    def remove_job(self, job_id: str):
        job = self.jobs.pop(job_id, None)
        if job:
            schedule.cancel_job(job)

    def start(self):
        if not self.running:
            self.running = True
            self.thread = Thread(target=self.run_pending, daemon=True)
            self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()

    def run_pending(self):
        while self.running:
            schedule.run_pending()
            time.sleep(1)
