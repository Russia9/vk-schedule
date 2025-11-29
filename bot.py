import logging
import os
from datetime import datetime

import pytz
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

from schedule_manager import ScheduleManager
from scheduler_service import SchedulerService
from vk_client import VKClient

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


class VKScheduleBot:
    """Telegram bot for scheduling VK messages"""

    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.admins = self._parse_admins(os.getenv("TELEGRAM_ADMINS", ""))
        self.timezone = pytz.timezone("Europe/Moscow")

        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")

        if not self.admins:
            raise ValueError("TELEGRAM_ADMINS environment variable is required")

        self.schedule_manager = ScheduleManager()
        self.vk_client = VKClient()
        self.scheduler_service = SchedulerService(self.schedule_manager, self.vk_client)

    def _parse_admins(self, admins_str: str) -> set:
        """Parse comma-separated admin IDs into a set of integers"""
        if not admins_str:
            return set()

        try:
            return {int(admin_id.strip()) for admin_id in admins_str.split(",")}
        except ValueError:
            logger.error("Invalid TELEGRAM_ADMINS format")
            return set()

    def _is_admin(self, user_id: int) -> bool:
        """Check if user is an admin"""
        return user_id in self.admins

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        if not self._is_admin(update.effective_user.id):
            await update.message.reply_text("Unauthorized. Access denied.")
            return

        await update.message.reply_text(
            "VK Schedule Bot (Timezone: Europe/Moscow)\n\n"
            "Commands:\n"
            "/schedule <DD.MM.YYYY HH:MM> <message> - Schedule a message\n"
            "/list - Show all future schedules\n"
            "/del <number> - Delete a schedule\n"
            "/test [message] - Send a test message to STATUS_PEER_ID"
        )

    async def schedule_command(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Handle /schedule command"""
        if not self._is_admin(update.effective_user.id):
            await update.message.reply_text("Unauthorized. Access denied.")
            return

        if not context.args or len(context.args) < 3:
            await update.message.reply_text(
                "Usage: /schedule <DD.MM.YYYY> <HH:MM> <message>\n"
                "Example: /schedule 29.11.2025 21:00 Hello, this is a scheduled message\n"
                "Timezone: Europe/Moscow"
            )
            return

        try:
            # Parse date and time in Moscow timezone
            date_str = context.args[0]
            time_str = context.args[1]
            datetime_str = f"{date_str} {time_str}"

            # Parse as naive datetime first
            naive_time = datetime.strptime(datetime_str, "%d.%m.%Y %H:%M")
            # Localize to Moscow timezone
            scheduled_time = self.timezone.localize(naive_time)

            # Check if the time is in the future
            if scheduled_time <= datetime.now(self.timezone):
                await update.message.reply_text(
                    "Error: Scheduled time must be in the future"
                )
                return

            # Get the message (everything after date and time)
            message = " ".join(context.args[2:])

            if not message:
                await update.message.reply_text("Error: Message cannot be empty")
                return

            # Add schedule
            schedule_id = self.schedule_manager.add_schedule(scheduled_time, message)

            await update.message.reply_text(
                f"✓ Scheduled message #{schedule_id}\n"
                f"Time: {scheduled_time.strftime('%d.%m.%Y %H:%M')} (Moscow time)\n"
                f"Message: {message}"
            )

        except ValueError as e:
            await update.message.reply_text(
                "Error: Invalid date/time format. Use DD.MM.YYYY HH:MM\n"
                "Example: 29.11.2025 21:00\n"
                "Timezone: Europe/Moscow"
            )
            logger.error(f"Date parsing error: {e}")

    async def list_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /list command"""
        if not self._is_admin(update.effective_user.id):
            await update.message.reply_text("Unauthorized. Access denied.")
            return

        future_schedules = self.schedule_manager.get_future_schedules()

        if not future_schedules:
            await update.message.reply_text("No scheduled messages")
            return

        response = "Scheduled messages (Moscow time):\n\n"

        for idx, schedule in enumerate(future_schedules, start=1):
            scheduled_time = schedule["datetime"]
            message = schedule["message"]
            schedule_id = schedule["id"]

            # Truncate long messages
            if len(message) > 50:
                message = message[:50] + "..."

            response += f"{idx}. [{schedule_id}] {scheduled_time}\n   {message}\n\n"

        await update.message.reply_text(response)

    async def delete_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /del command"""
        if not self._is_admin(update.effective_user.id):
            await update.message.reply_text("Unauthorized. Access denied.")
            return

        if not context.args or len(context.args) != 1:
            await update.message.reply_text("Usage: /del <number>\nExample: /del 2")
            return

        try:
            list_number = int(context.args[0])

            if list_number < 1:
                await update.message.reply_text("Error: Number must be positive")
                return

            # Get future schedules to find the ID at the given position
            future_schedules = self.schedule_manager.get_future_schedules()

            if list_number > len(future_schedules):
                await update.message.reply_text(
                    f"Error: Invalid number. There are only {len(future_schedules)} schedules"
                )
                return

            # Get the schedule ID (list is 1-indexed for user, 0-indexed in Python)
            schedule_to_delete = future_schedules[list_number - 1]
            schedule_id = schedule_to_delete["id"]

            # Delete the schedule
            if self.schedule_manager.delete_schedule(schedule_id):
                await update.message.reply_text(
                    f"✓ Deleted schedule #{schedule_id}\n"
                    f"Time: {schedule_to_delete['datetime']}\n"
                    f"Message: {schedule_to_delete['message'][:50]}..."
                )
            else:
                await update.message.reply_text("Error: Failed to delete schedule")

        except ValueError:
            await update.message.reply_text("Error: Invalid number format")

    async def test_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /test command to send a test message to STATUS_PEER_ID"""
        if not self._is_admin(update.effective_user.id):
            await update.message.reply_text("Unauthorized. Access denied.")
            return

        # Get custom message or use default
        if context.args:
            test_message = " ".join(context.args)
        else:
            test_message = "Test message from VK Schedule Bot"

        await update.message.reply_text("Sending test message...")

        try:
            response = self.vk_client.send_test_message(test_message)

            if "error" in response:
                await update.message.reply_text(
                    f"✗ Failed to send test message\nError: {response['error']}"
                )
            else:
                await update.message.reply_text(
                    f"✓ Test message sent successfully\nMessage: {test_message}"
                )

        except Exception as e:
            await update.message.reply_text(f"✗ Exception occurred: {str(e)}")
            logger.error(f"Test message error: {e}", exc_info=True)

    def run(self):
        """Start the bot and scheduler service"""
        # Start the scheduler service
        self.scheduler_service.start()

        # Create the Application
        application = Application.builder().token(self.token).build()

        # Add command handlers
        application.add_handler(CommandHandler("start", self.start_command))
        application.add_handler(CommandHandler("schedule", self.schedule_command))
        application.add_handler(CommandHandler("list", self.list_command))
        application.add_handler(CommandHandler("del", self.delete_command))
        application.add_handler(CommandHandler("test", self.test_command))

        # Start the bot
        logger.info("Starting VK Schedule Bot...")
        application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    try:
        bot = VKScheduleBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
