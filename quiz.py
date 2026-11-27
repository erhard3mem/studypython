#!/usr/bin/env python3
"""Interaktives Python-Programmierquiz.

Start:            python3 quiz.py
Direkt testen:    python3 quiz.py test <aufgaben-id>
"""
import json
import os
import resource
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

BASIS = Path(__file__).resolve().parent
AUFGABEN = BASIS / "aufgaben"
LOESUNGEN = BASIS / "loesungen"
FORTSCHRITT = BASIS / "fortschritt.json"
RUNNER = BASIS / "runner.py"

ZEITLIMIT_S = 2           # pro Testfall
SPEICHERLIMIT = 512 * 2**20  # 512 MB

if sys.stdout.isatty() and not os.environ.get("NO_COLOR"):
    GRUEN, ROT, GELB, FETT, AUS = "\033[32m", "\033[31m", "\033[33m", "\033[1m", "\033[0m"
else:
    GRUEN = ROT = GELB = FETT = AUS = ""


# ---------- Daten ----------

def lade_aufgaben() -> list[dict]:
    aufgaben = []
    for datei in sorted(AUFGABEN.glob("*.toml")):
        with datei.open("rb") as f:
            aufgabe = tomllib.load(f)
        aufgabe.setdefault("id", datei.stem)
        aufgaben.append(aufgabe)
    return aufgaben


def lade_fortschritt() -> dict:
    try:
        return json.loads(FORTSCHRITT.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def speichere_fortschritt(fortschritt: dict) -> None:
    FORTSCHRITT.write_text(json.dumps(fortschritt, indent=2))


# ---------- Ausführen ----------

def _limits() -> None:
    """Läuft im Kindprozess vor dem Start: begrenzt Speicher und CPU-Zeit."""
    resource.setrlimit(resource.RLIMIT_AS, (SPEICHERLIMIT, SPEICHERLIMIT))
    resource.setrlimit(resource.RLIMIT_CPU, (ZEITLIMIT_S + 1, ZEITLIMIT_S + 1))


def fuehre_test_aus(loesung: Path, test: dict) -> dict:
    befehl = [sys.executable, "-I", str(RUNNER), str(loesung),
              test["aufruf"], test["erwartet"]]
    try:
        p = subprocess.run(befehl, capture_output=True, text=True,
                           timeout=ZEITLIMIT_S, preexec_fn=_limits,
                           cwd=LOESUNGEN)
    except subprocess.TimeoutExpired:
        return {"status": "zeitlimit", "ergebnis": f"länger als {ZEITLIMIT_S} s"}
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        letzte = (p.stderr.strip().splitlines() or ["Prozess abgebrochen"])[-1]
        return {"status": "fehler", "ergebnis": letzte}


def pruefe_code(aufgabe: dict) -> bool:
    loesung = loesungsdatei(aufgabe)
    if not loesung.exists():
        print(f"{ROT}Keine Lösung gefunden: {loesung}{AUS}")
        return False
    tests = aufgabe["tests"]
    bestanden = 0
    for i, test in enumerate(tests, 1):
        r = fuehre_test_aus(loesung, test)
        sichtbar = not test.get("versteckt", False)
        name = test["aufruf"] if sichtbar else "(versteckter Test)"
        if r["status"] == "ok":
            bestanden += 1
            print(f"  {GRUEN}✓{AUS} Test {i}: {name}")
            continue
        farbe = GELB if r["status"] == "zeitlimit" else ROT
        print(f"  {farbe}✗{AUS} Test {i}: {name}  [{r['status']}]")
        if sichtbar:
            if r["status"] == "falsch":
                print(f"      erwartet: {test['erwartet']}")
                print(f"      erhalten: {r['ergebnis']}")
            else:
                print(f"      {r['ergebnis']}")
            if r.get("ausgabe"):
                print(f"      print-Ausgabe: {r['ausgabe'].strip()[:200]}")
        if r["status"] == "zeitlimit" and i < len(tests):
            print(f"  {GELB}…{AUS} restliche {len(tests) - i} Tests übersprungen")
            break
    alle = bestanden == len(tests)
    farbe = GRUEN if alle else ROT
    print(f"\n{farbe}{FETT}{bestanden}/{len(tests)} Tests bestanden{AUS}")
    return alle


def loesungsdatei(aufgabe: dict) -> Path:
    return LOESUNGEN / f"{aufgabe['id']}.py"


# ---------- Oberfläche ----------

def frage(text: str) -> str:
    try:
        return input(text).strip()
    except EOFError:
        print()
        sys.exit(0)


def oeffne_editor(pfad: Path) -> None:
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR")
    if not editor:
        editor = next((e for e in ("nano", "vim", "vi") if shutil.which(e)), None)
    if editor:
        subprocess.run([*editor.split(), str(pfad)])
    else:
        print(f"Kein Editor gefunden. Bearbeite die Datei selbst: {pfad}")


def spiele_auswahl(aufgabe: dict) -> bool:
    print(f"\n{aufgabe['frage'].rstrip()}\n")
    for i, option in enumerate(aufgabe["optionen"], 1):
        print(f"  {i}) {option}")
    while True:
        antwort = frage("\nDeine Antwort (Nummer): ")
        if antwort.isdigit() and 1 <= int(antwort) <= len(aufgabe["optionen"]):
            break
        print("Bitte eine gültige Nummer eingeben.")
    richtig = int(antwort) == aufgabe["richtig"]
    if richtig:
        print(f"{GRUEN}{FETT}Richtig!{AUS}")
    else:
        loesung = aufgabe["optionen"][aufgabe["richtig"] - 1]
        print(f"{ROT}{FETT}Leider falsch.{AUS} Richtig ist: {loesung}")
    if aufgabe.get("erklaerung"):
        print(f"\n{aufgabe['erklaerung'].rstrip()}")
    return richtig


def spiele_code(aufgabe: dict) -> bool:
    print(f"\n{aufgabe['beschreibung'].rstrip()}\n")
    loesung = loesungsdatei(aufgabe)
    if not loesung.exists():
        LOESUNGEN.mkdir(exist_ok=True)
        loesung.write_text(aufgabe.get("vorlage", ""))
    print(f"Deine Lösungsdatei: {loesung}")
    bestanden = False
    while True:
        menue = "\n[e] Editor öffnen  [t] testen  [h] Hinweis  "
        if aufgabe.get("musterloesung"):
            menue += "[m] Musterlösung  "
        wahl = frage(menue + "[z] zurück: ").lower()
        if wahl == "e":
            oeffne_editor(loesung)
        elif wahl == "t":
            print()
            bestanden = pruefe_code(aufgabe) or bestanden
            if bestanden:
                return True
        elif wahl == "h":
            print(aufgabe.get("hinweis", "Für diese Aufgabe gibt es keinen Hinweis."))
        elif wahl == "m" and aufgabe.get("musterloesung"):
            if frage("Wirklich die Lösung anzeigen? [j/n]: ").lower() == "j":
                print(f"\n{aufgabe['musterloesung'].rstrip()}")
        elif wahl == "z":
            return bestanden


def spiele(aufgabe: dict, fortschritt: dict) -> None:
    print(f"\n{FETT}=== {aufgabe['titel']} ==={AUS}")
    if aufgabe["typ"] == "auswahl":
        geloest = spiele_auswahl(aufgabe)
    else:
        geloest = spiele_code(aufgabe)
    if geloest and not fortschritt.get(aufgabe["id"]):
        fortschritt[aufgabe["id"]] = True
        speichere_fortschritt(fortschritt)


def hauptmenue() -> None:
    aufgaben = lade_aufgaben()
    if not aufgaben:
        print(f"Keine Aufgaben in {AUFGABEN} gefunden.")
        return
    while True:
        fortschritt = lade_fortschritt()
        geloest = sum(1 for a in aufgaben if fortschritt.get(a["id"]))
        print(f"\n{FETT}Python-Quiz{AUS}  ({geloest}/{len(aufgaben)} gelöst)\n")
        for i, a in enumerate(aufgaben, 1):
            haken = f"{GRUEN}✓{AUS}" if fortschritt.get(a["id"]) else " "
            art = "Code  " if a["typ"] == "code" else "Frage "
            print(f"  {haken} {i:2}) [{art}] {a['titel']}")
        wahl = frage("\nAufgabe wählen (Nummer), [n] nächste offene, [q] beenden: ").lower()
        if wahl == "q":
            return
        if wahl == "n":
            offen = [a for a in aufgaben if not fortschritt.get(a["id"])]
            if not offen:
                print(f"{GRUEN}Alles gelöst!{AUS}")
                continue
            spiele(offen[0], fortschritt)
        elif wahl.isdigit() and 1 <= int(wahl) <= len(aufgaben):
            spiele(aufgaben[int(wahl) - 1], fortschritt)
        else:
            print("Unbekannte Eingabe.")


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "test":
        aufgabe = next((a for a in lade_aufgaben() if a["id"] == sys.argv[2]), None)
        if aufgabe is None or aufgabe["typ"] != "code":
            sys.exit(f"Keine Programmieraufgabe mit der ID '{sys.argv[2]}'.")
        sys.exit(0 if pruefe_code(aufgabe) else 1)
    try:
        hauptmenue()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
