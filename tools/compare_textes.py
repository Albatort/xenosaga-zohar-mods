"""Compare les textes extraits de deux versions : python tools/compare_textes.py <ref> <trad>

Contrôle l'alignement des id et des balises, table par table, et liste les écarts.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

TAGS = re.compile(r"\{[0-9a-f]{2}(?: [0-9a-f]{2})*\}|\{#..\}|/\[(?!label)[^\]]*\]|%[0-9]*[ds]")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def main(ref, trad):
    total = Counter()
    for path in sorted((ref / "text").rglob("*.csv")):
        name = path.relative_to(ref / "text").as_posix()
        other = trad / "text" / name
        group = name.split("/")[0]
        if not other.exists():
            print("table absente :", name)
            continue
        a, b = read(path), read(other)
        if a.keys() != b.keys():
            print(f"id différents : {name} -{len(a.keys() - b.keys())} +{len(b.keys() - a.keys())}")
        for i in a.keys() & b.keys():
            x, y = a[i]["text"], b[i]["text"]
            total[group, "lignes"] += 1
            total[group, "changées"] += x != y
            total[group, "balises"] += Counter(TAGS.findall(x)) != Counter(TAGS.findall(y))
    for g in sorted({k[0] for k in total}):
        print(f"{g:28}", {n: total[g, n] for n in ("lignes", "changées", "balises")})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
