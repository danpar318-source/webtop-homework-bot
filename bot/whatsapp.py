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

    def own_id(self) -> str:
        r = requests.get(self._url(self.api_url, "getWaSettings"), timeout=30)
        r.raise_for_status()
        return r.json().get("wid", "")

    def latest_self_token(self, prefix: str = "WT:", minutes: int = 1440) -> str:
        """Newest message the account owner sent to their own chat that starts with `prefix`."""
        me = self.own_id()
        if not me:
            return ""
        r = requests.get(self._url(self.api_url, "lastOutgoingMessages"), params={"minutes": minutes}, timeout=60)
        r.raise_for_status()
        best_ts, best = 0, ""
        for m in r.json():
            if m.get("chatId") != me:
                continue
            text = (m.get("textMessage") or (m.get("extendedTextMessage") or {}).get("text") or "").strip()
            if text.upper().startswith(prefix.upper()) and int(m.get("timestamp", 0)) >= best_ts:
                best_ts, best = int(m.get("timestamp", 0)), text[len(prefix):].strip()
        if best:
            return best
        # The journal does not always list messages typed into the own "message yourself" chat;
        # fall back to the chat history of that chat.
        # Green API rate-limits the journal methods (HTTP 429): wait and retry.
        for _ in range(4):
            time.sleep(7)
            r = requests.post(self._url(self.api_url, "getChatHistory"), json={"chatId": me, "count": 30}, timeout=60)
            if r.status_code != 429:
                break
        r.raise_for_status()
        for m in r.json():  # newest first
            text = (m.get("textMessage") or m.get("caption") or (m.get("extendedTextMessage") or {}).get("text") or "").strip()
            if text.upper().startswith(prefix.upper()):
                return text[len(prefix):].strip()
        return ""
