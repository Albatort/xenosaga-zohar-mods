"""Construit mods/x2-<langue> depuis traductions/x2-<langue>, et vérifie les mods.

L'encodeur de Zohar 0.3.0 écrit les lettres 0xa0-0xff (sauf é ê ä Ä ®) dans la rangée a5,
que la police du jeu ne lit pas : « ¥ » parasite et mauvaise lettre. En octet simple, les routines
de menu avalent la lettre suivante. On les place donc sur les codes a4a6 et suivants, vides dans la
police, dessinés par text/glyphs/ (même ordre que LETTERS).
"""
import csv
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import x2_bandes
import x2_largeur

ROOT = Path(__file__).resolve().parent.parent
LETTERS = "ÀÂÇÈÉÊËÎÏÔÙÛÜÖßàâçèëîïôùûüöÿñÑ«»°·¡¿£§²"
BROKEN = re.compile("[£¥§-¬¯-ÿ]")
FINE = "éêäÄ®×"
CELLS = ROOT / "vendor/project-zohar/games/x2/convert/x2_text_cells.inc"
# dessinés avec les bandes de capitales, via un tableau que x2_bandes ne voit pas
STRIPS = {"battle_result_title", "map_list_title_text", "extra_title_text", "save_slot_no_data_text",
          "save_slot_time_label_text", "save_slot_level_label_text", "ysegf_no_data_shadow_text"}


# Fenêtres d'aide des combats (bibliothèques battles/*.csv dont l'anglais coupe ses lignes avec \n) :
# le jeu ne replie pas ces textes, coupés par les traducteurs européens pour une fenêtre plus large.
# Largeur visible mesurée en jeu : 443 (x2_largeur), autant que la plus longue ligne anglaise.
AIDE_LARGEUR = 443
AIDE_LIGNES = 6
COULEUR = re.compile(r"^((?:\$[a-zA-Z]+[0-9A-Fa-f,]*;)*)(.*)$", re.S)


def paragraphes(text):
    """Les paragraphes d'un texte d'aide : (gardé tel quel, ses lignes)."""
    out, cur = [], None
    for i, l in enumerate(text.split("\\n")):
        nue = COULEUR.match(l)[2]
        fixe = "  " in nue.strip()
        if cur is None or l.startswith(("$", "&", "*")) or fixe:
            cur = (fixe, [])
            out.append(cur)
        cur[1].append(l)
        # fin de ligne sans espace après une ponctuation : vraie fin de paragraphe
        if fixe or not l.endswith(" ") and l.rstrip("●").endswith((".", ":", "!", "?", "】", ">")):
            cur = None
    return out


def replie(text):
    """Replie les paragraphes dont une ligne dépasse AIDE_LARGEUR, laisse les autres."""
    lignes = []
    for fixe, p in paragraphes(text):
        if fixe or max(x2_largeur.largeur(l.rstrip(" ")) for l in p) <= AIDE_LARGEUR:
            lignes += p
            continue
        ligne, mots = "", []
        for mot in " ".join(l.strip(" ") for l in p).split(" "):
            # « 50 % », « suivants : » : la ponctuation isolée reste avec le mot d'avant
            if mots and re.fullmatch(r"[%:;!?»●.]+", mot):
                mots[-1] += " " + mot
            else:
                mots.append(mot)
        for mot in mots:
            essai = f"{ligne} {mot}" if ligne else mot
            if ligne and x2_largeur.largeur(essai) > AIDE_LARGEUR:
                lignes.append(ligne)
                ligne = mot
            else:
                ligne = essai
        lignes.append(ligne)
    return "\\n".join(lignes)


def aide(path, row, lang):
    if path.parent.name != "battles" or row.get("context") != "library entry" or "\\n" not in row["original"]:
        return
    row["text"] = replie(row["text"])
    lignes = row["text"].split("\\n")
    trop = [l for l in lignes if x2_largeur.largeur(l.rstrip(" ")) > AIDE_LARGEUR]
    if trop or len(lignes) > AIDE_LIGNES:
        print(f"x2-{lang} {row['id']} : {len(lignes)} lignes, trop large : {trop}")


def encode(text):
    if text.startswith("{jis}"):
        return text
    return BROKEN.sub(lambda m: m[0] if m[0] in FINE else "{a4 %02x}" % (0xA6 + LETTERS.index(m[0])), text)


def plain(text):
    text = text.replace("ß", "ss").replace("œ", "oe")
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def size(text):
    text = re.sub(r"\{([0-9a-f ]+)\}", lambda m: "x" * len(m[1].split()), text)
    return sum(1 if ord(c) < 128 else 2 for c in text)


def main(lang):
    src, mod = ROOT / f"traductions/x2-{lang}", ROOT / f"mods/x2-{lang}"
    shutil.rmtree(mod, ignore_errors=True)
    shutil.copytree(src, mod)
    strips = x2_bandes.ids()[0] | STRIPS
    cells = {m[0]: int(m[1]) for m in re.findall(r'\{"main", "(\w+)", (\d+)\}', CELLS.read_text(encoding="utf-8"))}
    for path in mod.rglob("*.csv"):
        with open(path, encoding="utf-8", newline="") as f:
            r = csv.DictReader(f)
            fields, rows = r.fieldnames, list(r)
        for row in rows:
            if row.get("text"):
                aide(path, row, lang)
            for c in ("text", "name", "description"):
                if row.get(c):
                    if path.name == "menus.csv" and row["id"] in strips:
                        row[c] = plain(row[c])
                    row[c] = encode(row[c])
                    # zmod laisse remplir le tableau jusqu'au dernier octet : le zéro final y manque alors
                    if path.name == "menus.csv" and size(row[c]) >= cells.get(row["id"], 1 << 20):
                        print(f"x2-{lang} {row['id']} : {row[c]!r}, {cells[row['id']] - 1} octets au plus")
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fields)
            w.writeheader()
            w.writerows(rows)
    out = subprocess.run([ROOT / "bin/zmod.exe", "check", "--game", "x2", "--data-dir", ROOT / "work/en/x2", mod],
                         capture_output=True, text=True, encoding="utf-8").stdout
    print("\n".join(line for line in out.splitlines() if not line.startswith("note")))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for path in sorted((ROOT / "traductions").glob("x2-*")):
        main(path.name[3:])
