
import json
import math
import urllib.request
import urllib.parse

TICKERS = [
    "TSLA", "NVDA", "AMD", "PLTR", "COIN",
    "MSTR", "HOOD", "SOFI", "MARA", "RIOT",
    "RIVN", "GME", "SMCI", "ARM", "IONQ",
    "AAPL", "MSFT", "META", "AMZN", "CVNA"
]


def hae_data(symbol):
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + urllib.parse.quote(symbol)
        + "?range=3mo&interval=1d"
    )

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)

    result = data["chart"]["result"]
    if not result:
        raise ValueError("Ei hintatietoja")

    q = result[0]["indicators"]["quote"][0]

    rows = []
    for i in range(len(q["close"])):
        close = q["close"][i]
        volume = q["volume"][i]
        high = q["high"][i]
        low = q["low"][i]

        if close is not None and volume is not None:
            rows.append({
                "close": float(close),
                "volume": float(volume),
                "high": float(high) if high is not None else float(close),
                "low": float(low) if low is not None else float(close)
            })

    if len(rows) < 55:
        raise ValueError("Liian vähän hintahistoriaa")

    return rows


def ema(values, period):
    multiplier = 2 / (period + 1)
    result = values[0]

    for value in values[1:]:
        result = (value * multiplier) + (result * (1 - multiplier))

    return result


def rsi(values, period=14):
    changes = [
        values[i] - values[i - 1]
        for i in range(1, len(values))
    ]

    gains = [max(x, 0) for x in changes[-period:]]
    losses = [max(-x, 0) for x in changes[-period:]]

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    if avg_loss == 0:
        return 100 if avg_gain > 0 else 50

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analysoi(symbol):
    data = hae_data(symbol)

    closes = [x["close"] for x in data]
    volumes = [x["volume"] for x in data]

    price = closes[-1]
    ema20 = ema(closes[-50:], 20)
    ema50 = ema(closes[-50:], 50)
    strength = rsi(closes)

    avg_volume = sum(volumes[-21:-1]) / 20
    relative_volume = (
        volumes[-1] / avg_volume if avg_volume > 0 else 0
    )

    long_score = 0
    short_score = 0

    # Trend
    if price > ema20:
        long_score += 15
    else:
        short_score += 15

    if ema20 > ema50:
        long_score += 20
    else:
        short_score += 20

    # RSI
    if 50 <= strength <= 70:
        long_score += 20
    elif strength < 35:
        long_score += 8

    if 30 <= strength <= 50:
        short_score += 20
    elif strength > 70:
        short_score += 8

    # Volume
    if relative_volume >= 1.5:
        if price > ema20:
            long_score += 20
        else:
            short_score += 20
    elif relative_volume >= 1.1:
        if price > ema20:
            long_score += 10
        else:
            short_score += 10

    # Price momentum
    change = (
        (closes[-1] / closes[-6] - 1) * 100
        if closes[-6] else 0
    )

    if change > 3:
        long_score += 20
    elif change < -3:
        short_score += 20

    # Recent highs and lows
    recent_high = max(x["high"] for x in data[-21:-1])
    recent_low = min(x["low"] for x in data[-21:-1])

    if price > recent_high:
        long_score += 25

    if price < recent_low:
        short_score += 25

    direction = "LONG" if long_score >= short_score else "SHORT"
    score = max(long_score, short_score)

    if score < 60:
        return None

    # ATR-tyyppinen 14 päivän vaihtelun arvio
    ranges = [
        data[i]["high"] - data[i]["low"]
        for i in range(-14, 0)
    ]
    atr = sum(ranges) / len(ranges)

    if direction == "LONG":
        stop = price - atr * 1.5
        target1 = price + atr * 2
        target2 = price + atr * 3
    else:
        stop = price + atr * 1.5
        target1 = price - atr * 2
        target2 = price - atr * 3

    return {
        "symbol": symbol,
        "direction": direction,
        "score": score,
        "price": price,
        "rsi": strength,
        "volume": relative_volume,
        "change": change,
        "stop": stop,
        "target1": target1,
        "target2": target2
    }


def signaalit():
    found = []

    for symbol in TICKERS:
        try:
            result = analysoi(symbol)
            if result:
                found.append(result)
        except Exception:
            continue

    found.sort(key=lambda x: x["score"], reverse=True)

    if not found:
        return (
            "SIGNAALEJA EI LÖYTYNYT\n\n"
            "Yksikään seurattava osake ei ylittänyt "
            "60 pisteen rajaa."
        )

    lines = ["OSAKESIGNAALIT", "Päivädataan perustuva analyysi", ""]

    for item in found[:8]:
        lines.extend([
            f"{item['symbol']} – {item['direction']}",
            f"Pisteet: {item['score']}/100",
            f"Hinta: {item['price']:.2f} USD",
            f"RSI: {item['rsi']:.1f}",
            f"Volyymi: {item['volume']:.2f}x normaalista",
            f"Muutos 5 päivässä: {item['change']:.1f} %",
            f"Stop-taso: {item['stop']:.2f} USD",
            f"Tavoite 1: {item['target1']:.2f} USD",
            f"Tavoite 2: {item['target2']:.2f} USD",
            ""
        ])

    lines.append(
        "Huom: Signaalit ovat teknisiä havaintoja, "
        "eivät varmoja osto- tai myyntisuosituksia."
    )

    return "\n".join(lines)
