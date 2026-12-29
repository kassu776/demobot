import json
import os
import time

import bot
import signaalit

perus = bot.handle


def handle(text, s):
    komento = text.strip().lower()
    if komento == "nopea":
        s["vali"], s["viimeksi"] = 5, 0
        return "Nopea tila: signaalit noin 5 min välein. Lopeta kirjoittamalla hidas."
    if komento == "hidas":
        s["vali"], s["viimeksi"] = 120, time.time()
        return "Hidas tila: signaalit noin 2 h välein."
    return perus(text, s)


def ajasta():
    with open(bot.STATE) as f:
        s = json.load(f)
    # 150 s pelivara, koska GitHubin ajastus heittää
    if time.time() - s.get("viimeksi", 0) < s.get("vali", 120) * 60 - 150:
        return
    bot.get(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/sendMessage",
            {"chat_id": os.environ["TELEGRAM_CHAT_ID"].strip(), "text": signaalit.signaalit()})
    s["viimeksi"] = time.time()
    with open(bot.STATE, "w") as f:
        json.dump(s, f, indent=1)


bot.handle = handle
bot.HELP += "\nnopea\nhidas"

if __name__ == "__main__":
    bot.main()
    ajasta()
