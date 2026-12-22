"""Importe la traduction de Noug (extract/fr/x1) dans traductions/x1-fr, accents remis en clair.

À lancer une seule fois : les corrections se font ensuite dans traductions/x1-fr.
Puis tools/x1_construit.py en fait le mod.
"""
import csv
import sys
from pathlib import Path

from x1_texte import from_bytes, is_font0, to_bytes

ROOT = Path(__file__).resolve().parent.parent
EN, FR, OUT = ROOT / "extract/en/x1", ROOT / "extract/fr/x1", ROOT / "traductions/x1-fr"


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        return r.fieldnames, {row["id"]: row for row in r}


def write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


def clear(text, font0=False):
    return from_bytes(to_bytes(text), font0)


def main():
    if (OUT / "text/scenes").exists() and "--force" not in sys.argv:
        sys.exit("traductions/x1-fr existe déjà : --force l'écraserait, corrections comprises")
    count = 0
    for path in sorted((EN / "text/scenes").glob("*.csv")):
        font0 = is_font0(path.stem)
        fields, en = read(path)
        fr = read(FR / "text/scenes" / path.name)[1]
        rows = [{**r, "text": clear(fr[i]["text"], font0)} for i, r in en.items()
                if i in fr and fr[i]["text"] != r["text"]]
        # `original` garde la forme de zmod ; seul `text` est en clair
        if rows:
            write(OUT / "text/scenes" / path.name, fields, rows)
            count += len(rows)
    for name, columns in (("field/event-items", ["name", "description"]), ("terminal/guide", ["speaker", "text"])):
        _, en = read(EN / "tables" / f"{name}.csv")
        _, fr = read(FR / "tables" / f"{name}.csv")
        rows = [{"id": i, **{c: clear(fr[i][c]) for c in columns}} for i in en
                if i in fr and any(fr[i][c] != en[i][c] for c in columns)]
        print(name, len(rows), "lignes ; id absents :", sorted(en.keys() ^ fr.keys()))
        write(OUT / "tables" / f"{name}.csv", ["id", *columns], rows)
        count += len(rows)
    print(count, "lignes importées")


if __name__ == "__main__":
    main()
