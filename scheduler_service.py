import logging
import threading
import time
from datetime import datetime, timedelta

import pytz

from schedule_manager import ScheduleManager
from vk_client import VKClient

logger = logging.getLogger(__name__)


class SchedulerService:
    """Background service that checks and sends scheduled messages"""

    def __init__(
        self,
        schedule_manager: ScheduleManager,
        vk_client: VKClient,
        normal_interval: float = 5.0,
        precision_interval: float = 0.05,
    ):
        """
        Initialize the scheduler service

        Args:
            schedule_manager: ScheduleManager instance
            vk_client: VKClient instance
            normal_interval: Seconds between checks normally (default 5s)
            precision_interval: Seconds between checks in precision mode (default 0.05s)
        """
        self.schedule_manager = schedule_manager
        self.vk_client = vk_client
        self.normal_interval = normal_interval
        self.precision_interval = precision_interval
        self.timezone = pytz.timezone("Europe/Moscow")
        self._running = False
        self._thread = None
        self._sent_schedules = set()  # Track recently sent to avoid duplicates

    def start(self):
        """Start the scheduler service in a background thread"""
        if self._running:
            logger.warning("Scheduler service is already running")
            return

        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("Scheduler service started")

    def stop(self):
        """Stop the scheduler service"""
        self._running = False
        if self._thread:
            self._thread.join()
        logger.info("Scheduler service stopped")

    def _run(self):
        """Main loop that checks for due schedules"""
        while self._running:
            try:
                self._check_and_send_due_messages()
            except Exception as e:
                logger.error(f"Error in scheduler service: {e}", exc_info=True)

            # Dynamic interval based on proximity to scheduled messages
            interval = self._get_dynamic_interval()
            time.sleep(interval)

    def _get_dynamic_interval(self) -> float:
        """
        Get dynamic check interval based on proximity to next scheduled message

        Returns 0.05s if within 15 seconds before any schedule, otherwise 5s
        """
        future_schedules = self.schedule_manager.get_future_schedules()

        if not future_schedules:
            return self.normal_interval

        now = datetime.now(self.timezone)

        # Check if any schedule is within the next 15 seconds
        for schedule in future_schedules:
            scheduled_dt = self.timezone.localize(
                datetime.strptime(schedule["datetime"], "%Y-%m-%d %H:%M:%S")
            )
            time_until = (scheduled_dt - now).total_seconds()

            # If within 15 seconds before the schedule, use precision mode
            if 0 < time_until <= 15:
                return self.precision_interval

        return self.normal_interval

    def _check_and_send_due_messages(self):
        """Check for due messages and send them at precise 0-second mark"""
        current_time = datetime.now()
        current_second = current_time.second

        # Only send messages when we're at the 0-second mark (with small tolerance)
        if current_second > 1:
            return

        due_schedules = self.schedule_manager.get_due_schedules()

        for schedule in due_schedules:
            schedule_id = schedule["id"]

            # Skip if already sent in this run
            if schedule_id in self._sent_schedules:
                continue

            message = schedule["message"]
            scheduled_time = schedule["datetime"]

            logger.info(
                f"Sending scheduled message ID {schedule_id} (scheduled for {scheduled_time}) at {current_time.strftime('%H:%M:%S')}"
            )

            try:
                response = self.vk_client.send_scheduled_message(message)

                if "error" in response:
                    logger.error(
                        f"Failed to send scheduled message ID {schedule_id}: {response['error']}"
                    )
                    self.schedule_manager.mark_as_failed(schedule_id)
                else:
                    logger.info(f"Successfully sent scheduled message ID {schedule_id}")
                    self.schedule_manager.mark_as_sent(schedule_id)
                    self._sent_schedules.add(schedule_id)

            except Exception as e:
                logger.error(
                    f"Exception while sending scheduled message ID {schedule_id}: {e}",
                    exc_info=True,
                )
                self.schedule_manager.mark_as_failed(schedule_id)

        # Clean up old sent schedules periodically
        if len(self._sent_schedules) > 1000:
            self._sent_schedules.clear()
