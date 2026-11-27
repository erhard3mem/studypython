"""Führt EINEN Testfall gegen eine Lösungsdatei aus.

Wird von quiz.py in einem eigenen Prozess gestartet, damit Endlosschleifen,
Abstürze oder Speicherfresser in der Lösung das Quiz nicht mitreißen.

Aufruf: python3 -I runner.py <loesung.py> <aufruf> <erwartet>
Ausgabe: eine Zeile JSON auf stdout.
"""
import contextlib
import io
import json
import runpy
import sys
import traceback


def main() -> None:
    pfad, aufruf, erwartet_text = sys.argv[1:4]
    ausgabe = io.StringIO()
    ergebnis = {"status": "ok", "ergebnis": None, "ausgabe": ""}
    try:
        with contextlib.redirect_stdout(ausgabe):
            namensraum = runpy.run_path(pfad, run_name="loesung")
            wert = eval(aufruf, namensraum)
        erwartet = eval(erwartet_text, {})
        ergebnis["ergebnis"] = repr(wert)
        if wert != erwartet:
            ergebnis["status"] = "falsch"
    except Exception as fehler:  # Fehler in der Lösung melden, nicht abstürzen
        tb = traceback.extract_tb(fehler.__traceback__)
        zeile = next((f.lineno for f in reversed(tb) if f.filename == pfad), None)
        ergebnis["status"] = "fehler"
        ergebnis["ergebnis"] = f"{type(fehler).__name__}: {fehler}"
        if zeile:
            ergebnis["ergebnis"] += f" (Zeile {zeile})"
    ergebnis["ausgabe"] = ausgabe.getvalue()[-500:]
    print(json.dumps(ergebnis))


if __name__ == "__main__":
    main()
