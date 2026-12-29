import json
import os
import urllib.parse
import urllib.request

STATE = "salkku.json"
HELP = "Komennot:\nosta NOKIA.HE 100\nmyy NOKIA.HE\nsalkku"


def get(url, data=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data else None,
        headers={"content-type": "application/json", "user-agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def quote(symbol):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(symbol)
    meta = get(url)["chart"]["result"][0]["meta"]
    return meta["regularMarketPrice"], meta["currency"]


def price_eur(symbol):
    price, cur = quote(symbol)
    if cur == "GBp":
        price, cur = price / 100, "GBP"
    if cur != "EUR":
        price *= quote(f"{cur}EUR=X")[0]
    return price


def handle(text, s):
    p = text.split()
    cmd = p[0].lower() if p else ""
    if cmd == "osta" and len(p) == 3:
        sym, amount = p[1].upper(), float(p[2].replace(",", "."))
        if not 0 < amount <= s["eur"]:
            return f"Summa ei käy. Käteistä on {s['eur']:.2f} €."
        price = price_eur(sym)
        s["eur"] -= amount
        s["shares"][sym] = s["shares"].get(sym, 0) + amount / price
        return f"Ostettu {sym} {amount:.2f} € (hinta {price:.2f} €)."
    if cmd == "myy" and len(p) == 2:
        sym = p[1].upper()
        if sym not in s["shares"]:
            return f"Sinulla ei ole osaketta {sym}."
        value = s["shares"][sym] * price_eur(sym)
        del s["shares"][sym]
        s["eur"] += value
        return f"Myyty {sym}, sait {value:.2f} €."
    if cmd == "salkku":
        total, lines = s["eur"], [f"Käteinen {s['eur']:.2f} €"]
        for sym, n in s["shares"].items():
            value = n * price_eur(sym)
            total += value
            lines.append(f"{sym} {value:.2f} €")
        lines.append(f"Yhteensä {total:.2f} € (alussa 1000 €)")
        return "\n".join(lines)
    return HELP


def main():
    s = {"eur": 1000.0, "shares": {}, "offset": 0}
    if os.path.exists(STATE):
        with open(STATE) as f:
            s = json.load(f)
    api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}"
    chat = os.environ["TELEGRAM_CHAT_ID"].strip()
    for u in get(f"{api}/getUpdates?offset={s['offset']}")["result"]:
        s["offset"] = u["update_id"] + 1
        msg = u.get("message", {})
        if str(msg.get("chat", {}).get("id")) != chat:
            continue  # vain sinun viestisi
        try:
            reply = handle(msg.get("text", ""), s)
        except Exception as e:
            reply = f"Ei onnistunut, tarkista tunnus. ({e})"
        get(f"{api}/sendMessage", {"chat_id": chat, "text": reply})
    with open(STATE, "w") as f:
        json.dump(s, f, indent=1)


if __name__ == "__main__":
    main()
