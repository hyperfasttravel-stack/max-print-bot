import json
import ssl
import urllib.request
from max_print_bot.config import load_config

CFG = load_config()
TOKEN = CFG["max"]["token"]
URL = "https://d5d2bduv2mnaije9ob2m.pzzsjmlr.apigw.yandexcloud.net/webhook"  # замени на URL шлюза

ctx = ssl._create_unverified_context()
req = urllib.request.Request(
    "https://platform-api2.max.ru/subscriptions",
    data=json.dumps({"url": URL, "update_types": ["message_created"]}).encode("utf-8"),
    headers={"Authorization": TOKEN, "Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
    print(resp.status, resp.read().decode("utf-8", errors="ignore"))