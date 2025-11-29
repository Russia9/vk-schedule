import json
import os
from datetime import datetime
from typing import Dict, List

import pytz


class ScheduleManager:
    """Manages scheduled messages stored in JSON file"""

    def __init__(self, filename: str = "schedules.json"):
        self.filename = filename
        self.timezone = pytz.timezone("Europe/Moscow")
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create the JSON file if it doesn't exist"""
        if not os.path.exists(self.filename):
            with open(self.filename, "w") as f:
                json.dump([], f)

    def _load_schedules(self) -> List[Dict]:
        """Load schedules from JSON file"""
        try:
            with open(self.filename, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _save_schedules(self, schedules: List[Dict]):
        """Save schedules to JSON file"""
        with open(self.filename, "w") as f:
            json.dump(schedules, f, indent=2)

    def add_schedule(self, scheduled_time: datetime, message: str) -> int:
        """
        Add a new schedule

        Args:
            scheduled_time: When to send the message
            message: The message text

        Returns:
            The ID of the created schedule
        """
        schedules = self._load_schedules()

        # Generate new ID
        new_id = max([s.get("id", 0) for s in schedules], default=0) + 1

        schedule = {
            "id": new_id,
            "datetime": scheduled_time.strftime("%Y-%m-%d %H:%M:00"),
            "message": message,
            "status": "pending",
        }

        schedules.append(schedule)
        self._save_schedules(schedules)

        return new_id

    def get_future_schedules(self) -> List[Dict]:
        """
        Get all future pending schedules sorted by datetime

        Returns:
            List of pending schedules with datetime in the future
        """
        schedules = self._load_schedules()
        now = datetime.now(self.timezone)

        future_schedules = []
        for s in schedules:
            if s.get("status") == "pending":
                scheduled_dt = self.timezone.localize(
                    datetime.strptime(s["datetime"], "%Y-%m-%d %H:%M:%S")
                )
                if scheduled_dt > now:
                    future_schedules.append(s)

        # Sort by datetime
        future_schedules.sort(
            key=lambda x: datetime.strptime(x["datetime"], "%Y-%m-%d %H:%M:%S")
        )

        return future_schedules

    def get_due_schedules(self) -> List[Dict]:
        """
        Get all schedules that are due to be sent (pending and time has passed)

        Returns:
            List of schedules that should be sent now
        """
        schedules = self._load_schedules()
        now = datetime.now(self.timezone)

        due_schedules = []
        for s in schedules:
            if s.get("status") == "pending":
                scheduled_dt = self.timezone.localize(
                    datetime.strptime(s["datetime"], "%Y-%m-%d %H:%M:%S")
                )
                if scheduled_dt <= now:
                    due_schedules.append(s)

        return due_schedules

    def delete_schedule(self, schedule_id: int) -> bool:
        """
        Delete a schedule by ID

        Args:
            schedule_id: The ID of the schedule to delete

        Returns:
            True if deleted, False if not found
        """
        schedules = self._load_schedules()
        original_length = len(schedules)

        schedules = [s for s in schedules if s.get("id") != schedule_id]

        if len(schedules) < original_length:
            self._save_schedules(schedules)
            return True

        return False

    def mark_as_sent(self, schedule_id: int):
        """Mark a schedule as sent"""
        schedules = self._load_schedules()

        for schedule in schedules:
            if schedule.get("id") == schedule_id:
                schedule["status"] = "sent"
                break

        self._save_schedules(schedules)

    def mark_as_failed(self, schedule_id: int):
        """Mark a schedule as failed"""
        schedules = self._load_schedules()

        for schedule in schedules:
            if schedule.get("id") == schedule_id:
                schedule["status"] = "failed"
                break

        self._save_schedules(schedules)
