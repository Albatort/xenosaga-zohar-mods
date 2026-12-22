"""Index alphabétique de la base de données de x3, classé sur les noms français.

Usage : python tools/x3_index.py

`mnu/us/DBC2.bin` range les entrées par lettre (une banque par lettre, puis « Number », « Story »,
« Tutorial »). Une banque est une suite de fiches DBF de 208 octets ; chaque fiche porte son numéro
d'entrée (mot 1), qui indexe les drapeaux de déblocage et les liens : on peut donc déplacer les fiches
d'une banque à l'autre. Les textes suivent la dernière fiche, qui n'a que ses 50 mots ; les mots 3 (titre de banque), 5 (nom) et 9 à
14 (résumés et textes des trois niveaux) sont leurs décalages depuis le début du bloc.

Le script lit le fichier d'origine (work/brut/x3-en/mnu/us/DBC2.bin, tiré du disque par
tools/iso_fichiers.py), y met les textes de traductions/x3-fr/text/database/DBC2.csv, reclasse les
banques de lettres sur le nom français et écrit traductions/x3-fr/files/mnu/us/DBC2.bin. « Story » et
« Tutorial » gardent leur ordre. x3_construit.py retire alors DBC2.csv du mod : le fichier le remplace.

Codage : ASCII tel quel, les signes que l'anglais écrit en paires EUC (Ⅱ, ○...) comme lui, le reste
en cp1252 (comme les accents de Noug), à défaut en EUC-JIS-2004.
"""
import csv
import re
import struct
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "work/brut/x3-en/mnu/us/DBC2.bin"
CSV = ROOT / "traductions/x3-fr/text/database/DBC2.csv"
OUT = ROOT / "traductions/x3-fr/files/mnu/us/DBC2.bin"
ROOM = 0x80000
REC, WORDS = 208, 50  # 50 mots, puis 8 octets 0x90 avant la fiche suivante
TEXT_WORDS = (3, 5, 9, 10, 11, 12, 13, 14)
CHIFFRES = "Chiffres"


def cstr(b, o):
    return b[o:b.index(0, o)]


def lire(d):
    n = struct.unpack_from("<I", d, 0)[0]
    blocs = []
    for i in range(n):
        o, s = struct.unpack_from("<II", d, 4 + 8 * i)
        b = d[o:o + s]
        fiches, r = [], 0
        while b[REC * r:REC * r + 3] == b"DBF":
            w = list(struct.unpack_from(f"<{WORDS}i", b, REC * r))
            t = {k: cstr(b, w[k]) for k in TEXT_WORDS if w[k] > 0}
            fiches.append({"w": w, "t": t, "id": (i, r)})
            r += 1
        blocs.append(fiches)
    return blocs


def decode(b):
    """Lecture approchée, seulement pour apprendre le codage des signes de l'anglais."""
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if c >= 0xA1 and i + 1 < len(b) and b[i + 1] >= 0xA1:
            try:
                out.append(b[i:i + 2].decode("euc_jis_2004"))
                i += 2
                continue
            except UnicodeDecodeError:
                pass
        out.append(bytes([c]).decode("cp1252", "replace"))
        i += 1
    return "".join(out)


def appris(blocs, lignes):
    """Signes non ASCII de l'anglais -> octets, en comparant le fichier à la colonne original."""
    m = {}
    for bl in blocs:
        for f in bl:
            for k, raw in f["t"].items():
                row = lignes.get(f"DBC2:{f['id'][0]}:{f['id'][1]}.{k}")
                if row is None or decode(raw) != row["original"]:
                    continue
                i = 0
                while i < len(raw):
                    c = raw[i]
                    if c >= 0xA1 and i + 1 < len(raw) and raw[i + 1] >= 0xA1:
                        try:
                            m[raw[i:i + 2].decode("euc_jis_2004")] = raw[i:i + 2]
                            i += 2
                            continue
                        except UnicodeDecodeError:
                            pass
                    i += 1
    return m


def encode(s, signes):
    out = bytearray()
    for ch in s:
        if ord(ch) < 0x80:
            out.append(ord(ch))
        elif ch in signes:
            out += signes[ch]
        else:
            try:
                out += ch.encode("cp1252")
            except UnicodeEncodeError:
                out += ch.encode("euc_jis_2004")
    return bytes(out)


def cle(nom):
    s = unicodedata.normalize("NFD", nom.replace("œ", "oe").replace("Œ", "OE"))
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    s = re.sub(r"[^0-9A-Z]", "", s)
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)], nom


def lettre(nom):
    k = cle(nom)[0]
    premier = "".join(str(x) for x in k)[:1]
    return premier if premier.isalpha() else CHIFFRES


def construire(banques):
    """banques : [(titre en octets, [fiches])] -> fichier."""
    blocs = []
    for titre, fiches in banques:
        textes, pos = {}, REC * (len(fiches) - 1) + 4 * WORDS
        corps = bytearray()

        def place(b):
            nonlocal pos
            if b not in textes:
                textes[b] = pos
                corps.extend(b + b"\0")
                pos += len(b) + 1
            return textes[b]

        tete = bytearray()
        for j, f in enumerate(fiches):
            w = list(f["w"])
            for k in TEXT_WORDS:
                if k == 3:
                    w[k] = place(titre)
                elif k in f["t"]:
                    w[k] = place(f["t"][k])
            if j:
                tete += b"\x90" * (REC - 4 * WORDS)
            tete += struct.pack(f"<{WORDS}i", *w)
        blocs.append(bytes(tete + corps))
    n = len(blocs)
    tete = 4 + 8 * n
    o = (tete + 15) // 16 * 16
    out = bytearray(struct.pack("<I", n))
    places = []
    for b in blocs:
        places.append(o)
        o = (o + len(b) + 15) // 16 * 16
    for p, b in zip(places, blocs):
        out += struct.pack("<II", p, len(b))
    for p, b in zip(places, blocs):
        out += b"\x90" * (p - len(out)) + b
    return bytes(out)


def main():
    d = SRC.read_bytes()
    blocs = lire(d)
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        lignes = {r["id"]: r for r in csv.DictReader(f)}
    signes = appris(blocs, lignes)
    titres = [decode(bl[0]["t"][3]) for bl in blocs]
    fixes = [i for i, t in enumerate(titres) if t in ("Story", "Tutorial")]
    if len(fixes) != 2 or fixes != [len(blocs) - 2, len(blocs) - 1]:
        sys.exit(f"banques inattendues : {titres}")

    # Textes français : la ligne du CSV qui nomme le mot, ou celle du même texte anglais dans le bloc.
    par_original = {}
    for r in lignes.values():
        if r["text"] and r["text"] != r["original"]:
            par_original.setdefault(r["original"], r["text"])
    manque = 0
    for bl in blocs:
        for f in bl:
            for k, raw in list(f["t"].items()):
                r = lignes.get(f"DBC2:{f['id'][0]}:{f['id'][1]}.{k}")
                anglais = r["original"] if r else decode(raw)
                fr = (r["text"] if r and r["text"] else None) or par_original.get(anglais)
                if fr is None or fr == anglais:
                    if k == 5 and anglais != "-1":
                        manque += 1
                    continue
                f["t"][k] = encode(fr, signes)
                f["fr" + str(k)] = fr
            f["nom"] = f.get("fr5") or decode(f["t"].get(5, b""))

    groupes = {}
    for bl in blocs[:-2]:
        for f in bl:
            groupes.setdefault(lettre(f["nom"]), []).append(f)
    ordre = sorted(k for k in groupes if k != CHIFFRES) + ([CHIFFRES] if CHIFFRES in groupes else [])
    banques = [(encode(k, signes), sorted(groupes[k], key=lambda f: cle(f["nom"]))) for k in ordre]
    for i in fixes:
        titre_fr = lignes.get(f"DBC2:{i}:0.3", {}).get("text") or titres[i]
        banques.append((encode(titre_fr, signes), blocs[i]))

    out = construire(banques)
    if len(out) > ROOM:
        sys.exit(f"{len(out)} octets : plus que les {ROOM} de la mémoire du jeu")
    total = sum(len(b) for _, b in banques)
    if total != sum(len(b) for b in blocs):
        sys.exit("des fiches ont été perdues")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(out)
    print(f"{OUT.relative_to(ROOT)} : {len(out)} octets, {len(banques)} banques, {total} fiches,"
          f" {manque} noms restés en anglais")
    for (t, fs) in banques:
        print(f"  {t.decode('cp1252'):9} {len(fs):3}  {fs[0]['nom']} ... {fs[-1]['nom']}")


if __name__ == "__main__":
    main()
