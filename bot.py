import json
import os
import urllib.request
from datetime import date

START_EUR = 1000
MAX_BUY_EUR = 250
FEE = 0.004
STATE = "state.json"


def http(url, data=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data else None,
        headers={"content-type": "application/json", "user-agent": "demobot"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def closes():
    r = http("https://api.kraken.com/0/public/OHLC?pair=XBTEUR&interval=1440")
    if r["error"]:
        raise SystemExit(f"Kraken-virhe: {r['error']}")
    rows = next(v for k, v in r["result"].items() if k != "last")
    return [float(x[4]) for x in rows[-30:]]


def decide(prices):
    price = prices[-1]
    avg = sum(prices[-20:]) / 20
    if price > avg * 1.01:
        return "BUY", f"hinta on yli 1 % yli keskiarvon ({avg:.0f} €)"
    if price < avg * 0.99:
        return "SELL", f"hinta on yli 1 % alle keskiarvon ({avg:.0f} €)"
    return "HOLD", f"hinta on lähellä keskiarvoa ({avg:.0f} €)"


def main():
    s = {"eur": START_EUR, "btc": 0.0, "start_price": None, "log": []}
    if os.path.exists(STATE):
        with open(STATE) as f:
            s = json.load(f)

    prices = closes()
    price = prices[-1]
    s["start_price"] = s["start_price"] or price
    action, reason = decide(prices)

    if action == "BUY" and s["eur"] >= 1:
        spend = min(MAX_BUY_EUR, s["eur"])
        s["eur"] -= spend
        s["btc"] += spend * (1 - FEE) / price
    elif action == "SELL" and s["btc"] > 0:
        s["eur"] += s["btc"] * price * (1 - FEE)
        s["btc"] = 0.0

    value = s["eur"] + s["btc"] * price
    hold = START_EUR * (1 - FEE) / s["start_price"] * price
    s["log"].append({"date": str(date.today()), "action": action, "price": price, "value": round(value, 2)})
    with open(STATE, "w") as f:
        json.dump(s, f, indent=1)

    print(f"{action}: {reason}")
    print(f"BTC {price:.0f} €")
    print(f"Botti {value:.2f} € | Osta ja pidä {hold:.2f} €")


if __name__ == "__main__":
    main()
