"""Aperçu des fenêtres d'aide des combats de x2 : avant (dernier commit) / après (repli de x2_construit).

Police du jeu : work/x2-font1-fr/00.png, planche de font1.us avec les lettres de x2-fr, extraite par
  bin/zmod extract --game x2 --data-dir work/en/x2 --mod mods/x2-fr --with-mods <dossier> "font1.us"
Sortie : work/apercu-aide-x2-fr.png et -de.png (ce qui passe la ligne rouge est coupé par le jeu).
"""
import csv
import io
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "d:/xenosaga/tools")  # noqa
import x2_construit as C  # noqa: E402
import x2_largeur as X  # noqa: E402

S = "d:/xenosaga/work"
SHEET = np.asarray(Image.open(f"{S}/x2-font1-fr/00.png"))
K = 2                      # agrandissement
PAS = 30                   # hauteur de ligne, en unités
MARGE = 14
LIM = C.AIDE_LARGEUR
COUL = {"7AF9FB": (251, 249, 122), "808080": (255, 255, 255)}
F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 11 * K)
F2 = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 13 * K)


def gauche(i):
    import struct
    mots = struct.unpack("<384H", open("d:/xenosaga/work/x2-font1-largeurs.bin", "rb").read())
    v = (mots[i] + 0xFF) & 0xFFFF if i < 384 else 0xFFFF
    if v & 0xFF != 0xFF:
        return v & 0xFF
    cell = SHEET[(18 + i // 32) * 24:(19 + i // 32) * 24, i % 32 * 20:i % 32 * 20 + 20, 3]
    cols = np.where(cell.max(axis=0) > 0)[0]
    return max(cols.min() - 1, 0) if len(cols) else 0


def ligne(img, d, x0, y0, texte, couleur):
    x = 0
    for m in re.finditer(r"\$col([0-9A-Fa-f]{6});|&(\d\d) ?|(.)", texte, re.S):
        if m[1]:
            couleur = COUL.get(m[1].upper(), (255, 255, 255))
            continue
        if m[2]:
            px, py = x0 + x * K, y0
            d.rectangle([px, py - 3 * K, px + 27 * K, py + 23 * K], fill=(90, 110, 70), outline=(200, 220, 120))
            d.text((px + 4 * K, py + 3 * K), m[2], font=F, fill=(255, 255, 255))
            x += X.ICONE
            continue
        c = m[3]
        if c == "●":
            continue
        if c == " ":
            x += X.ESPACE
            continue
        i = X.glyphe(c)
        w = X._largeurs.get(i, 19)
        l = gauche(i)
        cell = SHEET[(18 + i // 32) * 24:(19 + i // 32) * 24, i % 32 * 20 + l:i % 32 * 20 + l + w]
        a = Image.fromarray(cell[..., 3]).resize((cell.shape[1] * K, 24 * K), Image.NEAREST)
        img.paste((20, 20, 30), (x0 + x * K + K, y0 + K), a)
        img.paste(couleur, (x0 + x * K, y0), a)
        x += w
    return x


def fenetre(titre, texte):
    X.largeur("a")
    lignes = texte.split("\\n")
    larg = max([LIM] + [X.largeur(l.rstrip(" ")) for l in lignes]) + 2 * MARGE + 20
    h = len(lignes) * PAS + 2 * MARGE + 22
    img = Image.new("RGB", (larg * K, h * K), (30, 32, 70))
    d = ImageDraw.Draw(img)
    d.text((6 * K, 3 * K), titre, font=F2, fill=(200, 200, 200))
    d.rectangle([MARGE * K // 2, 20 * K, (MARGE + LIM + MARGE // 2) * K, h * K - 4 * K], outline=(120, 120, 220), width=K)
    couleur = (255, 255, 255)
    for n, l in enumerate(lignes):
        m = re.findall(r"\$col([0-9A-Fa-f]{6});", l)
        ligne(img, d, MARGE * K, (24 + n * PAS) * K, l, couleur)
        if m:
            couleur = COUL.get(m[-1].upper(), couleur)
    # ce qui passe la limite est coupé par la fenêtre du jeu
    a = np.asarray(img).copy()
    cx = (MARGE + LIM) * K
    a[20 * K:, cx:] = (a[20 * K:, cx:] * 0.35 + np.array([90, 0, 0]) * 0.65).astype(np.uint8)
    img = Image.fromarray(a)
    ImageDraw.Draw(img).line([cx, 20 * K, cx, h * K], fill=(255, 60, 60), width=K)
    return img


def avant(lang, ident):
    f = ident.split(":")[0]
    out = subprocess.run(["git", "-C", "d:/xenosaga", "show", f"HEAD:traductions/x2-{lang}/text/battles/{f}.csv"],
                         capture_output=True).stdout.decode("utf-8-sig")
    return {r["id"]: r["text"] for r in csv.DictReader(io.StringIO(out, newline=""))}[ident]


def apres(lang, ident):
    f = ident.split(":")[0]
    with open(f"d:/xenosaga/traductions/x2-{lang}/text/battles/{f}.csv", encoding="utf-8-sig", newline="") as fh:
        return C.replie({r["id"]: r["text"] for r in csv.DictReader(fh)}[ident])


def planche(lang, ids, sortie):
    blocs = []
    for i in ids:
        a, b = fenetre(f"{i}  avant (0.2)", avant(lang, i)), fenetre(f"{i}  après (0.3)", apres(lang, i))
        w = max(a.width, b.width)
        bloc = Image.new("RGB", (w * 2 + 16, max(a.height, b.height)), (0, 0, 0))
        bloc.paste(a, (0, 0))
        bloc.paste(b, (w + 16, 0))
        blocs.append(bloc)
    W = max(b.width for b in blocs)
    out = Image.new("RGB", (W, sum(b.height + 12 for b in blocs)), (0, 0, 0))
    y = 0
    for b in blocs:
        out.paste(b, (0, y))
        y += b.height + 12
    out.save(sortie)
    print(sortie, out.size)


if __name__ == "__main__":
    planche("fr", ["E2_KML03:32", "E2_KML03:31", "E2_KML03:7", "E2_KML03:4", "E2_KML04:8", "E2_KML04:17"],
            f"{S}/apercu-aide-x2-fr.png")
    planche("de", ["E2_KML03:32", "E2_KML03:7", "E2_KML04:8", "E2_KML04:12", "E2_KML04:17"], f"{S}/apercu-aide-x2-de.png")
