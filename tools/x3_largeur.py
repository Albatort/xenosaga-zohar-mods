"""Largeur en pixels d'un texte de x3 dans la police proportionnelle (mnu/us/font1.bin).

D'après games/x3/src/main/xgl_font.c de Zohar : un octet ASCII passe par x3_asciiEucTable vers une
paire EUC, un octet cp1252 de 0x80 et plus va dans la rangée a9 (glyphe octet + 0x80). Les glyphes
sous 0x180 ont une largeur tirée des bornes à 0x78000 du fichier de police ; les autres 19 pixels.

Usage en module : largeur(texte) ; en ligne de commande : python tools/x3_largeur.py "texte"...
Police : work/brut/x3-en/mnu/us/font1.bin (tools/iso_fichiers.py <iso disque 1> work/brut/x3-en mnu/us/font1.bin).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "work/brut/x3-en/mnu/us/font1.bin"
SRC = ROOT / "vendor/project-zohar/games/x3/src/main/xgl_font.c"


def _table():
    s = SRC.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"x3_asciiEucTable\[128\] = \{(.*?)\};", s, re.S)
    return [int(x, 16) for x in re.findall(r"0x[0-9a-f]+", m.group(1))]


_ASCII = _table()
_SPANS = FONT.read_bytes()[0x78000:0x78400]


def _glyph(row, col):
    if row == 0xA1:
        g = col - 0xA1
        if col in (0xB9, 0xBC) or col >= 0xF9:
            g |= 0x1000
        return g
    if row == 0xA3:
        return {0xA0: (col & 0xF) + 128, 0xC0: (col & 0x1F) + 137, 0xE0: (col & 0x1F) + 163}.get(col & 0xE0, 0x1000)
    if row == 0xA9:
        return col + 256
    return 0x1000


def _width(g):
    if g >= 0x180:
        return 19
    v = (_SPANS[2 * g] | _SPANS[2 * g + 1] << 8) + 0x100
    left, right = v & 0xFF, (v >> 8) & 0xFF
    if left:
        left -= 1
    return right - left + 1


def car(c):
    """Largeur d'un caractère (str d'un caractère)."""
    b = c.encode("cp1252", errors="replace")[0]
    if b < 0x80:
        e = _ASCII[b]
        return _width(_glyph(e >> 8, e & 0xFF))
    return _width(_glyph(0xA9, (b + 0x80) & 0xFF))


def largeur(t, espace=None):
    """Largeur d'une ligne ; les balises <...> ne comptent pas, leur contenu si (mot mis en relief).

    L'espace est le glyphe 0, dont le jeu prend une largeur par défaut inconnue ici : 21 d'après la
    table, `espace` permet d'en essayer une autre."""
    t = re.sub(r"<(?:col[0-9A-Fa-f]{6}|cole|x\d+|ATR\d+|L\d|f|w\d+|l\d+|s\d+)>", "", t)
    t = t.replace("<", "").replace(">", "")
    return sum(espace if c == " " and espace is not None else car(c) for c in t)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(largeur(a), a)
