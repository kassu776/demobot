
import hmac
import json
import os
import threading

from flask import Flask, abort, jsonify, request

import bot
import ajastin

app = Flask(__name__)
lock = threading.Lock()


def load_state():
    if os.path.exists(bot.STATE):
        with open(bot.STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"eur": 1000.0, "shares": {}, "offset": 0}


def save_state(state):
    with open(bot.STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(bot.STATE + ".tmp", bot.STATE)


def send_message(chat_id, message):
    api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage"
    bot.get(api, {"chat_id": chat_id, "text": str(message)[:4000]})


@app.get("/")
def health():
    return "demobot toimii", 200


@app.post("/telegram")
def telegram_webhook():
    secret = os.environ.get("WEBHOOK_SECRET", "")
    supplied = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not secret or not hmac.compare_digest(secret, supplied):
        abort(403)

    update = request.get_json(silent=True) or {}
    message = update.get("message") or {}
    chat_id = str(message.get("chat", {}).get("id", ""))

    if chat_id != os.environ["TELEGRAM_CHAT_ID"].strip():
        return jsonify({"ok": True})

    text = message.get("text")
    if not text:
        return jsonify({"ok": True})

    try:
        with lock:
            state = load_state()
            reply = ajastin.handle(text, state)
            save_state(state)

        send_message(chat_id, reply)

    except Exception:
        app.logger.exception("Viestin käsittely epäonnistui")
        send_message(chat_id, "Tapahtui virhe. Yritä uudelleen.")

    return jsonify({"ok": True})


def register_webhook():
    token = os.environ.get("TELEGRAM_TOKEN")
    base_url = os.environ.get("RENDER_EXTERNAL_URL")
    secret = os.environ.get("WEBHOOK_SECRET")

    if not token or not base_url or not secret:
        app.logger.warning("Webhookin asetukset puuttuvat.")
        return

    url = base_url.rstrip("/") + "/telegram"

    bot.get(
        f"https://api.telegram.org/bot{token}/setWebhook",
        {
            "url": url,
            "secret_token": secret,
            "drop_pending_updates": False
        }
    )


register_webhook()
