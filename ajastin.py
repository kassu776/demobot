
import json
import os
import time

import bot
import raportti
import signaalit
import tekoaly

perus = bot.handle


def keskustele(teksti):
    t = " ".join(teksti.lower().strip().split())
    osakkeet = ", ".join(signaalit.TICKERS)

    if any(x in t for x in [
        "mitä osakkeita seuraat",
        "mitä osakkeita tarkkailet",
        "mitä seuraat",
        "mitä tarkkailet",
        "seurantalista",
        "watchlist",
        "osakelista"
    ]):
        return (
            "Seuraan tällä hetkellä näitä osakkeita:\n\n"
            + osakkeet
            + "\n\nEtsin niistä teknisiä LONG- ja SHORT-mahdollisuuksia "
            "päivätason hintatiedoista.\n\n"
            "Kirjoita signaalit, niin näytän tämänhetkiset havainnot."
        )

    if any(x in t for x in [
        "miksi seuraat",
        "miksi nämä osakkeet",
        "miksi juuri nämä"
    ]):
        return (
            "Seurantalistalla on paljon liikkuvia yhdysvaltalaisia osakkeita "
            "eri aloilta. Mukana on esimerkiksi teknologiaa, sähköautoja "
            "ja kryptomarkkinoihin liittyviä yhtiöitä.\n\n"
            "Lista on harjoittelua varten. Se ei ole todistettu "
            "voittava treidausstrategia."
        )

    if any(x in t for x in [
        "mitä osaat",
        "mitä voit tehdä",
        "miten käytän",
        "mitä komentoja",
        "apu",
        "help"
    ]):
        return (
            "Voin auttaa seuraavissa asioissa:\n\n"
            "• signaalit – LONG/SHORT-havainnot\n"
            "• raportti TSLA – osakeraportti\n"
            "• salkku – harjoitussalkku\n"
            "• osta TSLA 100 – virtuaalinen osto\n"
            "• myy TSLA – virtuaalinen myynti\n"
            "• nopea / hidas – signaaliviestien väli\n\n"
            "Voit myös keskustella kanssani tavallisilla kysymyksillä."
        )

    if any(x in t for x in [
        "mitä kannattaa ostaa",
        "mitä ostaisin",
        "mikä osake kannattaa ostaa",
        "anna ostovinkki",
        "mikä kannattaa shortata",
        "mitä shortata"
    ]):
        return (
            "En halua arvata ostoa tai shorttia ilman analyysiä.\n\n"
            "Kirjoita signaalit tai pyydä yksittäisen osakkeen raportti, "
            "esimerkiksi raportti NVDA.\n\n"
            "Muista, että signaalit eivät takaa voittoa."
        )

    if any(x in t for x in ["hei", "moi", "terve", "moro"]) and len(t.split()) <= 3:
        return (
            "Moi! Olen treidausharjoittelun assistenttisi. "
            "Voit kysyä osakkeista, markkinoista ja treidaamisesta."
        )

    return None


def handle(text, s):
    alkuperainen = text.strip()
    komento = alkuperainen.lower()

    if komento == "nopea":
        s["vali"], s["viimeksi"] = 5, 0
        return "Nopea tila: signaalit noin 5 min välein."

    if komento == "hidas":
        s["vali"], s["viimeksi"] = 120, time.time()
        return "Hidas tila: signaalit noin 2 h välein."

    if komento == "signaalit":
        return signaalit.signaalit()

    vastaus = keskustele(alkuperainen)
    if vastaus:
        return vastaus

    # Vanhojen kaupankäynti- ja raporttikomentojen käsittely
    if (
        komento.startswith("osta ")
        or komento.startswith("myy ")
        or komento == "salkku"
        or komento.startswith("raportti ")
    ):
        return perus(alkuperainen, s)

    # Muut viestit käsittelee Gemini
    try:
        vastaus = tekoaly.vastaa(alkuperainen, s)
        if vastaus:
            return vastaus
    except Exception:
        import traceback
        traceback.print_exc()

    return (
        "En saanut tekoälyä juuri nyt vastaamaan. "
        "Yritä hetken päästä uudelleen."
    )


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
