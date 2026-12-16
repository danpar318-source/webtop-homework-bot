"""Sending through Green API (https://green-api.com)."""
import logging
import os
import time

import requests

log = logging.getLogger(__name__)


class GreenApi:
    def __init__(self):
        self.instance = os.environ["GREEN_API_INSTANCE"].strip()
        self.token = os.environ["GREEN_API_TOKEN"].strip()
        self.api_url = os.environ.get("GREEN_API_URL", "https://api.green-api.com").rstrip("/")
        self.media_url = os.environ.get("GREEN_API_MEDIA_URL", "https://media.green-api.com").rstrip("/")

    def _url(self, base: str, method: str) -> str:
        return f"{base}/waInstance{self.instance}/{method}/{self.token}"

    def state(self) -> str:
        r = requests.get(self._url(self.api_url, "getStateInstance"), timeout=30)
        r.raise_for_status()
        return r.json().get("stateInstance", "?")

    def send_text(self, chat_id: str, text: str) -> None:
        r = requests.post(self._url(self.api_url, "sendMessage"),
                          json={"chatId": chat_id, "message": text}, timeout=60)
        r.raise_for_status()
        log.info("text sent: %s", r.json().get("idMessage"))
        time.sleep(2)

    def send_file(self, chat_id: str, data: bytes, file_name: str, caption: str = "") -> None:
        r = requests.post(
            self._url(self.media_url, "sendFileByUpload"),
            data={"chatId": chat_id, "fileName": file_name, "caption": caption[:1000]},
            files={"file": (file_name, data)},
            timeout=180,
        )
        r.raise_for_status()
        log.info("file sent: %s (%s)", file_name, r.json().get("idMessage"))
        time.sleep(2)

    def groups(self) -> list:
        r = requests.get(self._url(self.api_url, "getContacts"), params={"group": "true"}, timeout=60)
        r.raise_for_status()
        return [c for c in r.json() if str(c.get("id", "")).endswith("@g.us")]
