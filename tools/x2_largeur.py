"""Largeur d'un texte de l'Episode II dans la police proportionnelle, comme le jeu la calcule.

Même calcul que xgl_font.c (x2_xglFontGetStringWidth2 et le tracé) : un caractère ASCII passe par
x2_asciiEucTable, son code EUC donne l'indice du glyphe, et le glyphe avance de droite - gauche + 1
d'après la table de largeurs de font1.us (384 mots à 0x78040, gauche + 1 et droite - 1 stockés).
L'espace (glyphe 0) n'a pas de bornes : il avance de la largeur par défaut + 1 (ESPACE).

Les lettres de nos mods (LETTERS, sur a4a6 et suivants) prennent les colonnes encrées de leur dessin
dans traductions/x2-fr/text/glyphs/font1.txt (« width auto »), plus une colonne de chaque côté.

La table d'origine est lue une fois dans work/x2-font1-largeurs.bin, extraite du disque NTSC-U par
« python tools/x2_largeur.py extrait ».
"""
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "work/x2-font1-largeurs.bin"
GLYPHES = ROOT / "traductions/x2-fr/text/glyphs/font1.txt"
DECALAGE = 0x78040
# largeur par défaut + 1, mesurée sur une capture du jeu (fenêtre d'aide des combats)
ESPACE = 5
# icône &NN des fenêtres d'aide (case de l'icône et blanc qui la suit), mesurée de même
ICONE = 31
# codes EUC des caractères 0x20-0x7f (x2_asciiEucTable de xgl_font.c)
ASCII = [41377, 41386, 41417, 41460, 41456, 41459, 41461, 41415, 41418, 41419, 41462, 41436, 41380, 41437, 41381, 41407,
         *range(41904, 41914), 41383, 41384, 41443, 41441, 41444, 41385,
         41463, *range(41921, 41947), 41422, 41455, 41423, 41392, 41394,
         41414, *range(41953, 41979), 41424, 41411, 41425, 41409, 41377]


def extrait():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([ROOT / "bin/zmod.exe", "extract", "--game", "x2", "--data-dir", ROOT / "work/en/x2",
                        "--raw", "--quiet", tmp, "font1.us"], check=True)
        data = (Path(tmp) / "files/font1.us").read_bytes()
    TABLE.parent.mkdir(exist_ok=True)
    TABLE.write_bytes(data[DECALAGE:DECALAGE + 768])
    print(f"{TABLE} : 384 largeurs")


def indice(code):
    row, low = code >> 8, code & 0xFF
    if row == 0xA1:
        return low - 0xA1
    if row == 0xA2:
        return {0xA0: 93, 0xE0: 108, 0xF0: 117}.get(low & 0xF0, -1) + (low & 0xF)
    if row == 0xA3:
        return {0xA0: (low & 0xF) + 128, 0xC0: (low & 0x1F) + 137, 0xE0: (low & 0x1F) + 163}.get(low & 0xE0, -1)
    if row == 0xA4:
        return low + 31
    return -1


def _bornes():
    mots = struct.unpack("<384H", TABLE.read_bytes())
    b = {}
    for i, m in enumerate(mots):
        v = (m + 0xFF) & 0xFFFF
        if v & 0xFF != 0xFF:
            b[i] = (v >> 8) - (v & 0xFF) + 1
    for m in re.finditer(r"glyph proportional ([0-9a-f]+)\nwidth auto\n((?:\|.*\|\n?)+)",
                         GLYPHES.read_text(encoding="utf-8")):
        cols = [x for l in m[2].splitlines() for x, c in enumerate(l[1:-1]) if c != " "]
        b[int(m[1], 16)] = max(cols) - min(cols) + 3  # Zohar ajoute une colonne de chaque côté
    return b


_largeurs = None
# caractères codés par zmod hors ASCII et hors LETTERS (indices de polices_hd.caracteres)
AUTRES = {c: 192 + i for i, c in enumerate("äéêÄ®")}


def glyphe(c):
    from x2_construit import LETTERS  # import ici : x2_construit importe ce module
    if c in LETTERS:
        return 197 + LETTERS.index(c)
    if c in AUTRES:
        return AUTRES[c]
    if " " <= c <= "~":
        return indice(ASCII[ord(c) - 32])
    try:
        b = c.encode("euc_jp")
        if len(b) == 2:
            return indice(b[0] << 8 | b[1])
    except UnicodeEncodeError:
        pass
    o = c.encode("cp1252", "replace")[0]
    return 128 + o if o >= 0x80 else -1


def largeur(texte):
    """Largeur d'une ligne, codes $...; retirés, icônes &NN comptées pour ICONE."""
    global _largeurs
    if _largeurs is None:
        _largeurs = _bornes()
    texte = re.sub(r"\$[a-zA-Z]+[0-9A-Fa-f,]*;", "", texte).replace("●", "")
    n = len(re.findall(r"&\d\d", texte))
    texte = re.sub(r"&\d\d ?", "", texte)
    w = n * ICONE
    for c in texte:
        if c == " ":
            w += ESPACE
        else:
            w += _largeurs.get(glyphe(c), 19)
    return w


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["extrait"]:
        extrait()
    else:
        for t in sys.argv[1:]:
            print(largeur(t), t)
