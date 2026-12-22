"""Applique le glossaire aux mods de x1 et x3 (x2, traduction officielle, sert de référence).

    python tools/glossaire_applique.py [--essai]

1. Remplit la colonne `retenu` de traductions/glossaire.csv là où elle est vide, pour les noms
   (objets, techniques, éthers, ennemis, lieux, personnages, base de données) : la traduction de
   x2 si elle existe, sinon la traduction française la plus fréquente. Les libellés d'interface
   (menus, options) et les termes devinés dans les dialogues ne sont pas touchés. Une valeur déjà
   écrite dans `retenu` est gardée : c'est là qu'on corrige un choix.
2. Dans traductions/x1-fr et x3-fr, donne aux noms des tables et des textes de menu leur forme
   retenue (appariés par l'anglais).
3. Remplace dans tous les textes (dialogues, descriptions, base de données) les anciennes formes
   par la forme retenue, ainsi que les noms anglais de tools/x3_trad/noms.txt et les termes de
   TERMES (Boost -> Turbo). Une ancienne forme d'un seul mot n'est remplacée dans les textes que
   si ce n'est pas un mot français courant.

Les sources de tools/x1_trad et tools/x3_trad (côté français) sont corrigées aussi : relancer
ensuite x3_base.py et x1_pages.py, qui replient les textes, puis ce script, puis x3_index.py.
À relancer après x*_importe, x*_complete et coquilles_corrige.
"""
import collections
import csv
import glob
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glossaire import RACINE, cle, lit, propre  # noqa: E402

GLOSSAIRE = os.path.join(RACINE, "traductions", "glossaire.csv")
NOMS = {"items", "key_items", "ethers", "enemies", "armour", "skills", "event-items", "accessories",
        "weapons", "good_statuses", "bad_statuses", "battle", "DBC", "Location", "plugins", "personnage"}
# Exceptions à la règle « x2 d'abord » (décidées, voir CLAUDE.md).
EXCEPTIONS = {"swimsuit": "Maillot de bain", "u-tic soldier a": "Soldat U-TIC A",
              "u-tic soldier b": "Soldat U-TIC B", "u-tic soldier": "Soldat de l'U-TIC",
              "refresh": "Récupération",          # comme Refresh L/H de x2
              "guard": "Garde",                   # x2 : Parade seule, mais Garde poison, Garde... ailleurs
              "power kick": "Coup de pied puissant"}
# Libellés d'interface rangés parmi les noms : laissés à chaque épisode.
IGNORES = {"start", "near", "caution", "warning", "ether list", "evs (environmental simulator)"}


def sans_accents_x1():
    """Noms anglais des sections de tools/x1_trad/battle.txt écrites dans la police sans accents."""
    noms, dedans = set(), False
    with open(os.path.join(RACINE, "tools", "x1_trad", "battle.txt"), encoding="utf-8") as h:
        for ligne in h:
            if ligne.startswith("## "):
                dedans = "sans accents" in ligne
            elif dedans and " = " in ligne:
                noms.add(cle(ligne.split(" = ", 1)[0].strip()))
    return noms
# Termes du système de jeu, remplacés dans tous les textes de l'épisode.
TERMES = {"x1": [("Boost", "Turbo"), ("boost", "turbo"), ("BOOST", "TURBO")],
          "x3": [("Boost", "Turbo"), ("boost", "turbo"), ("BOOST", "TURBO")]}
LETTRE = "A-Za-zÀ-ÖØ-öø-ÿŒœ0-9"


def valeurs(cellule):
    """« A (3) | B (1) » -> [(A, 3), (B, 1)]."""
    out = []
    for v in cellule.split(" | ") if cellule else []:
        m = re.match(r"^(.*?)(?: \((\d+)\))?$", v)
        out.append((m.group(1), int(m.group(2) or 1)))
    return out


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def remplit(lignes):
    n = 0
    for r in lignes:
        if r["retenu"] or r["catégorie"] not in NOMS or cle(r["anglais"]) in IGNORES:
            continue
        if r["catégorie"] == "personnage" and (r["statut"] != "divergent" or not r["x2"]):
            continue
        if cle(r["anglais"]) in EXCEPTIONS:
            r["retenu"], r["note"] = EXCEPTIONS[cle(r["anglais"])], "choix : exception à la règle x2"
            n += 1
            continue
        x2 = valeurs(r["x2"])
        if r["statut"] == "commun":
            r["retenu"] = r["retenu"] or next(v for j in ("x2", "x1", "x3") for v, _ in valeurs(r[j]))
        elif x2:
            r["retenu"] = x2[0][0]
        else:
            c = collections.Counter()
            for j in ("x1", "x3"):
                for v, k in valeurs(r[j]):
                    if cle(v) != cle(r["anglais"]):
                        c[v] += k
            if not c:
                continue
            r["retenu"] = c.most_common(1)[0][0]
        n += 1
    return n


def noms_x3():
    paires, table = [], None
    with open(os.path.join(RACINE, "tools", "x3_trad", "noms.txt"), encoding="utf-8") as h:
        for ligne in h:
            ligne = ligne.strip()
            if not ligne or ligne.startswith("##") or ligne.startswith("@") or ligne.startswith("#"):
                continue
            a, f = (s.strip() for s in ligne.split(" = ", 1))
            if cle(a) != cle(f):
                paires.append((a, f))
    return paires


def decode(s):
    return re.sub(r"\{([89a-f][0-9a-f])\}", lambda m: bytes([int(m.group(1), 16)]).decode("cp1252"), s)


def encode(s):
    return "".join(f"{{{c.encode('cp1252')[0]:02x}}}" if "\xa0" <= c <= "\xff" or c in "œŒ" else c for c in s)


def remplacements(jeu, lignes, francais):
    """Paires (ancien, nouveau) pour les textes de l'épisode, les plus longues d'abord."""
    paires = {}
    for r in lignes:
        if not r["retenu"] or r["catégorie"] not in NOMS or cle(r["anglais"]) in IGNORES:
            continue
        if r["statut"] == "variantes":
            continue        # formes d'un même épisode (article, majuscules) : leur contexte décide
        for v, _ in valeurs(r[jeu]):
            if v == r["retenu"] or len(v) < 4:
                continue
            if cle(r["retenu"]) in cle(v) or cle(v) in cle(r["retenu"]):
                continue    # simple ajout ou retrait d'article, de numéro...
            un_mot = " " not in v
            if un_mot and (v.lower() in francais or sans_accents(v.lower()) in francais):
                continue
            if un_mot and cle(v) == cle(r["anglais"]) and v.lower() in francais:
                continue
            paires[v] = r["retenu"]
    if jeu == "x3":
        for a, f in noms_x3():
            if " " not in a and (a.lower() in francais or len(a) < 4):
                continue
            paires.setdefault(a, f)
    for a, f in TERMES.get(jeu, []):
        paires.setdefault(a, f)
    return [(re.compile(f"(?:(?<![{LETTRE}])|(?<=\\\\n)|(?<=<k)){re.escape(a)}(?![{LETTRE}])"), f, a)
            for a, f in sorted(paires.items(), key=lambda p: -len(p[0]))]


def main():
    essai = "--essai" in sys.argv
    from spellchecker import SpellChecker
    francais = SpellChecker(language="fr").word_frequency.dictionary
    lignes = lit(GLOSSAIRE)
    n = remplit(lignes)
    if not essai:
        with open(GLOSSAIRE, "w", encoding="utf-8-sig", newline="") as h:
            w = csv.DictWriter(h, list(lignes[0].keys()))
            w.writeheader()
            w.writerows(lignes)
    print(f"glossaire : {n} choix ajoutés à la colonne retenu")
    par_anglais = {cle(r["anglais"]): r for r in lignes
                   if r["retenu"] and r["catégorie"] in NOMS and cle(r["anglais"]) not in IGNORES}
    nus = sans_accents_x1()

    for jeu in ("x1", "x3"):
        regles = remplacements(jeu, lignes, francais)
        base = os.path.join(RACINE, "traductions", f"{jeu}-fr")
        cellules, textes, fichiers = 0, collections.Counter(), 0
        for f in glob.glob(os.path.join(base, "**", "*.csv"), recursive=True):
            rel = os.path.relpath(f, base).replace("\\", "/")
            with open(f, "rb") as h:
                brut = h.read()
            fin = "\r\n" if b"\r\n" in brut else "\n"
            bom = brut.startswith(b"\xef\xbb\xbf")
            with open(f, encoding="utf-8-sig", newline="") as h:
                lecteur = csv.DictReader(h)
                champs, rows = lecteur.fieldnames, list(lecteur)
            code = jeu == "x3" and rel.startswith("tables/")
            en_path = os.path.join(RACINE, "extract", "en", jeu, rel) if rel.startswith("tables/") else None
            anglais = {r["id"]: r for r in lit(en_path)} if en_path and os.path.exists(en_path) else {}
            change = False
            for r in rows:
                cols = ["text"] if "text" in champs else [c for c in champs if c != "id" and not c.startswith("[")]
                for c in cols:
                    v = r.get(c) or ""
                    w = decode(v) if code else v
                    # 2. nom entier apparié par l'anglais
                    if "text" in champs:
                        o = r.get("original", "")
                        nom = "\n" not in o and not rel.startswith(("text/scenes", "text/captions", "text/battles"))
                        nom = nom and not (rel == "text/battle.csv" and r["id"].startswith("menu_"))
                    else:
                        o = anglais.get(r["id"], {}).get(c, "")
                        nom = "name" in c
                    g = par_anglais.get(cle(propre(o))) if nom and o else None
                    if g and cle(propre(w)) != cle(g["retenu"]) and propre(w) != "":
                        neuf = g["retenu"]
                        if jeu == "x1" and cle(propre(o)) in nus:
                            neuf = sans_accents(neuf)   # police du combat sans accents
                        if w.isupper() and not neuf.isupper():
                            neuf = neuf.upper()
                        if propre(w) == w:
                            if "--detail" in sys.argv:
                                print(f"    {jeu} {rel} {r['id']}.{c} : {w} -> {neuf}")
                            w = neuf
                            cellules += 1
                    # 3. anciennes formes dans le texte
                    for motif, neuf, ancien in regles:
                        w, k = motif.subn(neuf, w)
                        if k:
                            textes[ancien] += k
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
                        e.writerows(rows)
        # nos sources (tools/<jeu>_trad) : côté français seulement, pour que les replis suivent
        sources = 0
        for f in glob.glob(os.path.join(RACINE, "tools", f"{jeu}_trad", "*.txt")):
            if jeu == "x3" and os.path.basename(f) == "noms.txt":
                continue
            with open(f, encoding="utf-8", newline="") as h:
                v = h.read()
            out = []
            for ligne in v.split("\n"):
                if ligne.startswith(("##", "@")):
                    out.append(ligne)
                    continue
                gauche, sep, droite = ligne.partition(" = ")
                if not sep:
                    gauche, droite = "", ligne
                for motif, neuf, ancien in regles:
                    droite = motif.sub(neuf, droite)
                out.append(gauche + sep + droite)
            w = "\n".join(out)
            if w != v:
                sources += 1
                if not essai:
                    with open(f, "w", encoding="utf-8", newline="") as h:
                        h.write(w)
        print(f"{jeu} : {cellules} noms, {sum(textes.values())} remplacements dans les textes, {fichiers} fichiers,"
              f" {sources} sources")
        for a, k in textes.most_common(25):
            print(f"    {k:4}  {a}")


if __name__ == "__main__":
    main()
