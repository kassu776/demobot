import io
import json
import os
import urllib.request
import zipfile
from datetime import date, timedelta

import bot

perus = bot.handle


def lataa(url):
    agent = f"demobot {os.getenv('SEC_EMAIL', '')}" if "sec.gov" in url else "Mozilla/5.0"
    req = urllib.request.Request(url, headers={"user-agent": agent})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def hinnat(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1mo&interval=1d"
    q = json.loads(lataa(url))["chart"]["result"][0]["indicators"]["quote"][0]
    return [round(x, 2) for x in q["close"] if x is not None]


def finra(sym):
    """Lyhyeksimyynnin osuus 5 viime pörssipäivältä."""
    rivit = []
    for i in range(12):
        d = date.today() - timedelta(days=i)
        if d.weekday() > 4:
            continue
        try:
            txt = lataa(f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d:%Y%m%d}.txt").decode()
        except Exception:
            continue
        for rivi in txt.splitlines():
            o = rivi.split("|")
            if len(o) > 4 and o[1] == sym:
                rivit.append(f"{d}: {100 * float(o[2]) / float(o[4]):.1f} %")
        if len(rivit) == 5:
            break
    return rivit[::-1]


def ftd(sym):
    """Toimittamatta jääneet osakkeet uusimmasta julkaistusta SEC-tiedostosta."""
    if not os.getenv("SEC_EMAIL"):
        return "SEC_EMAIL puuttuu"
    kk = date.today().replace(day=1)
    for _ in range(4):
        for puoli in "ba":
            nimi = f"cnsfails{kk:%Y%m}{puoli}.zip"
            try:
                raaka = lataa(f"https://www.sec.gov/files/data/fails-deliver-data/{nimi}")
                z = zipfile.ZipFile(io.BytesIO(raaka))
            except Exception:
                continue
            rivit = []
            for rivi in z.read(z.namelist()[0]).decode("latin-1").splitlines():
                o = rivi.split("|")
                if len(o) > 3 and o[2] == sym:
                    rivit.append(f"{o[0]}: {o[3]} kpl")
            return {"tiedosto": nimi, "rivit": rivit[-7:]}
        kk = (kk - timedelta(days=1)).replace(day=1)
    return "ei saatavilla"


def yrita(f, sym):
    try:
        return f(sym) or "ei tietoja"
    except Exception as e:
        return f"haku epäonnistui ({e})"


def raportti(sym):
    data = {
        "osake": sym,
        "paivahinnat_usd_1kk": yrita(hinnat, sym),
        "finra_lyhyeksimyynnin_osuus": yrita(finra, sym),
        "sec_fails_to_deliver": yrita(ftd, sym),
    }
    avain = os.getenv("ANTHROPIC_API_KEY")
    if not avain:
        return json.dumps(data, ensure_ascii=False, indent=1)[:4000]
    ohje = (
        "Kirjoita suomeksi lyhyt raportti aloittelijalle pelkkänä tekstinä, enintään 12 riviä: "
        "YHTEENVETO, HINTA, SHORTTAUS, FTD, MITÄ SEURATA. Käytä vain annettua dataa ja sano, "
        "jos jotain puuttuu. FINRAn päivävolyymin osuus ei ole avoin shorttimäärä. Kerro FTD-datan päivämäärä. "
        "Data: " + json.dumps(data, ensure_ascii=False)
    )
    body = {
        "model": "claude-sonnet-5-6",
        "max_tokens": 4000,
        "output_config": {"effort": "low"},
        "messages": [{"role": "user", "content": ohje}],
    }
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json", "x-api-key": avain, "anthropic-version": "2023-06-01"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        vastaus = json.load(r)
    return "".join(b["text"] for b in vastaus["content"] if b["type"] == "text")[:4000]


def handle(text, s):
    p = text.split()
    if len(p) == 2 and p[0].lower() == "raportti":
        return raportti(p[1].upper())
    return perus(text, s)


bot.handle = handle

if __name__ == "__main__":
    bot.main()
