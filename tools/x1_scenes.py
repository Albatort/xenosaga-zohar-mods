"""Répliques de scènes laissées en anglais par Noug : tools/x1_trad/scenes.txt.

Usage : python tools/x1_scenes.py reste    ce qui n'est pas traduit, sans doublon
        python tools/x1_scenes.py          complète traductions/x1-fr/text/scenes/

Une ligne anglaise, puis sa traduction précédée de « = ». Une réplique identique à une autre, déjà
traduite par Noug ou dans ce fichier, reprend la même traduction ; les noms en étiquette sont gardés.
"""
import collections
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN, FR = ROOT / "extract/en/x1/text", ROOT / "traductions/x1-fr/text"
FIELDS = ["id", "context", "original", "text"]


def read(p):
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def escape(s):
    return s.replace("\\", "\\\\").replace("\n", "\\n").replace("\u3000", "\\u3000")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def english(s):
    """Texte à traduire : des lettres latines hors commandes, et pas une simple étiquette de nom."""
    bare = re.sub(r"/\[.*?\]|\{.*?\}", "", s)
    return re.search(r"[A-Za-z]{2}", bare) is not None


def load():
    out, key = {}, None
    for line in (ROOT / "tools/x1_trad/scenes.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("="):
            out[norm(key)] = line[1:].replace("\\n", "\n").replace("\\u3000", "\u3000")
        elif line.strip() and not line.startswith("//"):
            key = line.replace("\\n", "\n").replace("\\u3000", "\u3000")
    return out


def main(mode=""):
    ours = load() if (ROOT / "tools/x1_trad/scenes.txt").exists() else {}
    files = [p.relative_to(EN) for p in sorted((EN / "scenes").glob("*.csv"))]
    done = {n: {r["id"]: r for r in read(FR / n)} for n in files}
    memory = collections.defaultdict(collections.Counter)
    for rows in done.values():
        for r in rows.values():
            memory[norm(r["original"])][r["text"]] += 1
    left, added, used = collections.OrderedDict(), 0, set()
    for n in files:
        source, new = read(EN / n), False
        for r in source:
            k = norm(r["original"])
            if k in ours:
                used.add(k)
            if r["id"] in done[n] and k not in ours or k not in ours and not english(r["original"]):
                continue
            text = ours.get(k) or (memory[k].most_common(1)[0][0] if k in memory else None)
            if text is None:
                left.setdefault(k, (n.stem, r["original"]))
                continue
            if k in ours:
                text += re.search(r"\s*$", r["original"])[0]
            added += r["id"] not in done[n]
            new = True
            done[n][r["id"]] = {f: r[f] for f in FIELDS[:3]} | {"text": text}
        if new and mode != "reste":
            with open(FR / n, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, FIELDS, lineterminator="\r\n")
                w.writeheader()
                w.writerows(done[n][r["id"]] for r in source if r["id"] in done[n])
    if mode == "reste":
        for scene, text in left.values():
            print(scene, escape(text), sep="|")
    else:
        print(f"{added} lignes ajoutées, {len(left)} textes restants")
        for k in ours.keys() - used:
            print("introuvable :", k)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:])
