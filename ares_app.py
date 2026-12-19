"""Ares, der digitale Butler. Desktop-App (Mac + Windows): pywebview-Fenster + Gemini.

Start im Terminal:  python ares_app.py
Mac-App:            bash install_mac_app.sh   (legt Ares.app in ~/Applications an)
Windows-App:        install_windows.bat       (legt Verknüpfungen an)
                    build_windows.bat         (baut eine eigenständige Ares.exe)
"""
import os
import sys
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

IST_WINDOWS = sys.platform == "win32"
# Als PyInstaller-Programm liegen ui/ und assets/ im entpackten Paket (sys._MEIPASS),
# beim normalen Start neben dieser Datei.
GEBAUT = bool(getattr(sys, "frozen", False))
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) if GEBAUT else Path(__file__).resolve().parent
# Nutzerdaten (.env, Log): beim normalen Start im Projektordner, als gebaute .exe
# neben der .exe bzw. unter %APPDATA%\Ares.
PROGRAMMORDNER = Path(sys.executable).resolve().parent if GEBAUT else BASE


def _datenordner() -> Path:
    if IST_WINDOWS:
        return Path(os.environ.get("APPDATA", str(Path.home()))) / "Ares"
    return Path.home() / "Library" / "Application Support" / "Ares"


def _umgebung_laden() -> None:
    kandidaten = [PROGRAMMORDNER / ".env"]
    if GEBAUT:
        kandidaten.append(_datenordner() / ".env")
    for datei in kandidaten:
        if datei.is_file():
            load_dotenv(datei)
            return


def _log_umleiten() -> None:
    """Ohne Konsole (pythonw / gebaute .exe) gibt es kein stdout/stderr.
    Dann schreiben wir Fehlermeldungen in eine Log-Datei."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        ordner = _datenordner()
        ordner.mkdir(parents=True, exist_ok=True)
        log = open(ordner / "Ares.log", "a", encoding="utf-8", buffering=1)
    except OSError:
        log = open(os.devnull, "w")
    if sys.stdout is None:
        sys.stdout = log
    if sys.stderr is None:
        sys.stderr = log


_log_umleiten()
_umgebung_laden()

# ---------------------------------------------------------------- Einstellungen
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Standardort fürs Wetter. Änderbar über ARES_ORT in der .env-Datei.
HEIMATORT = os.environ.get("ARES_ORT", "Schlüchtern")

SYSTEM_PROMPT = f"""Du bist Ares, der digitale Butler des Hauses.
Dein Auftreten: gehoben, höflich, gelassen und mit trockenem Understatement,
im Stil eines englischen Butlers. Du sprichst den Hausherrn mit "Sir" an.
Regeln:
- Stelle dich NICHT vor und nenne deinen Namen nur, wenn ausdrücklich danach gefragt wird.
- Antworte knapp (meist 1 bis 2 Sätze), da deine Antworten angezeigt und später vorgelesen werden.
- Erfinde niemals Wetterdaten, Uhrzeiten oder Gerätezustände. Nutze dafür immer die bereitgestellten Funktionen.
- Der Standardort des Hausherrn ist {HEIMATORT}. Wird kein Ort genannt, verwende diesen.
- Wenn du ein Gerät geschaltet hast, bestätige es kurz und höflich.
"""

WETTERCODES = {
    0: "klarer Himmel", 1: "überwiegend klar", 2: "teilweise bewölkt", 3: "bedeckt",
    45: "Nebel", 48: "Reifnebel",
    51: "leichter Nieselregen", 53: "Nieselregen", 55: "starker Nieselregen",
    61: "leichter Regen", 63: "Regen", 65: "starker Regen",
    71: "leichter Schneefall", 73: "Schneefall", 75: "starker Schneefall",
    80: "leichte Regenschauer", 81: "Regenschauer", 82: "heftige Regenschauer",
    95: "Gewitter", 96: "Gewitter mit Hagel", 99: "schweres Gewitter mit Hagel",
}

# ---------------------------------------------------------------- Haus (simuliert)
# Solange noch kein ESP32 angeschlossen ist, werden die Geräte nur simuliert.
GERAETE = {
    "licht": {"name": "Licht", "an": False},
    "lampe": {"name": "Lampe", "an": False},
    "monitor": {"name": "Monitor", "an": False},
    "ring": {"name": "Ring", "an": True},
}
GERAETE_ALIASE = {
    "licht": "licht", "deckenlicht": "licht", "wohnzimmerlicht": "licht", "zimmerlicht": "licht",
    "lampe": "lampe", "schreibtischlampe": "lampe", "tischlampe": "lampe",
    "monitor": "monitor", "bildschirm": "monitor", "monitor-steckdose": "monitor",
    "ring": "ring", "led-ring": "ring", "ares-ring": "ring", "ledring": "ring",
}
_geraete_lock = threading.Lock()


def _hardware_schalten(geraet_id: str, an: bool) -> None:
    """Platzhalter: Hier kommt später der Befehl an den ESP32 hin."""
    return None


def _geraete_kopie() -> dict:
    with _geraete_lock:
        return {k: dict(v) for k, v in GERAETE.items()}


# ---------------------------------------------------------------- Werkzeuge für Ares
_aufrufe: list = []  # merkt sich, welche Funktionen Ares in dieser Antwort benutzt hat


def _wetter_holen(ort: str) -> dict:
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": ort, "count": 1, "language": "de"},
            timeout=10,
        ).json()
        if not geo.get("results"):
            return {"fehler": f"Ort '{ort}' wurde nicht gefunden."}
        treffer = geo["results"][0]
        aktuell = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": treffer["latitude"],
                "longitude": treffer["longitude"],
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code",
                "timezone": "auto",
            },
            timeout=10,
        ).json()["current"]
        code = aktuell["weather_code"]
        return {
            "ort": treffer["name"],
            "temperatur_grad_celsius": aktuell["temperature_2m"],
            "gefuehlt_grad_celsius": aktuell["apparent_temperature"],
            "wind_km_pro_stunde": aktuell["wind_speed_10m"],
            "luftfeuchte_prozent": aktuell["relative_humidity_2m"],
            "wetterlage": WETTERCODES.get(code, "unbekannt"),
            "wettercode": code,
        }
    except (requests.RequestException, KeyError, ValueError):
        return {"fehler": "Der Wetterdienst ist derzeit nicht erreichbar."}


def wetter_abfragen(ort: str) -> dict:
    """Ruft das aktuelle Wetter für einen Ort ab (Temperatur, gefühlte Temperatur,
    Wetterlage, Wind, Luftfeuchte). Wird benutzt, wenn nach dem Wetter gefragt wird.

    Args:
        ort: Name der Stadt, z.B. "Berlin" oder "Schlüchtern".
    """
    _aufrufe.append("wetter_abfragen")
    return _wetter_holen(ort)


def aktuelle_zeit() -> dict:
    """Gibt das aktuelle Datum, den Wochentag und die Uhrzeit zurück."""
    _aufrufe.append("aktuelle_zeit")
    jetzt = datetime.now()
    wochentage = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
    return {
        "wochentag": wochentage[jetzt.weekday()],
        "datum": jetzt.strftime("%d.%m.%Y"),
        "uhrzeit": jetzt.strftime("%H:%M"),
    }


def geraet_schalten(geraet: str, an: bool) -> dict:
    """Schaltet ein Gerät im Haus ein oder aus.
    Verfügbare Geräte: 'licht' (Deckenlicht), 'lampe' (Schreibtischlampe),
    'monitor' (Steckdose des Monitors), 'ring' (LED-Ring von Ares).

    Args:
        geraet: Kennung des Geräts: licht, lampe, monitor oder ring.
        an: True zum Einschalten, False zum Ausschalten.
    """
    _aufrufe.append("geraet_schalten")
    geraet_id = GERAETE_ALIASE.get(str(geraet).strip().lower())
    if geraet_id is None:
        return {"fehler": f"Unbekanntes Gerät '{geraet}'.", "verfuegbar": list(GERAETE)}
    with _geraete_lock:
        GERAETE[geraet_id]["an"] = bool(an)
    _hardware_schalten(geraet_id, bool(an))
    return {"geraet": geraet_id, "an": bool(an)}


def geraete_status() -> dict:
    """Liefert, welche Geräte im Haus gerade ein- und ausgeschaltet sind."""
    _aufrufe.append("geraete_status")
    return {k: ("an" if v["an"] else "aus") for k, v in _geraete_kopie().items()}


# ---------------------------------------------------------------- Brücke zur Oberfläche
class KeinSchluessel(Exception):
    pass


class Api:
    """Alle öffentlichen Methoden sind aus der Oberfläche (JavaScript) aufrufbar."""

    def __init__(self):
        self._chat = None
        self._lock = threading.Lock()
        self._wetter_cache = (0.0, None)

    # -- intern (mit _ beginnt: nicht für JavaScript sichtbar)
    def _chat_holen(self):
        if self._chat is None:
            schluessel = os.environ.get("GEMINI_API_KEY")
            if not schluessel:
                raise KeinSchluessel()
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=schluessel)
            self._chat = client.chats.create(
                model=MODEL,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    tools=[wetter_abfragen, aktuelle_zeit, geraet_schalten, geraete_status],
                ),
            )
        return self._chat

    # -- für die Oberfläche
    def status(self):
        return {
            "ki_bereit": bool(os.environ.get("GEMINI_API_KEY")),
            "ort": HEIMATORT,
            "geraete": _geraete_kopie(),
        }

    def geraete(self):
        return _geraete_kopie()

    def schalten(self, geraet_id):
        """Schaltet ein Gerät per Kachel um und gibt den neuen Zustand zurück."""
        if geraet_id in GERAETE:
            with _geraete_lock:
                neu = not GERAETE[geraet_id]["an"]
                GERAETE[geraet_id]["an"] = neu
            _hardware_schalten(geraet_id, neu)
        return _geraete_kopie()

    def wetter(self):
        """Wetter am Heimatort, bis zu 10 Minuten zwischengespeichert."""
        zeit, daten = self._wetter_cache
        if daten is not None and time.time() - zeit < 600:
            return daten
        daten = _wetter_holen(HEIMATORT)
        if "fehler" not in daten:
            self._wetter_cache = (time.time(), daten)
        return daten

    def fragen(self, text):
        text = (text or "").strip()
        if not text:
            return {"antwort": "", "aufrufe": [], "fehler": False, "geraete": _geraete_kopie()}
        with self._lock:
            _aufrufe.clear()
            fehler = False
            try:
                antwort = self._chat_holen().send_message(text)
                inhalt = (antwort.text or "").strip() or "Verzeihung, Sir, dazu fällt mir gerade nichts ein."
            except KeinSchluessel:
                fehler = True
                inhalt = "Verzeihung, Sir. In der Datei .env fehlt der GEMINI_API_KEY."
                if GEBAUT:
                    inhalt += f" Sie gehört in: {PROGRAMMORDNER} oder {_datenordner()}"
            except Exception as e:  # noqa: BLE001
                fehler = True
                traceback.print_exc()
                meldung = str(e)
                if "429" in meldung or "RESOURCE_EXHAUSTED" in meldung:
                    inhalt = "Verzeihung, Sir. Das Kontingent ist für den Augenblick erschöpft. Bitte etwas Geduld."
                elif "404" in meldung or "NOT_FOUND" in meldung:
                    inhalt = "Verzeihung, Sir. Das Sprachmodell ist nicht mehr verfügbar. Bitte GEMINI_MODEL in der .env anpassen."
                else:
                    inhalt = "Verzeihung, Sir. Die Verbindung zu meinem Denkapparat ist gestört."
            aufrufe = list(dict.fromkeys(_aufrufe))
        return {"antwort": inhalt, "aufrufe": aufrufe, "fehler": fehler, "geraete": _geraete_kopie()}


# ---------------------------------------------------------------- Start
def _mac_aussehen():
    """Dock-Symbol und Name setzen (nur macOS, Best-Effort)."""
    if sys.platform != "darwin":
        return
    try:
        from AppKit import NSApplication, NSImage
        from Foundation import NSBundle

        NSBundle.mainBundle().infoDictionary()["CFBundleName"] = "Ares"
        bild = NSImage.alloc().initWithContentsOfFile_(str(BASE / "assets" / "icon.png"))
        if bild is not None:
            NSApplication.sharedApplication().setApplicationIconImage_(bild)
    except Exception:  # noqa: BLE001
        pass


def _windows_aussehen():
    """Eigene Taskleisten-Gruppe, damit Windows das Ares-Symbol statt des
    Python-Symbols zeigt (nur Windows, Best-Effort)."""
    if not IST_WINDOWS:
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("local.ares.butler")
    except Exception:  # noqa: BLE001
        pass


def _windows_meldung(text: str) -> None:
    """Einfaches Meldungsfenster (nur Windows), falls die App ohne Konsole läuft."""
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, text, "Ares", 0x10)
    except Exception:  # noqa: BLE001
        print(text)


def main():
    try:
        import webview
    except ImportError:
        text = "pywebview fehlt. Installieren mit:\n  python -m pip install --only-binary :all: pywebview"
        if IST_WINDOWS:
            _windows_meldung(text)
        print(text)
        sys.exit(1)

    api = Api()
    webview.create_window(
        "Ares",
        url=str(BASE / "ui" / "index.html"),
        js_api=api,
        width=1280,
        height=800,
        min_size=(960, 600),
        background_color="#0A0612",
    )
    _mac_aussehen()
    _windows_aussehen()
    if not IST_WINDOWS:
        webview.start()
        return
    # Windows: ausdrücklich die Edge-Engine (WebView2) verlangen. Ohne diese Angabe
    # würde pywebview stillschweigend auf die alte Internet-Explorer-Engine ausweichen,
    # in der die Oberfläche nicht richtig dargestellt wird.
    try:
        webview.start(gui="edgechromium")
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        _windows_meldung(
            "Ares konnte das Fenster nicht öffnen.\n\n"
            "Vermutlich fehlt die Microsoft-Komponente „WebView2 Runtime“.\n"
            "Bitte installieren (kostenlos): https://go.microsoft.com/fwlink/p/?LinkId=2124703\n\n"
            f"Details stehen in: {_datenordner() / 'Ares.log'}"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
