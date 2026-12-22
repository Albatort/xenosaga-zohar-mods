"""Repère les coquilles probables dans les textes français des mods.

    python tools/coquilles.py [x1|x2|x3...]    (pip install pyspellchecker)

Un mot est signalé s'il n'est ni dans le dictionnaire français, ni dans
l'anglais de la même ligne (noms propres, termes gardés), qu'il est rare dans
l'épisode (au plus 2 fois), et qu'il ressemble à un mot fréquent ou du
dictionnaire : une lettre changée, ajoutée, retirée ou inversée, ou les mêmes
lettres sans les accents. Écrit work/coquilles.txt ; rien n'est corrigé.
"""
import collections
import csv
import glob
import os
import re
import sys
import unicodedata

from spellchecker import SpellChecker

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glossaire import propre, lit, RACINE  # noqa: E402

MOT = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿŒœ]+")
LETTRES = "abcdefghijklmnopqrstuvwxyzàâäçéèêëîïôöùûüÿœ"


def sans_accents(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def voisins(w):
    coupes = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    out = set()
    for a, b in coupes:
        if b:
            out.add(a + b[1:])
        if len(b) > 1:
            out.add(a + b[1] + b[0] + b[2:])
        for c in LETTRES:
            if b:
                out.add(a + c + b[1:])
            out.add(a + c + b)
    out.discard(w)
    return out


def textes(jeu):
    base = os.path.join(RACINE, "traductions", f"{jeu}-fr")
    for f in glob.glob(os.path.join(base, "**", "*.csv"), recursive=True):
        rel = os.path.relpath(f, base).replace("\\", "/")
        en = os.path.join(RACINE, "extract", "en", jeu, rel) if rel.startswith("tables/") else None
        ang = {r["id"]: r for r in lit(en)} if en and os.path.exists(en) else {}
        for r in lit(f):
            if "text" in r:
                yield rel, r["id"], propre(r.get("original", "")), propre(r["text"])
            else:
                o = ang.get(r.get("id"), {})
                for col, v in r.items():
                    if col and col != "id" and not col.startswith("[") and v:
                        yield rel, f'{r["id"]}.{col}', propre(o.get(col, "")), propre(v)


def main():
    jeux = sys.argv[1:] or ["x1", "x2", "x3"]
    dico = SpellChecker(language="fr")
    connu = lambda w: w in dico.word_frequency.dictionary
    sortie = []
    for jeu in jeux:
        lignes = list(textes(jeu))
        freq = collections.Counter(w.lower() for *_, t in lignes for w in MOT.findall(t))
        par_cle = collections.defaultdict(list)
        for w in list(dico.word_frequency.dictionary) + [w for w, n in freq.items() if n >= 5]:
            par_cle[sans_accents(w)].append(w)
        n = 0
        for rel, ident, o, t in lignes:
            mots_en = {w.lower() for w in MOT.findall(o)}
            for w in MOT.findall(t):
                lw = w.lower()
                if len(lw) < 3 or connu(lw) or lw in mots_en or freq[lw] > 2:
                    continue
                propose = None
                accent = [v for v in par_cle.get(sans_accents(lw), []) if v != lw]
                if accent:
                    propose = max(accent, key=lambda v: freq[v] * 1000 + dico.word_frequency[v])
                    genre = "accent"
                else:
                    cands = [v for v in voisins(lw) if freq[v] >= 5 or (connu(v) and dico.word_frequency[v] > 50)]
                    if cands:
                        propose = max(cands, key=lambda v: freq[v] * 1000 + dico.word_frequency[v])
                        genre = "lettre"
                if propose:
                    n += 1
                    i = t.find(w)
                    extrait = t[max(0, i - 35): i + len(w) + 35]
                    sortie.append(f"{jeu}\t{genre}\t{w}\t{propose}\t{rel}\t{ident}\t…{extrait}…")
        print(f"{jeu} : {len(lignes)} textes, {n} mots suspects")
    os.makedirs(os.path.join(RACINE, "work"), exist_ok=True)
    with open(os.path.join(RACINE, "work", "coquilles.txt"), "w", encoding="utf-8") as h:
        h.write("\n".join(sortie) + "\n")
    print("-> work/coquilles.txt")


if __name__ == "__main__":
    main()
