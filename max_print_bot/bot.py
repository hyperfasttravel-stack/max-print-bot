import requests

class MaxBot:
    def __init__(self, cfg: dict):
        self.token = cfg["bot"]["token"]
        self.base = cfg["bot"]["api_base"].rstrip("/")

    def _headers(self):
        return {"Authorization": self.token}

    def send_message(self, chat_id: str, text: str) -> None:
        r = requests.post(
            f"{self.base}/messages",
            headers=self._headers(),
            json={"chat_id": chat_id, "text": text},
            timeout=15,
        )
        r.raise_for_status()

    def download_attachment(self, url: str, dest: Path) -> Path:
        r = requests.get(url, headers=self._headers(), timeout=30)
        r.raise_for_status()
        dest.write_bytes(r.content)
        return dest