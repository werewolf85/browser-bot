"""
Telegram notifications for bot actions.
"""

import os
import httpx
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

from .logger import get_logger

logger = get_logger(__name__)


class TelegramNotifier:
    def __init__(self, token: Optional[str] = None, chat_id: Optional[str] = None):
        self.token = token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = chat_id or os.getenv('TELEGRAM_CHAT_ID')
        self.base_url = f"https://api.telegram.org/bot{self.token}" if self.token else None

    def is_configured(self) -> bool:
        return bool(self.token and self.chat_id)

    def send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        """Send text message to Telegram chat."""
        if not self.is_configured():
            logger.warning("Telegram notifier not configured (missing token/chat_id)")
            return False

        url = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": True,
        }

        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(url, data=payload)
                resp.raise_for_status()
                logger.info(f"Telegram message sent: {text[:50]}...")
                return True
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False

    def send_photo(self, photo_path: str, caption: Optional[str] = None) -> bool:
        """Send photo to Telegram chat."""
        if not self.is_configured():
            return False

        url = f"{self.base_url}/sendPhoto"
        try:
            with httpx.Client(timeout=30.0) as client:
                with open(photo_path, 'rb') as f:
                    files = {"photo": f}
                    data = {"chat_id": self.chat_id, "caption": caption or ""}
                    resp = client.post(url, files=files, data=data)
                    resp.raise_for_status()
                    logger.info(f"Telegram photo sent: {photo_path}")
                    return True
        except Exception as e:
            logger.error(f"Failed to send Telegram photo: {e}")
            return False


# Global notifier instance
notifier = TelegramNotifier()

def send_notification(text: str) -> bool:
    """Convenience function to send Telegram notification."""
    return notifier.send_message(text)
