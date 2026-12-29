
import json
import os
import time

import bot
import raportti
import signaalit

perus = bot.handle


def handle(text, s):
    komento = text.strip().lower()

    if komento == "nopea":
        s["vali"], s["viimeksi"] = 5, 0
        return "Nopea tila: signaalit noin 5 min välein."

    if komento == "hidas":
        s["vali"], s["viimeksi"] = 120, time.time()
        return "Hidas tila: signaalit noin 2 h välein."

    if komento == "signaalit":
        return signaalit.signaalit()

    return perus(text, s)


def ajasta():
    if not os.path.exists(bot.STATE):
        return

    with open(bot.STATE) as f:
        s = json.load(f)

    vali = s.get("vali", 120)
    viimeksi = s.get("viimeksi", 0)

    if time.time() - viimeksi < vali * 60 - 150:
        return

    viesti = signaalit.signaalit()

    bot.get(
        f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
        {
            "chat_id": os.environ["TELEGRAM_CHAT_ID"].strip(),
            "text": viesti
        }
    )

    s["viimeksi"] = time.time()

    with open(bot.STATE, "w") as f:
        json.dump(s, f, indent=1)


bot.handle = handle
bot.HELP += "\nnopea\nhidas\nsignaalit\nraportti TSLA"


if __name__ == "__main__":
    bot.main()
    ajasta()
