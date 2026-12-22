"""Polices de l'Episode I en haute définition : mod x1-polices-hd (indépendant de la langue).

Usage : python tools/x1_polices_hd.py [montre]

Les planches de police (data/font0.tex, font1.tex : 4 planches de 640 x 768, cases de 20 x 24, quatre
niveaux) sont extraites par
    bin/zmod extract --game x1 --data-dir work/en/x1 extract/en/x1font "data/font*.tex"
Le texte latin n'utilise que les 256 glyphes proportionnels de la planche 3 (xgl_font.c : rangée
p >> 5 à y = 672 + 24 * r, r = 0, 1, -1 ... -6, colonne (p & 31) * 20). Le script les redessine en
FACTEUR fois plus grand avec une police vectorielle, chacun dans les colonnes encrées de l'original
(le jeu ne dessine que celles-là, d'après la table du fichier) et sur la même ligne de base. Le reste
de la planche (kana, kanji, petite police) est agrandi tel quel.

Police : Jost (tools/polices/Jost.ttf, libre, licence OFL), comme pour x2 et x3. font0 (cinématiques) : Jost 700 ; ses cases échangent aigu et grave par rapport à font1 (SWAP de
x1_texte), le script dessine ce que la case montre. Ses É Ê Ë È, dessinés sans accent par l'original,
reçoivent ici leur accent. font1 (terrain, menus) : Jost 400.
(Jusqu'à la 1.1 : Arial gras et Bahnschrift étroite, polices de Windows.)

Lettres blanches seules : l'ombre (font1) et le contour (font0) sont dessinés par Zohar, derrière les
lettres depuis la 0.4.2 (la 0.4.1 dessinait l'ombre des fenêtres de dialogue par-dessus : le mod 1.0
la peignait dans la planche, avec font_shadow = false et font_margin = 3). font_margin = 2 reste : les
lettres occupent aussi les colonnes de l'ombre de l'original (2 px à droite), que la table des largeurs
du jeu ne couvre pas (sans lui, un l étroit est coupé).

Sortie : traductions/x1-polices-hd/textures/data/font{0,1}.tex/03.png, puis mods/x1-polices-hd.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from x1_largeur import euc, glyph  # noqa: E402
from x1_texte import FONT1, SWAP  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JOST = ROOT / "tools/polices/Jost.ttf"  # libre, licence OFL, comme x2-polices-hd et x3-polices-hd
SRC = ROOT / "extract/en/x1font/textures/data"
SOURCE = ROOT / "traductions/x1-polices-hd"
MOD = ROOT / "mods/x1-polices-hd"
FACTEUR = 4
ETIRE = 0.12
W, H = 20, 24

POLICES = {
    "font0.tex": dict(graisse=700, echange=True),   # cinématiques
    "font1.tex": dict(graisse=400, echange=False),  # terrain, menus
}

MOD_TOML = '''id = "x1-polices-hd"
name = "Xenosaga Episode I - HD Fonts"
version = "1.2"
game = "x1"
font_margin = 2
author = "Adaptation for Zohar; letters drawn from the Jost typeface (SIL Open Font License)"
description = "Sharper letters for the dialogue, cutscene and menu fonts (4x). Needs a higher internal resolution. Works with any Latin-alphabet text mod."
'''


def cellule(p):
    """Coin haut-gauche de la case du glyphe proportionnel p sur la planche 3."""
    r = p >> 5
    if r >= 2:
        r = 1 - r
    return (p & 31) * W, 672 + 24 * r


def caracteres(echange):
    """Glyphe proportionnel -> caractère qu'il montre."""
    table = {}
    candidats = ["¥"] + [chr(c) for c in range(0x21, 0x7F)] + [c for c in FONT1 if c != "\0"] + list("—«»€")
    for c in candidats:
        g = glyph(euc(c))
        if 0 <= g < 256 and g not in table:
            table[g] = c.translate(SWAP) if echange else c
    return table


def police(spec, taille):
    f = ImageFont.truetype(str(JOST), taille)
    f.set_variation_by_axes([spec["graisse"]])
    return f


def blanc(case):
    """Pixels de la lettre elle-même : blancs ; le gris est une ombre dessinée dans l'original."""
    lettre = (case[..., 0] == 255) & (case[..., 3] > 0)
    return lettre if lettre.any() else case[..., 3] > 0


def encre(a):
    """Colonnes et rangées encrées d'une case (alpha > 0)."""
    cols, rows = np.nonzero(a.any(axis=0))[0], np.nonzero(a.any(axis=1))[0]
    return (cols[0], cols[-1], rows[0], rows[-1]) if len(cols) else None


LIGATURES = {"ﬁ": "fi", "ﬂ": "fl"}


def rendu(spec, c, taille):
    """Masque du caractère (niveaux de gris) et décalage de sa boîte par rapport à la ligne de base,
    ou None si la police n'a pas ce caractère (elle dessine alors le même carré que pour U+E000)."""
    f = police(spec, taille)

    def trace(t):
        im = Image.new("L", (taille * 4, taille * 3), 0)
        ImageDraw.Draw(im).text((taille, taille * 2), t, font=f, fill=255, anchor="ls")
        return np.array(im)

    a = trace(LIGATURES.get(c, c))
    if np.array_equal(a, trace("\ue000")):
        return None
    b = encre(a)
    if not b:
        return None
    l, r, t, bas = b
    return a[t:bas + 1, l:r + 1], t - taille * 2


def planche(nom, spec):
    src = Image.open(SRC / nom / "03.png").convert("RGBA")
    a = np.array(src)
    grand = np.array(src.resize((src.width * FACTEUR, src.height * FACTEUR), Image.NEAREST))
    table = caracteres(spec["echange"])

    # Ligne de base et hauteur des capitales d'après H ; taille de police pour la même hauteur
    x, y = cellule(glyph(euc("H")))
    _, _, haut, base = encre(blanc(a[y:y + H, x:x + W]))
    cap = (base - haut + 1) * FACTEUR
    taille = 10
    while rendu(spec, "H", taille)[0].shape[0] < cap:
        taille += 1
    faits = 0
    for p, c in table.items():
        x, y = cellule(p)
        b = encre(blanc(a[y:y + H, x:x + W]))
        r = rendu(spec, c, taille)
        if not b or not r:
            continue
        l, rr, _, _ = b
        masque, dy = r
        hauteur = masque.shape[0]
        # dans les colonnes encrées de l'original, ombre grise comprise (le jeu ne dessine que celles-là) :
        # étirement limité à ETIRE, le signe est centré sur la lettre blanche
        g0, g1, _, _ = encre(a[y:y + H, x:x + W, 3] > 0)
        nat = masque.shape[1]
        place = (g1 - g0 + 1) * FACTEUR
        largeur = int(round(min(max(min((rr - l + 1) * FACTEUR, nat * (1 + ETIRE)), nat * (1 - ETIRE)), place)))
        x0 = int(round(min(max((l + rr + 1) * FACTEUR / 2 - largeur / 2, g0 * FACTEUR),
                           (g1 + 1) * FACTEUR - largeur)))
        m = np.array(Image.fromarray(masque).resize((largeur, hauteur), Image.LANCZOS))
        y0 = (base + 1) * FACTEUR + dy
        y1 = y0 + hauteur
        if c == "J":  # Jost le fait descendre sous la ligne, pas la police du jeu : tassé jusqu'à elle
            y1 = (base + 1) * FACTEUR
            m = np.array(Image.fromarray(m).resize((largeur, y1 - y0), Image.LANCZOS))
        # ce qui dépasse de la case (jambages, accents des capitales) est tassé, pas coupé
        if y0 < 0 or y1 > H * FACTEUR:
            y0, y1 = max(y0, 0), min(y1, H * FACTEUR)
            m = np.array(Image.fromarray(m).resize((largeur, y1 - y0), Image.LANCZOS))
        X, Y = x * FACTEUR, y * FACTEUR
        zone = grand[Y:Y + H * FACTEUR, X:X + W * FACTEUR]
        zone[:] = 0
        zone[y0:y1, x0:x0 + largeur, :3] = 255
        zone[y0:y1, x0:x0 + largeur, 3] = m
        # dessinés opaques par le jeu (mélange coupé), les pixels presque transparents feraient des franges
        zone[..., 3][zone[..., 3] < 102] = 0
        faits += 1
    out = SOURCE / "textures/data" / nom / "03.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(grand, "RGBA").save(out)
    print(f"{nom} : {faits} glyphes redessinés (taille {taille}, capitales {cap} px) -> {out.relative_to(ROOT)}")
    return out


def montre(sortie):
    """Bloc proportionnel avant / après, sur fond bleu."""
    parts = []
    for nom in POLICES:
        av = Image.open(SRC / nom / "03.png").convert("RGBA").crop((0, 528, 640, 720))
        av = av.resize((av.width * FACTEUR, av.height * FACTEUR), Image.NEAREST)
        ap = Image.open(SOURCE / "textures/data" / nom / "03.png").crop(
            (0, 528 * FACTEUR, 640 * FACTEUR, 720 * FACTEUR))
        parts += [av, ap]
    W_ = parts[0].width
    out = Image.new("RGBA", (W_, sum(p.height for p in parts)), (40, 40, 90, 255))
    y = 0
    for p in parts:
        out.alpha_composite(p, (0, y))
        y += p.height
    out.save(sortie)
    print(sortie)


def main():
    for nom, spec in POLICES.items():
        planche(nom, spec)
    (SOURCE / "mod.toml").write_text(MOD_TOML, encoding="utf-8")
    if "montre" in sys.argv[1:]:
        montre(ROOT / "work/x1-polices-hd.png")
    shutil.rmtree(MOD, ignore_errors=True)
    shutil.copytree(SOURCE, MOD)
    out = subprocess.run([ROOT / "bin/zmod.exe", "check", "--game", "x1", "--data-dir", ROOT / "work/en/x1", MOD],
                         capture_output=True, text=True, encoding="utf-8")
    print((out.stdout + out.stderr).strip().splitlines()[-1])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
