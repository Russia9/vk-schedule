import os
from typing import Optional

import requests


class VKClient:
    """Client for sending messages via VK API"""

    def __init__(self):
        self.app_id = os.getenv("APP_ID")
        self.api_token = os.getenv("API_TOKEN")
        self.target_peer_id = os.getenv("TARGET_PEER_ID")
        self.status_peer_id = os.getenv("STATUS_PEER_ID")
        self.api_url = "https://api.vk.com/method/messages.send"
        self.api_version = "5.267"

        if not all(
            [self.app_id, self.api_token, self.target_peer_id, self.status_peer_id]
        ):
            raise ValueError("Missing required VK environment variables")

    def send_message(self, message: str, peer_id: Optional[str] = None) -> dict:
        """
        Send a message to VK

        Args:
            message: The message text to send
            peer_id: Target peer ID (defaults to TARGET_PEER_ID)

        Returns:
            Response from VK API
        """
        if peer_id is None:
            peer_id = self.target_peer_id

        url = f"{self.api_url}?v={self.api_version}&client_id={self.app_id}"

        data = {
            "peer_id": peer_id,
            "random_id": 0,
            "message": message,
            "entrypoint": "create_conversation",
            "group_id": 0,
            "from": "reforged",
            "access_token": self.api_token,
        }

        try:
            response = requests.post(url, data=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}

    def send_test_message(
        self, message: str = "Test message from VK Schedule Bot"
    ) -> dict:
        """
        Send a test message to STATUS_PEER_ID

        Args:
            message: The test message text

        Returns:
            Response from VK API
        """
        return self.send_message(message, peer_id=self.status_peer_id)

    def send_scheduled_message(self, message: str) -> dict:
        """
        Send a scheduled message to TARGET_PEER_ID

        Args:
            message: The message text

        Returns:
            Response from VK API
        """
        return self.send_message(message, peer_id=self.target_peer_id)
