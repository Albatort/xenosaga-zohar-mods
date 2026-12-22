"""Première version du glossaire commun aux trois épisodes.

    python tools/glossaire.py

Rassemble, pour x1, x2 et x3, les paires anglais -> français déjà présentes
dans traductions/ :

- noms des tables (colonnes `name`), appariés par id avec extract/en/<jeu>/tables ;
- textes courts des menus et du programme (une ligne, au plus 4 mots) ;
- locuteurs `[Nom]` des dialogues ;
- termes récurrents des dialogues (mots ou suites de mots en capitales) : pour
  chacun, on regarde si le français garde le terme, sinon on cherche le mot
  français le plus associé aux répliques qui le contiennent.

Écrit traductions/glossaire.csv (colonnes : anglais, catégorie, x1, x2, x3,
retenu, statut, note) et work/glossaire-divergences.txt. Le statut vaut
`commun` (même français partout où le terme existe), `divergent`, ou
`variantes` (plusieurs français dans un même épisode). `retenu` est prérempli
quand le choix est évident ; c'est la colonne à corriger à la main.

Un choix fait à la main (colonne `retenu`, avec une note qui commence par « choix ») est gardé
d'un passage à l'autre ; les autres valeurs de `retenu` sont recalculées. Le script ne réécrit pas
existant : on peut le relancer après avoir fait des choix.
"""
import collections
import csv
import glob
import os
import re
import unicodedata

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JEUX = ["x1", "x2", "x3"]
SORTIE = os.path.join(RACINE, "traductions", "glossaire.csv")
RAPPORT = os.path.join(RACINE, "work", "glossaire-divergences.txt")


def lit(f):
    with open(f, encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h))


def propre(s):
    """Texte lisible : accents {e9} décodés, codes et balises retirés."""
    s = re.sub(r"\{([0-9a-f]{2})\}", lambda m: bytes([int(m.group(1), 16)]).decode("cp1252", "replace")
               if int(m.group(1), 16) >= 0x80 else "", s)
    s = re.sub(r"\{[^}]*\}", "", s)
    s = re.sub(r"/\[[^\]]*\]", " ", s)           # x1 : /[waitkey(64)]...
    s = re.sub(r"<[^>]*>", "", s)                 # x3 : <f>, <w20>...
    s = re.sub(r"\$[a-z]+[^;\s]*;", "", s)   # x2 : $zoom13; $col...;
    s = s.replace("\\n", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", s).strip()


def cle(s):
    s = unicodedata.normalize("NFD", s.casefold())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# --- 1. noms ---------------------------------------------------------------

def noms_tables(jeu, ajoute):
    base = os.path.join(RACINE, "traductions", f"{jeu}-fr", "tables")
    for f in glob.glob(os.path.join(base, "**", "*.csv"), recursive=True):
        rel = os.path.relpath(f, base)
        en = os.path.join(RACINE, "extract", "en", jeu, "tables", rel)
        if not os.path.exists(en):
            continue
        ang = {r["id"]: r for r in lit(en)}
        cat = os.path.splitext(os.path.basename(f))[0]
        for r in lit(f):
            o = ang.get(r.get("id"))
            if not o:
                continue
            for col, v in r.items():
                if col and "name" in col and not col.startswith("[") and col in o:
                    a, t = propre(o[col]), propre(v)
                    if a and t:
                        ajoute(jeu, cat, a, t)


COURT = re.compile(r"^[A-Z0-9][^%.!?:;]{0,40}$")


def noms_textes(jeu, ajoute):
    base = os.path.join(RACINE, "traductions", f"{jeu}-fr", "text")
    for f in glob.glob(os.path.join(base, "**", "*.csv"), recursive=True):
        rel = os.path.relpath(f, base).replace("\\", "/")
        if rel.split("/")[0] in ("scenes", "battles", "captions", "narration"):
            continue
        cat = os.path.splitext(os.path.basename(f))[0]
        for r in lit(f):
            o, t = r.get("original", ""), r.get("text", "")
            if "\n" in o or "\\n" in o:
                continue
            a, t = propre(o), propre(t)
            if a and t and COURT.match(a) and len(a.split()) <= 4:
                ajoute(jeu, cat, a, t)


# --- 2. dialogues ----------------------------------------------------------

def repliques(jeu):
    base = os.path.join(RACINE, "traductions", f"{jeu}-fr", "text")
    for dossier in ("scenes", "battles", "captions", "narration"):
        for f in glob.glob(os.path.join(base, dossier, "**", "*.csv"), recursive=True):
            for r in lit(f):
                o, t = r.get("original", ""), r.get("text", "")
                if o and t:
                    yield o, t


LOCUTEUR = re.compile(r"^\s*\[([^\]]{1,30})\]")
# Suite de mots en capitales (au moins une capitale par mot), y compris U.R.T.V., KOS-MOS, Song of Nephilim.
TERME = re.compile(r"(?<![\w.])((?:[A-Z][\w'.\-]*[\w.])(?:\s+(?:of|the|de)\s+[A-Z][\w'.\-]*\w|\s+[A-Z][\w'.\-]*[\w.])*)")
COURANTS = set("""I I'm I'll I've I'd It It's What Why How Who Where When Is Are Was Were Do Does Did Don't Can Can't
The A An This That These Those There Here He She We You They His Her Our Your Their My Me Him Them Us Its
And But Or So If Then Now Well Yes No Not Oh Ah Uh Um Hey Huh Hmm Wait Okay OK Right Just Please Thank Thanks
Let Let's Come Go Get Look Stop Sorry Good Great See Hold Take Make Tell Give Keep Run Help Ugh Whoa Wow Damn
Mr Mr. Ms. Mrs. Dr. Sir Miss Captain Chief Lady Master Commander Professor Doctor Brother Sister Big All One Two
Everyone Something Nothing Anything Maybe Still Even Because After Before While With Without For From In On At
To By Of As Some Any Every Each Our Hello Bye Goodbye Huh? Very Too Such Also Only Never Always Ever Again
""".split())


def termes(jeux_rep):
    """Termes en capitales trouvés en milieu de phrase dans au moins deux répliques."""
    comptes = collections.Counter()
    for jeu, reps in jeux_rep.items():
        vus = collections.Counter()
        for o, _ in reps:
            o = LOCUTEUR.sub("", propre(o))
            for m in TERME.finditer(o):
                avant = o[:m.start()].rstrip()
                if not avant or avant[-1] in ".!?\"'…-:":
                    continue            # début de phrase : capitale non significative
                t = re.sub(r"'s?$", "", m.group(1).rstrip("."))
                if "'" in t or "..." in t:
                    continue
                mots = t.split()
                while mots and mots[0] in COURANTS:
                    mots = mots[1:]
                if not mots:
                    continue
                vus[" ".join(mots)] += 1
        for t, n in vus.items():
            comptes[(t, jeu)] = n
    return comptes


VIDES = set(cle(w) for w in """le la les l' de du des d' un une et en à au aux que qu' qui il elle ils elles tu vous je j' nous
on est es sont pas ne n' ce c' se s' sa son ses mon ma mes ton ta tes leur leurs pour par sur dans avec mais ou oui non
oh ah hein hmm euh y a as ai ça ca cette cet ces plus très tout tous toute bien même comme si alors quoi
""".split())

MOT_FR = re.compile(r"[A-Za-zÀ-ÿŒœ0-9][\wÀ-ÿŒœ'.\-]*[\wÀ-ÿŒœ.]|[A-Za-zÀ-ÿ]")


def associe(terme, reps, fond):
    """(français retenu, part des répliques qui le contiennent, n répliques)."""
    k = cle(terme)
    motif = re.compile(r"(?<!\w)" + re.escape(terme) + r"(?!\w)")
    lignes = [(po, propre(t)) for o, t in reps for po in [propre(o)] if motif.search(po)]
    if not lignes:
        return None
    n = len(lignes)
    garde = sum(1 for _, t in lignes if k in cle(t))
    if garde / n >= 0.6:
        return terme, garde / n, n
    # mots et paires de mots français les plus liés aux répliques du terme
    c = collections.Counter()
    for _, t in lignes:
        mots = MOT_FR.findall(t)
        vus = set()
        for i, w in enumerate(mots):
            vus.add(w)
            if i + 1 < len(mots):
                vus.add(w + " " + mots[i + 1])
        c.update(vus)
    meilleur, score = None, 0
    for w, x in c.items():
        if x < 2 and n > 1:
            continue
        ws = [cle(v.rstrip(".")) for v in w.split()]
        if any(v in VIDES or len(v) < 2 for v in ws[:1] + ws[-1:]):
            continue
        lift = x / n - fond.get(cle(w), 0)
        if not w[0].isupper():
            lift *= 0.5
        if " " in w:
            lift *= 1.05
        if lift > score:
            meilleur, score = w, lift
    if not meilleur:
        return "?", 0, n
    return meilleur.rstrip("."), c[meilleur] / n, n


def frequences(reps):
    c = collections.Counter()
    for _, t in reps:
        mots = MOT_FR.findall(propre(t))
        vus = set(cle(w) for w in mots) | set(cle(a + " " + b) for a, b in zip(mots, mots[1:]))
        c.update(vus)
    n = max(1, len(reps))
    return {w: x / n for w, x in c.items()}


# --- 3. assemblage ---------------------------------------------------------

def main():
    entrees = collections.OrderedDict()   # cle anglais -> {anglais, cats, jeu: Counter}

    def ajoute(jeu, cat, a, t):
        e = entrees.setdefault(cle(a), {"anglais": a, "cats": collections.Counter(), **{j: collections.Counter() for j in JEUX}})
        e["cats"][cat] += 1
        e[jeu][t] += 1

    reps = {}
    for jeu in JEUX:
        noms_tables(jeu, ajoute)
        noms_textes(jeu, ajoute)
        reps[jeu] = list(repliques(jeu))
        for o, t in reps[jeu]:
            a, b = LOCUTEUR.match(o), LOCUTEUR.match(t)
            if a and b:
                ajoute(jeu, "personnage", a.group(1).strip(), b.group(1).strip())

    # termes des dialogues
    comptes = termes(reps)
    tot = collections.Counter()
    for (t, j), n in comptes.items():
        tot[t] += n
    fonds = {j: frequences(reps[j]) for j in JEUX}
    dialogue = 0
    for t, n in tot.items():
        jeux = [j for j in JEUX if comptes.get((t, j))]
        if n < 4 or (len(jeux) < 2 and n < 8):
            continue
        k = cle(t)
        nouveau = k not in entrees
        for j in jeux:
            r = associe(t, reps[j], fonds[j])
            if not r:
                continue
            fr, part, nr = r
            if nouveau:
                e = entrees.setdefault(k, {"anglais": t, "cats": collections.Counter(), **{x: collections.Counter() for x in JEUX}})
                e["cats"]["dialogue"] += nr
                e[j][fr] += nr
                e.setdefault("parts", {})[j] = part
        if nouveau and k in entrees:
            dialogue += 1

    # ancien fichier : colonnes retenu et note conservées
    anciens = {}
    if os.path.exists(SORTIE):
        for r in lit(SORTIE):
            anciens[cle(r["anglais"])] = r

    lignes, div = [], []
    for k, e in entrees.items():
        par_jeu = {}
        for j in JEUX:
            if e[j]:
                par_jeu[j] = e[j].most_common()
        if not par_jeu:
            continue
        cles_fr = {cle(v) for j in par_jeu for v, _ in par_jeu[j]}
        variantes = any(len({cle(v) for v, _ in par_jeu[j]}) > 1 for j in par_jeu)
        firsts = {cle(par_jeu[j][0][0]) for j in par_jeu}
        if len(cles_fr) == 1:
            statut = "commun"
        elif len(firsts) > 1:
            statut = "divergent"
        else:
            statut = "variantes"
        cat = e["cats"].most_common(1)[0][0]
        cellule = {j: " | ".join(f"{v}" + (f" ({n})" if len(par_jeu[j]) > 1 else "") for v, n in par_jeu[j][:4])
                   for j in par_jeu}
        note = ""
        if "parts" in e:
            note = "dialogues : " + ", ".join(f"{j} {int(p * 100)} %" for j, p in e["parts"].items())
        retenu = par_jeu[next(iter(par_jeu))][0][0] if statut == "commun" else ""
        a = anciens.get(k)
        if a and a.get("retenu") and a.get("note", "").startswith("choix"):
            retenu = a["retenu"]     # choix fait à la main : gardé
        if a and a.get("note") and not a["note"].startswith("dialogues"):
            note = a["note"]
        ligne = {"anglais": e["anglais"], "catégorie": cat, **{j: cellule.get(j, "") for j in JEUX},
                 "retenu": retenu, "statut": statut, "note": note}
        lignes.append(ligne)
        if statut != "commun":
            div.append(ligne)

    ordre = {"personnage": 0, "dialogue": 1}
    lignes.sort(key=lambda r: (ordre.get(r["catégorie"], 2), r["catégorie"], cle(r["anglais"])))
    with open(SORTIE, "w", encoding="utf-8-sig", newline="") as h:
        w = csv.DictWriter(h, ["anglais", "catégorie", *JEUX, "retenu", "statut", "note"])
        w.writeheader()
        w.writerows(lignes)

    os.makedirs(os.path.dirname(RAPPORT), exist_ok=True)
    plusieurs = [r for r in div if sum(1 for j in JEUX if r[j]) > 1 and r["statut"] == "divergent"]
    with open(RAPPORT, "w", encoding="utf-8") as h:
        for titre, rs in (("Divergences entre épisodes", plusieurs),
                          ("Variantes dans un même épisode", [r for r in div if r not in plusieurs])):
            h.write(f"== {titre} ({len(rs)})\n")
            for r in sorted(rs, key=lambda r: (r["catégorie"], cle(r["anglais"]))):
                h.write(f"[{r['catégorie']}] {r['anglais']}\n")
                for j in JEUX:
                    if r[j]:
                        h.write(f"    {j}: {r[j]}\n")
            h.write("\n")

    stat = collections.Counter(r["statut"] for r in lignes)
    multi = sum(1 for r in lignes if sum(1 for j in JEUX if r[j]) > 1)
    print(f"{len(lignes)} entrées ({dialogue} venues des dialogues), {multi} présentes dans plusieurs épisodes")
    print(f"  commun {stat['commun']}, divergent {stat['divergent']} (dont {len(plusieurs)} entre épisodes), "
          f"variantes {stat['variantes']}")
    par_cat = collections.Counter(r["catégorie"] for r in plusieurs)
    print("  divergences entre épisodes par catégorie :", ", ".join(f"{c} {n}" for c, n in par_cat.most_common()))
    print(f"-> {os.path.relpath(SORTIE, RACINE)}, {os.path.relpath(RAPPORT, RACINE)}")


if __name__ == "__main__":
    main()
