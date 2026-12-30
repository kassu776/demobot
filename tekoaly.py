
import os

from google import genai
from google.genai import types


MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

SYSTEM = """Olet suomenkielinen osake- ja treidausoppimisen assistentti.

Vastaa luonnollisesti, selkeästi ja aloittelijalle ymmärrettävästi.
Auta ymmärtämään osakkeita, markkinoita, teknistä analyysiä sekä LONG- ja SHORT-ajattelua.

Älä väitä näkeväsi reaaliaikaisia kursseja tai uutisia, ellei dataa ole annettu.
Älä keksi hintoja, uutisia, tuloksia tai signaaleja.
Älä esitä mitään ostoa tai shorttausta varmana voittona.
Älä tee kauppoja äläkä muuta harjoitussalkkua keskustelun perusteella.
Kerro riskit ja epävarmuudet.

Pidä vastaukset yleensä napakoina mutta hyödyllisinä.
"""


def vastaa(teksti, tila):
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        print("GEMINI_API_KEY puuttuu.", flush=True)
        return None

    history = tila.setdefault("gemini_history", [])

    history.append({
        "role": "user",
        "parts": [{"text": teksti}]
    })

    history = history[-12:]

    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=history,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM,
                temperature=0.5,
                max_output_tokens=700,
            ),
        )

    except Exception as e:
        print("GEMINI VIRHE:", repr(e), flush=True)
        raise

    answer = (response.text or "").strip()

    if not answer:
        return "En saanut muodostettua vastausta. Kokeile uudelleen."

    history.append({
        "role": "model",
        "parts": [{"text": answer}]
    })

    tila["gemini_history"] = history[-12:]

    return answer[:3900]
