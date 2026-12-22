"""Polices des Episodes II et III en haute définition : mods x2-polices-hd et x3-polices-hd.

Usage : python tools/polices_hd.py [montre]        (Episode I : tools/x1_polices_hd.py)

Indépendant de la langue. Planches extraites par
    bin/zmod extract --game x2 --data-dir work/en/x2 extract/en/x2font "font*.us"
    bin/zmod extract --game x3 --data-dir work/en/x3 extract/en/x3font "mnu/us/font*.bin"
font0 et font1 ont la même planche 00 (640 x 768, cases de 20 x 24, quatre niveaux) : 384 glyphes
proportionnels depuis la rangée 18. Indice (xgl_font.c, GetGlyphIndex) : 0-126 symboles japonais,
128 chiffres, 138 A-Z, 164 a-z, 192 « äéêÄ® », 197 les accents des mods x2-fr et x2-de (dessinés par
text/glyphs/, même ordre que LETTERS de x2_construit.py), 256-383 code page 1252 (0x80-0xff).

Chaque glyphe est redessiné FACTEUR fois plus grand avec Jost (libre, licence OFL, tools/polices/Jost.ttf,
https://github.com/google/fonts/tree/main/ofl/jost), proche de la police du jeu, sur la même ligne de base
et dans la largeur de l'original (bords estimés d'après les gris). Un symbole absent de Jost vient de
MS Gothic, ajusté à la boîte de l'original. La petite police du bas et les autres planches (kanji, inutiles
en version américaine) ne changent pas.

Episode III : le jeu ne dessine qu'avec font1.bin, et refuse la planche aux dimensions de zmod extract
(640 x 768) : il attend 704 x 832 (cases avec un pixel de marge). zmod check 0.4.1 refuse à l'inverse
celle-ci : son erreur « not 640 x 768 » est attendue.
"""
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from x2_construit import LETTERS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JOST = ROOT / "tools/polices/Jost.ttf"
GRAISSE = 400
SECOURS = "C:/Windows/Fonts/msgothic.ttc"
FACTEUR = 4
W, H, RANGEE = 20, 24, 18
JEUX = {
    "x2": dict(src="extract/en/x2font/textures", fichiers=["font0.us", "font1.us"], nom="II"),
    "x3": dict(src="extract/en/x3font/textures", fichiers=["mnu/us/font1.bin"], nom="III"),
}
MOD_TOML = '''id = "{jeu}-polices-hd"
name = "Xenosaga Episode {nom} - HD Fonts"
version = "1.0"
game = "{jeu}"
author = "Adaptation for Zohar; letters drawn from the Jost typeface (SIL Open Font License)"
description = "Sharper letters for the dialogue, subtitle and menu fonts (4x). Needs a higher internal resolution. Works with any Latin-alphabet text mod."
'''


def caracteres():
    t = {}
    for low in range(0xA2, 0xFF):
        t[low - 0xA1] = bytes([0xA1, low]).decode("euc_jp")
    for a, b, base in ((0xA1, 0xAE, 93), (0xE0, 0xEA, 108), (0xF2, 0xF9, 117)):
        for low in range(a, b + 1):
            t[(low & 0xF) + base] = bytes([0xA2, low]).decode("euc_jp")
    t.update({128 + i: str(i) for i in range(10)})
    t.update({138 + i: chr(65 + i) for i in range(26)})
    t.update({164 + i: chr(97 + i) for i in range(26)})
    t.update({192 + i: c for i, c in enumerate("äéêÄ®")})
    t.update({197 + i: c for i, c in enumerate(LETTERS)})
    for c in range(0x80, 0x100):
        try:
            t[128 + c] = bytes([c]).decode("cp1252")
        except UnicodeDecodeError:
            pass
    return {i: c for i, c in t.items() if c.strip()}


def ajoute_accents(niv):
    """Pose sur la planche les glyphes des mods de langue de x2 (`.`, `+`, `#` : trois niveaux)."""
    texte = (ROOT / "traductions/x2-fr/text/glyphs/font0.txt").read_text(encoding="utf-8")
    for m in re.finditer(r"glyph proportional ([0-9a-f]+)\nwidth auto\n((?:\|.*\|\n?)+)", texte):
        x, y = coin(int(m[1], 16))
        niv[y:y + H, x:x + W] = [[" .+#".index(c) for c in l[1:-1]] for l in m[2].splitlines()]


def coin(i):
    return i % 32 * W, (RANGEE + i // 32) * H


def police(taille, secours=False):
    if secours:
        return ImageFont.truetype(SECOURS, taille)
    f = ImageFont.truetype(str(JOST), taille)
    f.set_variation_by_axes([GRAISSE])
    return f


def trace(f, t):
    n = f.size
    im = Image.new("L", (n * 4, n * 3), 0)
    ImageDraw.Draw(im).text((n, n * 2), t, font=f, fill=255, anchor="ls")
    a = np.array(im)
    ys, xs = np.nonzero(a)
    if not len(ys):
        return None
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(ys.min()) - n * 2


def dessine(f, c):
    r = trace(f, c)
    vide = trace(f, "\ue000")
    if c == "□":  # MS Gothic montre le même carré pour un glyphe absent
        return r
    return None if r is None or (vide and r[0].shape == vide[0].shape and np.array_equal(r[0], vide[0])) else r


def boite(niv):
    """Bords de l'encre en pixels de l'original, au tiers près : un bord gris n'est couvert qu'en partie."""
    out = []
    for axe in (0, 1):
        m = niv.max(axis=axe) / 3
        i = np.nonzero(m)[0]
        out += [i[0] + 1 - m[i[0]], i[-1] + m[i[-1]]]
    return out  # x0, x1, y0, y1


def planche(src):
    a = np.array(src)
    niv = np.where(a[..., 3] > 0, np.rint(a[..., 0] / 85).astype(int), 0)
    ajoute_accents(niv)
    grand = np.array(src.resize((src.width * FACTEUR, src.height * FACTEUR), Image.NEAREST))
    x, y = coin(138 + 7)  # H : ligne de base et hauteur des capitales
    _, _, haut, base = boite(niv[y:y + H, x:x + W])
    S = 4  # suréchantillonnage : les positions tombent au seizième de pixel
    E = FACTEUR * S
    taille = 10
    while dessine(police(taille), "H")[0].shape[0] < (base - haut) * E:
        taille += 1
    jost, secours = police(taille), police(taille, True)
    n = {"jost": 0, "secours": 0}
    for i, c in caracteres().items():
        x, y = coin(i)
        case = niv[y:y + H, x:x + W]
        if not case.any():
            continue
        x0, x1, y0, y1 = boite(case)
        lettre = unicodedata.normalize("NFKC", c) if i < 128 else c
        lettre = lettre if len(lettre) == 1 and lettre != c else c
        r = dessine(jost, lettre) if (i < 80 or i >= 127) and c != "□" else None
        # place dans la case ; la largeur de l'original est gardée, le jeu ne dessine que ces colonnes
        X0, X1 = round(x0 * E), max(round(x1 * E), round(x0 * E) + S)
        if r is not None:
            m, dy = r
            # étirement limité à 12 % ; au-delà, le signe est centré, sans sortir des colonnes d'encre
            colonnes = np.nonzero(case.any(axis=0))[0]
            L0, L1 = int(colonnes[0]) * E, (int(colonnes[-1]) + 1) * E
            nat = m.shape[1]
            larg = min(max(min(X1 - X0, nat * 1.12), nat * 0.88), L1 - L0)
            X0 = round(min(max((X0 + X1 - larg) / 2, L0), L1 - larg))
            X1 = X0 + round(larg)
            Y0 = round(base * E) + dy
            Y1 = Y0 + m.shape[0]
            if c == "J":  # Jost le fait descendre sous la ligne, pas la police du jeu
                Y1 = round(base * E)
            # signe placé autrement que dans l'original (guillemets, tirets...) : on suit l'original
            if i < 128 or (i >= 256 and i < 320):
                milieu = (y0 + y1) / 2 * E
                if abs((Y0 + Y1) / 2 - milieu) > 1.5 * E:
                    d = round(milieu - (Y0 + Y1) / 2)
                    Y0, Y1 = Y0 + d, Y1 + d
            n["jost"] += 1
        else:
            r = dessine(secours, c)
            if r is None:
                continue
            m, _ = r
            Y0, Y1 = round(y0 * E), max(round(y1 * E), round(y0 * E) + S)
            n["secours"] += 1
        Y0, Y1 = max(Y0, 0), min(Y1, H * E)
        im = Image.new("L", (W * E, H * E), 0)
        im.paste(Image.fromarray(m).resize((X1 - X0, Y1 - Y0), Image.LANCZOS), (X0, Y0))
        m = np.array(im.resize((W * FACTEUR, H * FACTEUR), Image.BOX))
        m[m < 80] = 0  # dessinés opaques par le jeu quand le mélange est coupé, ils feraient des franges
        zone = grand[y * FACTEUR:(y + H) * FACTEUR, x * FACTEUR:(x + W) * FACTEUR]
        zone[..., :3] = 255
        zone[..., 3] = m
    print(f"{n['jost']} glyphes de Jost, {n['secours']} de secours (taille {taille / S:.0f})")
    return Image.fromarray(grand, "RGBA")


def avec_marges(im):
    """La planche telle que l'Episode III la monte (x3_font.c) : cases de 22 x 26, le bord répété d'un pixel."""
    a, f = np.array(im), FACTEUR
    ch, cw = H * f, W * f
    lig, col = a.shape[0] // ch, a.shape[1] // cw
    out = np.zeros((lig * (ch + 2 * f), col * (cw + 2 * f), 4), np.uint8)
    for i in range(lig):
        for j in range(col):
            case = np.pad(a[i * ch:(i + 1) * ch, j * cw:(j + 1) * cw], ((f, f), (f, f), (0, 0)), "edge")
            out[i * (ch + 2 * f):(i + 1) * (ch + 2 * f), j * (cw + 2 * f):(j + 1) * (cw + 2 * f)] = case
    return Image.fromarray(out, "RGBA")


def main():
    for jeu, j in JEUX.items():
        source, mod = ROOT / f"traductions/{jeu}-polices-hd", ROOT / f"mods/{jeu}-polices-hd"
        av = Image.open(ROOT / j["src"] / j["fichiers"][0] / "00.png").convert("RGBA")
        ap = planche(av)
        for nom in j["fichiers"]:
            out = source / "textures" / nom / "00.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            (avec_marges(ap) if jeu == "x3" else ap).save(out, optimize=True)
        (source / "mod.toml").write_text(MOD_TOML.format(jeu=jeu, **j), encoding="utf-8")
        if "montre" in sys.argv[1:]:
            y0, y1 = RANGEE * H, (RANGEE + 12) * H
            vue = Image.new("RGBA", (640 * 4, (y1 - y0) * 8), (40, 40, 90, 255))
            vue.alpha_composite(av.crop((0, y0, 640, y1)).resize((2560, (y1 - y0) * 4), Image.NEAREST))
            vue.alpha_composite(ap.crop((0, y0 * 4, 2560, y1 * 4)), (0, (y1 - y0) * 4))
            vue.save(ROOT / f"work/{jeu}-polices-hd.png")
        if jeu == "x3":
            shutil.rmtree(source / "textures/mnu/us/font0.bin", ignore_errors=True)
        shutil.rmtree(mod, ignore_errors=True)
        shutil.copytree(source, mod)
        r = subprocess.run([ROOT / "bin/zmod.exe", "check", "--game", jeu, "--data-dir", ROOT / "work/en" / jeu, mod],
                           capture_output=True, text=True, encoding="utf-8")
        for l in (r.stdout + r.stderr).strip().splitlines():
            if l.startswith("error") or " errors" in l:
                print(jeu, l)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
