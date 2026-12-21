# Good News

Fünf gute Nachrichten pro Tag, danach ist Schluss. Eine Web-App fürs Handy, ohne Konto, Tracking oder Push.

## So funktioniert es

- Jeden Morgen liest `scripts/build_digest.py` die Feeds aus `sources.json` und schreibt `site/digest.json`.
- Zuerst kommt eine Meldung pro Quelle. Was schon einmal erschienen ist, wird übersprungen (`data/seen.json`).
- Fällt eine Quelle aus, füllen die anderen auf. Fallen alle aus, bleibt die letzte Ausgabe online.

## Anpassen

Quellen, Anzahl Meldungen und gesperrte Titelwörter stehen in `sources.json`.

## Testen

```sh
python3 -m unittest discover -s scripts -p "test_*.py"
python3 -m http.server -d site
```
