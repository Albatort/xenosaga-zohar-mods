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

ROOT = Path(__file__).resolve().parent.parent
LETTERS = "ÀÂÇÈÉÊËÎÏÔÙÛÜÖßàâçèëîïôùûüöÿñÑ«»°·¡¿£§²"
BROKEN = re.compile("[£¥§-¬¯-ÿ]")
FINE = "éêäÄ®×"
CELLS = ROOT / "vendor/project-zohar/games/x2/convert/x2_text_cells.inc"
# dessinés avec les bandes de capitales, via un tableau que x2_bandes ne voit pas
STRIPS = {"battle_result_title", "map_list_title_text", "extra_title_text", "save_slot_no_data_text",
          "save_slot_time_label_text", "save_slot_level_label_text", "ysegf_no_data_shadow_text"}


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
