import json
import os

ALERTS_FILE = "alerts.json"

# --- загрузка при старте ---
if os.path.exists(ALERTS_FILE):
    with open(ALERTS_FILE, "r", encoding="utf-8") as f:
        alerts_db = json.load(f)
else:
    alerts_db = {}

# --- функция для сохранения ---
def save_alerts():
    with open(ALERTS_FILE, "w", encoding="utf-8") as f:
        json.dump(alerts_db, f, ensure_ascii=False, indent=2)
