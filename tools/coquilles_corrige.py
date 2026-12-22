"""Corrige les coquilles de tools/coquilles_liste.txt dans les traductions.

    python tools/coquilles_corrige.py [--essai]

Remplace chaque mot fautif (mot entier) dans :
- traductions/<jeu>-fr : colonne `text` des tables de texte, colonnes autres que `id` des tables de
  données (x3 : accents écrits {e9} dans tables/) ;
- tools/<jeu>_trad/*.txt, nos sources, pour que x1_complete, x1_pages, x3_complete et x3_base ne
  remettent pas la faute.
À relancer après chaque réimportation (x1_importe, x2_importe --force, x3_importe --force, puis
les scripts de complément). Pour x3, relancer ensuite x3_index.py (DBC2.bin vient de DBC2.csv).
--essai : compte sans écrire.
"""
import csv
import glob
import os
import re
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LETTRE = "A-Za-zÀ-ÖØ-öø-ÿŒœ"


def liste():
    regles, jeu = {}, None
    with open(os.path.join(RACINE, "tools", "coquilles_liste.txt"), encoding="utf-8") as h:
        for ligne in h:
            ligne = ligne.strip()
            if not ligne or ligne.startswith("##"):
                continue
            if ligne.startswith("@"):
                jeu = ligne[1:].strip()
                regles.setdefault(jeu, [])
                continue
            faux, juste = (s.strip() for s in ligne.split(" = ", 1))
            paires = [(faux, juste)]
            if faux[0].islower() and faux[0].upper() + faux[1:] != juste[0].upper() + juste[1:]:
                paires.append((faux[0].upper() + faux[1:], juste[0].upper() + juste[1:]))
            for f, j in paires:
                regles[jeu].append((re.compile(f"(?:(?<![{LETTRE}])|(?<=\\\\n)|(?<=<k)){re.escape(f)}(?![{LETTRE}])"), j, f))
    return regles


def corrige(s, regles, compte):
    for motif, juste, faux in regles:
        s, n = motif.subn(juste, s)
        if n:
            compte[faux] = compte.get(faux, 0) + n
    return s


def decode(s):
    return re.sub(r"\{([89a-f][0-9a-f])\}", lambda m: bytes([int(m.group(1), 16)]).decode("cp1252"), s)


def encode(s):
    return "".join(f"{{{c.encode('cp1252')[0]:02x}}}" if "\xa0" <= c <= "\xff" or c in "œŒ" else c for c in s)


def main():
    essai = "--essai" in sys.argv
    regles = liste()
    total = {}
    for jeu, rs in regles.items():
        compte, fichiers = {}, 0
        base = os.path.join(RACINE, "traductions", f"{jeu}-fr")
        for f in glob.glob(os.path.join(base, "**", "*.csv"), recursive=True):
            rel = os.path.relpath(f, base).replace("\\", "/")
            with open(f, "rb") as h:
                brut = h.read()
            bom = brut.startswith(b"\xef\xbb\xbf")
            fin = "\r\n" if b"\r\n" in brut else "\n"
            with open(f, encoding="utf-8-sig", newline="") as h:
                lecteur = csv.DictReader(h)
                champs, lignes = lecteur.fieldnames, list(lecteur)
            code = jeu == "x3" and rel.startswith("tables/")
            change = False
            for r in lignes:
                cols = ["text"] if "text" in champs else [c for c in champs if c != "id" and not c.startswith("[")]
                for c in cols:
                    v = r.get(c) or ""
                    w = corrige(decode(v) if code else v, rs, compte)
                    if code:
                        w = encode(w)
                    if w != v:
                        r[c], change = w, True
            if change:
                fichiers += 1
                if not essai:
                    with open(f, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as h:
                        e = csv.DictWriter(h, champs, lineterminator=fin)
                        e.writeheader()
                        e.writerows(lignes)
        for f in glob.glob(os.path.join(RACINE, "tools", f"{jeu}_trad", "*.txt")):
            with open(f, encoding="utf-8", newline="") as h:
                v = h.read()
            w = corrige(v, rs, compte)
            if w != v:
                fichiers += 1
                if not essai:
                    with open(f, "w", encoding="utf-8", newline="") as h:
                        h.write(w)
        n = sum(compte.values())
        absents = [f for i, (_, _, f) in enumerate(rs) if f not in compte
                   and not (i > 0 and rs[i - 1][2].lower() == f.lower() and rs[i - 1][2] in compte)
                   and not (i + 1 < len(rs) and rs[i + 1][2].lower() == f.lower() and rs[i + 1][2] in compte)]
        print(f"{jeu} : {n} corrections dans {fichiers} fichiers" + (f" ; introuvables : {', '.join(absents)}" if absents else ""))
        total[jeu] = compte
    return total


if __name__ == "__main__":
    main()
