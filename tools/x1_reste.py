"""Liste ce que x1-fr laisse en anglais : lignes du jeu absentes de traductions/x1-fr.

Usage : python tools/x1_reste.py [motif de chemin]
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(p):
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(pattern=""):
    en, fr = ROOT / "extract/en/x1", ROOT / "traductions/x1-fr"
    for path in sorted([*(en / "text").rglob("*.csv"), *(en / "tables").rglob("*.csv")]):
        name = path.relative_to(en).as_posix()
        if pattern not in name:
            continue
        done = {r["id"] for r in read(fr / name)}
        rows = [r for r in read(path) if r["id"] not in done]
        cols = [c for c in (rows[0] if rows else []) if c in ("original", "name", "description", "text", "title")]
        cols = ["original"] if "original" in cols else cols
        rows = [r for r in rows if any(any(ch.isalpha() for ch in r[c]) for c in cols)]
        if rows and pattern:
            for r in rows:
                print(r["id"], *[repr(r[c])[1:-1] for c in cols], sep="|")
        elif rows:
            print(f"{len(rows):5} {sum(len(r[c]) for r in rows for c in cols):7} {name}  {list(rows[0])}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:])
