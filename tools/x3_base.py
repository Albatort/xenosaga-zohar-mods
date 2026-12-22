"""Base de données de x3 (text/database/DBC.csv et DBC2.csv) : traduction et repli au pixel.

Sources : tools/x3_trad/base-*.txt, une entrée par texte, repérée par son id dans DBC (ou DBC2
pour un texte absent de DBC) :

    #0:0.10 = Paragraphe replié tout seul.\n\nAutre paragraphe.\nLigne forcée.
    ## commentaire ; une ligne finie par \ continue sur la suivante

`\n` force un retour à la ligne, `\n\n` sépare deux paragraphes. Le script replie chaque
paragraphe à la largeur des textes du même type (police proportionnelle, tools/x3_largeur.py),
puis écrit la traduction dans toutes les lignes de DBC et DBC2 dont l'original est le même.

    python tools/x3_base.py dump     # anglais en paragraphes -> work/x3-base.txt (même format)
    python tools/x3_base.py          # base-*.txt -> traductions/x3-fr/text/database/
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from x3_largeur import largeur  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "extract/en/x3/text/database"
OUT = ROOT / "traductions/x3-fr/text/database"
TRAD = ROOT / "tools/x3_trad"
# Largeur maximale (pixels, espace de 21 puis de 8 : la vraie est inconnue) et nombre de lignes
# maximal, par type : le 99e centile des lignes anglaises (largeur de la fenêtre non mesurée en jeu).
LIMITES = {"bank title": ((150, 130), 1), "entry name": ((343, 304), 1), "short text": ((249, 202), 7),
           "text": ((683, 543), 0)}


def large(line, k):
    (w21, w8), _ = LIMITES[k]
    return largeur(line) > w21 or largeur(line, 8) > w8
FORCE = {"short text": 0, "text": 470}  # sous cette largeur, un retour à la ligne de l'anglais est gardé au vidage


def kind(ctx):
    k = re.sub(r"block \d+, DBF record \d+, ", "", ctx).split(",")[0]
    return re.sub(r"tier \d ", "", k)


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["id", "context", "original", "text"])
        w.writeheader()
        w.writerows(rows)


def unwrap(text, k):
    """Anglais : lignes recollées en paragraphes, retours gardés après une ligne courte."""
    out = []
    for para in text.split("\\n\\n"):
        lines = para.split("\\n")
        s = lines[0]
        for prev, line in zip(lines, lines[1:]):
            keep = largeur(prev) < FORCE.get(k, 10**6) or re.match(r"[-・*•]|\d+[.)]", line)
            s += ("\\n" if keep else " ") + line
        out.append(s)
    return "\\n\\n".join(out)


def wrap(text, k):
    _, maxl = LIMITES[k]
    lines = []
    for forced in text.replace("\\n\\n", "\\n\x00\\n").split("\\n"):
        if forced == "\x00":
            lines.append("")
            continue
        cur = ""
        for word in forced.split(" "):
            cand = f"{cur} {word}" if cur else word
            if cur and large(cand, k):
                lines.append(cur)
                cur = word
            else:
                cur = cand
        lines.append(cur)
    problems = [l for l in lines if large(l, k)]
    if maxl and len(lines) > maxl:
        problems.append(f"{len(lines)} lignes, {maxl} au plus")
    return "\\n".join(lines), problems


def entries():
    for p in sorted(TRAD.glob("base-*.txt")):
        buf = ""
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("##") or not (buf or line.strip()):
                continue
            if line.endswith("\\") and not line.endswith("\\\\"):
                buf += line[:-1]
                continue
            line, buf = buf + line, ""
            m = re.match(r"#(DBC2?:)?(\d+:\d+\.\d+) = (.*)$", line)
            if not m:
                raise SystemExit(f"{p.name}:{n}: ligne illisible : {line[:60]}")
            yield p.name, n, (m.group(1) or "DBC:") + m.group(2), m.group(3)


def dump():
    seen, out = set(), []
    for f in ("DBC", "DBC2"):
        for r in read(EN / f"{f}.csv"):
            if r["original"] in seen or not r["original"].strip():
                continue
            seen.add(r["original"])
            k = kind(r["context"])
            i = r["id"] if f == "DBC2" else r["id"][4:]
            out.append(f"#{i} = {unwrap(r['original'], k)}")
    dst = ROOT / "work/x3-base.txt"
    dst.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{dst.relative_to(ROOT)} : {len(out)} textes, {sum(len(l.split()) for l in out)} mots")


def main():
    tables = {f: read(OUT / f"{f}.csv") if (OUT / f"{f}.csv").exists() else read(EN / f"{f}.csv") for f in ("DBC", "DBC2")}
    en = {f: {r["id"]: r for r in read(EN / f"{f}.csv")} for f in tables}
    trad, errors = {}, 0
    for src, n, rid, text in entries():
        r = en["DBC2" if rid.startswith("DBC2:") else "DBC"].get(rid)
        if r is None:
            print(f"{src}:{n}: id inconnu {rid}")
            errors += 1
            continue
        k = kind(r["context"])
        text, problems = wrap(text.strip(), k)
        for p in problems:
            print(f"{src}:{n} ({rid}, {k}) : trop large : {p}")
        trad[r["original"]] = text
    done = 0
    for f, rows in tables.items():
        for r in rows:
            r.setdefault("text", r["original"])
            if r["original"] in trad:
                r["text"] = trad[r["original"]]
                done += 1
        write(OUT / f"{f}.csv", rows)
    total = len({r["original"] for rows in tables.values() for r in rows})
    print(f"{len(trad)} textes traduits sur {total}, {done} lignes écrites ; {errors} erreurs")


if __name__ == "__main__":
    dump() if sys.argv[1:] == ["dump"] else main()
