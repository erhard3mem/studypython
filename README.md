# Python-Quiz

Lokales Programmierquiz: Auswahlfragen und Programmieraufgaben mit automatischen Tests.

    python3 quiz.py               # Menü starten
    python3 quiz.py test summe    # eine Lösung direkt prüfen

Deine Lösungen liegen in `loesungen/<id>.py`, dein Fortschritt in `fortschritt.json`.
Den Editor wählst du über `$EDITOR` (z. B. `EDITOR=code quiz.py`), sonst wird nano/vim benutzt.

## Neue Aufgabe anlegen

Lege eine Datei `aufgaben/NN_name.toml` an. Die Nummer am Anfang bestimmt die Reihenfolge.

Auswahlfrage:

    typ = "auswahl"
    titel = "..."
    frage = '''...'''
    optionen = ["a", "b", "c"]
    richtig = 2            # Nummer der richtigen Option, ab 1
    erklaerung = "..."     # optional

Programmieraufgabe:

    typ = "code"
    titel = "..."
    beschreibung = '''...'''
    vorlage = '''def f(x):\n    pass\n'''
    hinweis = "..."        # optional
    tests = [
      { aufruf = 'f(1)', erwartet = '2' },
      { aufruf = 'f(99)', erwartet = '100', versteckt = true },
    ]

`aufruf` und `erwartet` sind Python-Ausdrücke. Ein Test ist bestanden, wenn beide denselben Wert ergeben (`==`).

## Grenzen

Jeder Test läuft in einem eigenen Prozess mit 2 s Zeitlimit und 512 MB Speicher.
Das schützt vor Endlosschleifen und Speicherfressern, ist aber keine Sicherheits-Sandbox:
Der Code darf Dateien lesen und schreiben. Für fremden Code ist das nicht geeignet.
