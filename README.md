# VK Schedule Bot

A Telegram bot that schedules messages to be sent to VK (VKontakte) at specific times.

## Features

- Schedule messages to be sent to VK at a specific date and time (Europe/Moscow timezone)
- Precise message sending at the 0-second mark of the specified minute
- List all future scheduled messages
- Delete scheduled messages
- Send test messages to verify VK API connectivity
- Admin-only access control
- Persistent storage with JSON

## Requirements

- Python 3.7+
- Telegram Bot Token
- VK API credentials (APP_ID, API_TOKEN)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd vk-schedule
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file from the example:
```bash
cp .env.example .env
```

4. Edit `.env` and fill in your credentials:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_ADMINS=123456789,987654321
APP_ID=your_vk_app_id_here
API_TOKEN=your_vk_api_token_here
TARGET_PEER_ID=your_target_peer_id_here
STATUS_PEER_ID=your_status_peer_id_here
```

### Configuration Variables

- `TELEGRAM_BOT_TOKEN` - Your Telegram bot token from [@BotFather](https://t.me/botfather)
- `TELEGRAM_ADMINS` - Comma-separated list of Telegram user IDs that can use the bot
- `APP_ID` - Your VK application ID
- `API_TOKEN` - Your VK API access token
- `TARGET_PEER_ID` - VK peer ID where scheduled messages will be sent
- `STATUS_PEER_ID` - VK peer ID for test messages

## Usage

1. Start the bot:
```bash
python bot.py
```

2. Open Telegram and find your bot

3. Available commands:

### `/start`
Shows help message with available commands

### `/schedule <DD.MM.YYYY> <HH:MM> <message>`
Schedule a message to be sent at the specified date and time (Europe/Moscow timezone).
Message will be sent precisely at the 0-second mark (e.g., 21:00:00).

Example:
```
/schedule 29.11.2025 21:00 Hello, this is a scheduled message!
```

### `/list`
Shows a numbered list of all future scheduled messages

### `/del <number>`
Delete a scheduled message by its list number

Example:
```
/del 2
```

### `/test [message]`
Send a test message to STATUS_PEER_ID to verify VK API is working

Example:
```
/test This is a test message
```

## Data Storage

Scheduled messages are stored in `schedules.json` in the following format:

```json
[
  {
    "id": 1,
    "datetime": "2025-11-29 21:00:00",
    "message": "Hello, this is a scheduled message!",
    "status": "pending"
  }
]
```

You can manually edit this file if needed. Valid status values are:
- `pending` - Waiting to be sent
- `sent` - Successfully sent
- `failed` - Failed to send

## Architecture

- `bot.py` - Main Telegram bot with command handlers
- `vk_client.py` - VK API client for sending messages
- `schedule_manager.py` - Manages scheduled messages in JSON storage
- `scheduler_service.py` - Background service that checks and sends due messages
- `schedules.json` - Persistent storage (created automatically)

## How It Works

1. User sends a `/schedule` command with date, time, and message (in Europe/Moscow timezone)
2. The bot validates the input and stores it in `schedules.json`
3. A background scheduler service monitors for due messages with dynamic intervals
4. When the scheduled time arrives (at the 0-second mark), the message is sent via VK API
5. The schedule is marked as "sent" or "failed" based on the result

**Timing Precision:**
- The scheduler normally checks every 5 seconds
- When within 15 seconds before any scheduled message, it switches to precision mode (checks every 0.05 seconds)
- Messages are only sent when the current second is ≤1 (at the 0-second mark)
- All times are in Europe/Moscow timezone

## Security

- Only Telegram users listed in `TELEGRAM_ADMINS` can use the bot
- The `.env` file containing credentials is excluded from version control
- API tokens should never be committed to the repository

## Troubleshooting

### Bot doesn't respond
- Verify your `TELEGRAM_BOT_TOKEN` is correct
- Check that your Telegram user ID is in `TELEGRAM_ADMINS`
- Look at the logs for any error messages

### Messages not being sent to VK
- Use `/test` command to verify VK API connectivity
- Check that `APP_ID`, `API_TOKEN`, and `TARGET_PEER_ID` are correct
- Verify your VK access token has the necessary permissions
- Check the logs for VK API error responses

### Schedule not found
- Use `/list` to see the current list and correct numbers
- Remember that completed or deleted schedules won't appear

## License

MIT