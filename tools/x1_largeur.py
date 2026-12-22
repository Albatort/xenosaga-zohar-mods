"""Largeur exacte d'un texte de l'Episode I dans la police proportionnelle font1.

Les bornes de chaque glyphe viennent de la table de data\\font1.tex (disque NTSC-U), extraite dans
work/x1-font1-largeurs.bin par « python tools/x1_largeur.py <iso> ». Même calcul que xgl_font.c.
"""
import re
import struct
import subprocess
import sys
from pathlib import Path

from x1_texte import FONT1

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "work/x1-font1-largeurs.bin"
ASCII = [41377, 53685, 53698, 53733, 53929, 53734, 53928, 53696, 53707, 53708, 53684, 53758, 53690, 53757, 53689, 53716,
         *range(41904, 41914), 53692, 53691, 53703, 53756, 53704, 53687, 53677, *range(41921, 41947), 53709, 53669,
         53710, 53720, 53715, 53722, *range(41953, 41979), 53711, 53713, 53712, 53736, 41377]
_table = TABLE.read_bytes() if TABLE.exists() else None


def euc(c):
    if c in FONT1 and c != "\0":
        v = FONT1.index(c) + 32
        return (v // 94 << 8) + v % 94 + 0xD0A1
    if " " <= c <= "~":
        return ASCII[ord(c) - 32]
    b = c.encode("euc_jp", "replace")
    return b[0] << 8 | b[-1]


def glyph(code):
    row, col = code >> 8, code & 0xFF
    if row == 0xA1:
        return {0xA1: 0x25, 0xA5: 0x0A}.get(col, -1)
    if row == 0xA3:
        return (-16, 10, 37)[(col - 0xA0) >> 5] + (col & 0x1F)
    if row >= 0xD0:
        g = (col + row * 94 - 0x4D21) & 0xFFFF
        r = ~(g >> 5) & 7
        return ((r ^ 1 if r < 2 else r) << 5) + (g & 0x1F)
    return -1


def pixels(text):
    """Largeur en pixels du jeu (écran de 512), codes de police ignorés."""
    total = 0
    for c in re.sub(r"\{[^}]*\}", "", text):
        g = glyph(euc(c))
        if g < 0:
            total += 20
            continue
        g &= 0xFF
        w = struct.unpack_from("<H", _table, g * 2)[0] + 0xFF & 0xFFFF
        total += 5 if w & 0xFF == 0xFF else (w >> 8) - (w & 0xFF) + 1  # sans bornes : largeur par défaut
    return total


def extract(iso):
    """Lit les 512 octets de la table dans l'ISO, sans rien y écrire."""
    with open(iso, "rb") as f:
        f.seek(16 * 2048)
        d = f.read(2048)
        f.seek(struct.unpack_from("<I", d, 158)[0] * 2048)
        root, o, toc = f.read(struct.unpack_from("<I", d, 166)[0]), 0, {}
        while o < len(root):
            if not root[o]:
                o = (o // 2048 + 1) * 2048
                continue
            name = root[o + 33:o + 33 + root[o + 32]].decode("latin1").split(";")[0]
            toc[name] = struct.unpack_from("<I", root, o + 2)[0], struct.unpack_from("<I", root, o + 10)[0]
            o += root[o]
        listing = subprocess.run([ROOT / "bin/zconv.exe", "list", iso], capture_output=True, text=True).stdout
        sector = next(int(x.split()[1]) for x in listing.splitlines() if x.endswith(r"data\font1.tex"))
        index = next(v[1] for k, v in toc.items() if k.endswith(".00"))
        at = sector * 2048 - index + 0x78040
        for part in sorted(k for k in toc if re.search(r"\.0[1-9]$", k)):
            lba, size = toc[part]
            if at < size:
                f.seek(lba * 2048 + at)
                TABLE.write_bytes(f.read(512))
                return
            at -= size


if __name__ == "__main__":
    extract(sys.argv[1])
