"""Images de x3 qui portent du texte anglais, redessinées en français.

Usage : python tools/x3_images.py [montre]

Sources : les images d'origine extraites par
    bin/zmod extract --game x3 --data-dir work/en/x3 extract/en/x3img "ef/**" "mnu/**" "mg1/**"
Sortie : traductions/x3-fr/textures/<chemin du jeu>/NN.png (remplacements en RGBA, à la taille d'origine).
`montre` écrit en plus une planche anglais / français dans work/x3-images.png.

Noms de lieux : deux styles, chacun dessiné par plusieurs vues d'une même zone de pixels (une palette
par vue : texte et ombre). On découpe les lettres des noms anglais (cœur des lettres, au-dessus d'un
seuil), puis on recompose le français lettre à lettre, vue par vue. Les accents sont dessinés ici
(petits motifs, ombre comprise), les lettres absentes de l'anglais aussi (voir MANQUE).
Noms : ceux de Noug (écran de sauvegarde, menutext.csv).
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, JpegImagePlugin

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "extract/en/x3img/textures"
OUT = ROOT / "traductions/x3-fr/textures"

ESD = "ef/esd/us/"
MAP = "ef/map/us/"

# Grands titres de lieu (police à empattements, ombre portée), 256 x 32, vues 01 (ombre) et 02 (texte).
SERIF = {
    "ce001_999.esd": "Vector S-Line Division",
    "ce002_999.esd": "Pedea Island",
    "ce003_993.esd": "First Business District",
    "ce003_994.esd": "Fifth Jerusalem",
    "ce003_999.esd": "Federation Orbital Space Port",
    "ce004_999.esd": "E l s a",
    "ce005_999.esd": "CAT Testing Ground",
    "ce007_998.esd": "Rennes-le-Château",
    "ce007_999.esd": "Floating Landmass",
    "ce009_999.esd": "Forest",
    "ce010_999.esd": "Old Church",
    "ce011_998.esd": "Limestone Cave",
    "ce011_999.esd": "Dabrye Mine",
    "ce012_999.esd": "Urban A District",
    "ce013_999.esd": "Acute Neurosis Treatment Facility",
    "ce014_999.esd": "Labyrinthos",
    "ce015_999.esd": "Tactical Warship Merkabah",
    "ce016_999.esd": "Durandal",
    "ce017_999.esd": "Abel's Ark",
    "ce018_996.esd": "Underground Ruins",
    "ce018_997.esd": "Isolated Research Facility",
    "ce018_998.esd": "Archon Cathedral",
    "ce018_999.esd": "Michtam",
}
# Les mêmes titres dans les effets des cartes (mêmes pixels), plus Miltia.
SERIF_MAP = {
    "ef1010.esp#3": "Vector S-Line Division", "ef1150.esp#0": "Pedea Island",
    "ef1210.esp#5": "Fifth Jerusalem", "ef1218.esp#5": "Fifth Jerusalem",
    "ef1220.esp#0": "Federation Orbital Space Port",
    "ef1240.esp#0": "First Business District", "ef1248.esp#0": "First Business District",
    "ef1410.esp#0": "E l s a", "ef1430.esp#0": "E l s a", "ef1438.esp#0": "E l s a", "ef1440.esp#0": "E l s a",
    "ef1630.esp#0": "CAT Testing Ground", "ef2110.esp#1": "Floating Landmass",
    "ef2200.esp#0": "Rennes-le-Château",
    "ef2310.esp#9": "M i l t i a", "ef2318.esp#9": "M i l t i a",
    "ef2410.esp#2": "Forest", "ef2418.esp#2": "Forest", "ef2610.esp#0": "Old Church",
    "ef2710.esp#7": "Dabrye Mine", "ef2718.esp#7": "Dabrye Mine",
    "ef2780.esp#7": "Dabrye Mine", "ef2788.esp#7": "Dabrye Mine",
    "ef2770.esp#0": "Limestone Cave", "ef2778.esp#0": "Limestone Cave",
    "ef2910.esp#10": "Urban A District", "ef2918.esp#9": "Urban A District",
    "ef3110.esp#0": "Acute Neurosis Treatment Facility", "ef3278.esp#0": "Acute Neurosis Treatment Facility",
    "ef3410.esp#0": "Labyrinthos", "ef3710.esp#2": "Tactical Warship Merkabah",
    "ef3830.esp#0": "Durandal", "ef3838.esp#0": "Durandal",
    "ef4010.esp#2": "Abel's Ark", "ef4310.esp#1": "Michtam", "ef4340.esp#1": "Archon Cathedral",
    "ef4370.esp#2": "Isolated Research Facility", "ef4450.esp#8": "Underground Ruins",
}
# Sous-zones (police à chasse fixe), 256 x 64, vues 01 (texte) et 02 (ombre). Chaque membre est repris
# dans les autres fichiers de la même carte (ef1218, ef2318, ef2320 décalé d'un, ef2328).
GOTHIC = {
    "ef1210.esp#0": "Orbital Elevator",
    "ef1210.esp#1": "1st Business District - South",
    "ef1210.esp#2": "1st Business District - North",
    "ef1210.esp#3": "CAT Testing Ground",
    "ef2310.esp#0": "Old Church in the Forest",
    "ef2310.esp#1": "Dabrye Mine",
    "ef2310.esp#2": "Limestone Cave",
    "ef2310.esp#3": "A District - East Entrance",
    "ef2310.esp#4": "A District - North Entrance",
    "ef2310.esp#5": "A District - West Entrance",
    "ef2310.esp#6": "Labyrinthos",
    "ef2310.esp#7": "Old Transport Gate - South",
    "ef2310.esp#8": "Old Transport Gate - North",
}
GOTHIC_COPIES = {"ef1210": ["ef1218"], "ef2310": ["ef2318", "ef2328"]}
GOTHIC_SHIFT = {"ef2320": ("ef2310", 1)}  # ef2320.esp#n+1 = ef2310.esp#n

FR = {
    "Vector S-Line Division": "Division S-Line Vector",
    "Pedea Island": "Île Pedea",
    "First Business District": "Premier Quartier Commercial",
    "Fifth Jerusalem": "Cinquième Jérusalem",
    "Federation Orbital Space Port": "Spatioport Orbital Fédéral",
    "E l s a": "E l s a",
    "CAT Testing Ground": "Bâtiment des TP",
    "Rennes-le-Château": "Rennes-le-Château",
    "Floating Landmass": "Morceau Terrestre",
    "M i l t i a": "M i l t i a",
    "Forest": "Forêt",
    "Old Church": "Vieille Église",
    "Limestone Cave": "Grotte Calcaire",
    "Dabrye Mine": "Mine Dabrye",
    "Urban A District": "Quartier A",
    "Acute Neurosis Treatment Facility": "Centre des Névroses Aiguës",
    "Labyrinthos": "Labyrinthos",
    "Tactical Warship Merkabah": "Vaisseau de Guerre Merkabah",
    "Durandal": "Durandal",
    "Abel's Ark": "Arche d'Abel",
    "Underground Ruins": "Ruines Souterraines",
    "Isolated Research Facility": "Centre de Recherche Isolé",
    "Archon Cathedral": "Cathédrale d'Archon",
    "Michtam": "Michtam",
    "Orbital Elevator": "Ascenseur Orbital",
    "1st Business District - South": "1er Quartier Commercial - Sud",
    "1st Business District - North": "1er Quartier Commercial - Nord",
    "Old Church in the Forest": "Vieille Église de la Forêt",
    "A District - East Entrance": "Quartier A - Entrée Est",
    "A District - North Entrance": "Quartier A - Entrée Nord",
    "A District - West Entrance": "Quartier A - Entrée Ouest",
    "Old Transport Gate - South": "Ancienne Porte - Sud",
    "Old Transport Gate - North": "Ancienne Porte - Nord",
}

SEUIL = 500  # encre (écart au fond, toutes vues et canaux additionnés) du cœur d'une lettre


def charge(d, vues):
    return np.stack([np.array(Image.open(SRC / d / f"{v}.png").convert("RGBA")) for v in vues])


def encre(st):
    return np.abs(st.astype(int) - st[:, :1, :1, :].astype(int)).sum(axis=(0, 3))


def coeurs(st):
    col = (encre(st) >= SEUIL).any(axis=0)
    segs, x = [], 0
    while x < len(col):
        if not col[x]:
            x += 1
            continue
        s = x
        while x < len(col) and col[x]:
            x += 1
        segs.append((s, x))
    return segs


class Style:
    """Les lettres d'un style, prises sur des images dont on connaît le texte.

    Une lettre est une pile (vues, hauteur, largeur, RGBA) de colonnes entières : la hauteur est
    celle de l'image, la place verticale de la lettre est donc gardée telle quelle.
    """

    def __init__(self, nom, sources, rendu, chasse_fixe):
        self.nom, self.rendu, self.fixe = nom, rendu, chasse_fixe
        self.lettres = {}  # lettre -> (pile, début du cœur dans la pile, largeur du cœur)
        self.decal = {}  # chasse fixe : écart du milieu du cœur au milieu de sa case
        ecarts, espaces, pas = [], [], []
        for d, texte in sources:
            st = charge(d, ["01", "02"])
            self.fond = st[:, 0, 0, :].copy()
            self.H, self.W = st.shape[1], st.shape[2]
            segs = coeurs(st)
            car = [c for c in texte if c != " "]
            if len(segs) != len(car):
                continue  # lettres collées : on prend les mêmes ailleurs
            rang = [i for i, c in enumerate(texte) if c != " "]
            for j in range(1, len(segs)):
                g = segs[j][0] - segs[j - 1][1]
                (espaces if rang[j] - rang[j - 1] > 1 else ecarts).append(g)
            if chasse_fixe:
                p, o0 = np.polyfit(rang, [(a + b) / 2 for a, b in segs], 1)
                pas.append(p)
            for j, (a, b) in enumerate(segs):
                if car[j] in self.lettres:
                    continue
                x0 = max(segs[j - 1][1] + 1 if j else 0, a - 2)
                x1 = min(segs[j + 1][0] - 1 if j + 1 < len(segs) else self.W, b + 3)
                pile = st[:, :, x0:x1, :].copy()
                # place du cœur dans sa case (chasse fixe) : écart de son milieu au milieu de la case
                self.lettres[car[j]] = (pile, a - x0, b - a)
                if chasse_fixe:
                    self.decal[car[j]] = (a + b) / 2 - (o0 + p * rang[j])
        self.ecart = int(np.median(ecarts))
        self.espace = int(np.median(espaces))
        self.pas = float(np.median(pas)) if pas else None
        # gris du texte -> alpha de l'ombre (titres), appris sur les lettres
        g2a = {}
        for pile, _, _ in self.lettres.values():
            for g, a in zip(pile[1, :, :, 0].ravel(), pile[0, :, :, 3].ravel()):
                g2a.setdefault(int(g), []).append(int(a))
        self.g2a = np.array([np.median(g2a[min(g2a, key=lambda k: abs(k - v))]) for v in range(256)])

    def peint(self, G):
        """Une pile à partir d'une intensité 0-255 (lettre dessinée ici)."""
        H, w = G.shape
        st = np.zeros((2, H, w, 4), np.uint8)
        st[:] = self.fond[:, None, None, :]
        if self.rendu == "titres":
            # texte blanc (vue 02), ombre portée gris sombre en bas à droite ; vue 01 : alpha d'après le gris
            m = G >= 128
            ombre = np.zeros_like(G)
            for (dy, dx), v in (((1, 1), 50), ((2, 2), 25), ((1, 2), 31)):
                sh = np.zeros_like(m)
                sh[dy:, dx:] = m[:H - dy, :w - dx]
                ombre = np.maximum(ombre, np.where(sh & ~m, v, 0))
            gris = np.maximum(G, ombre).astype(int)
            st[1, :, :, :3] = gris[..., None]
            st[1, :, :, 3] = 255
            st[0, :, :, :3] = 0
            st[0, :, :, 3] = self.g2a[gris]
        else:
            # sous-zones : vue 01 texte blanc sur le fond, vue 02 même forme en noir (alpha)
            c = G[..., None] / 255.0
            st[0, :, :, :3] = (self.fond[0, :3] * (1 - c) + 255 * c).round()
            st[0, :, :, 3] = 255
            st[1, :, :, :3] = 0
            st[1, :, :, 3] = (G * 253 / 255).round()
        return st

    def intensite(self, pile):
        """Inverse de peint, pour retoucher une lettre : intensité du texte seul."""
        if self.rendu == "titres":
            g = pile[1, :, :, 0].astype(int)
            return np.where(g >= 100, g, 0)
        return pile[1, :, :, 3].astype(int) * 255 // 253


def fusion(a, b, style):
    """Superpose deux piles de même taille : à chaque pixel, la plus encrée."""
    fond = style.fond[:, None, None, :].astype(int)
    ea = np.abs(a.astype(int) - fond).sum(axis=(0, 3))
    eb = np.abs(b.astype(int) - fond).sum(axis=(0, 3))
    return np.where((eb > ea)[None, :, :, None], b, a)


def masque(lignes, k=1):
    m = np.array([[c == "#" for c in l] for l in lignes], bool)
    return np.kron(m, np.ones((k, k), bool))


# Accents : motifs en pixels, à deux tailles (titres et petites sous-zones ; grandes sous-zones).
ACCENTS = {
    1: {"aigu": ["..#", ".##", "#.."], "grave": ["#..", "##.", "..#"], "circ": [".#.", "#.#"],
        "trema": ["#.#"], "cedille": [".#", "..#", "##"]},
    2: {"aigu": ["...##", "..##.", ".##.."], "grave": ["##...", ".##..", "..##."],
        "circ": ["..#..", ".#.#.", "#...#"], "trema": ["##.##", "##.##"]},
}
DECOMPOSE = {
    "é": ("e", "aigu"), "è": ("e", "grave"), "ê": ("e", "circ"), "ë": ("e", "trema"),
    "à": ("a", "grave"), "â": ("a", "circ"), "î": ("i", "circ"), "ï": ("i", "trema"),
    "ô": ("o", "circ"), "û": ("u", "circ"), "ù": ("u", "grave"),
    "É": ("E", "aigu"), "È": ("E", "grave"), "Î": ("I", "circ"),
}


def lignes_encre(G, seuil=100):
    return np.nonzero((G >= seuil).any(axis=1))[0]


def accentue(style, c, taille):
    base, nom = DECOMPOSE[c]
    pile, o, w = style.lettres[base]
    pile = pile.copy()
    G = style.intensite(pile)
    rows = lignes_encre(G)
    if base in "iI" and base == "i":
        # retire le point du i : lignes du haut jusqu'à la première ligne vide
        top = rows[0]
        r = top
        while r in rows:
            r += 1
        pile[:, :r, :, :] = style.fond[:, None, None, :]
        G = style.intensite(pile)
        rows = lignes_encre(G)
    m = masque(ACCENTS[taille][nom])
    mh, mw = m.shape
    haut = rows[0] - 1 - mh  # une ligne d'écart
    if base.isupper():
        haut = max(0, rows[0] - mh)  # pas la place : collé à la capitale
    if haut < 0:
        m = m[-haut:]
        mh = m.shape[0]
        haut = 0
    cols = np.nonzero((G >= 100).any(axis=0))[0]
    cx = (cols[0] + cols[-1] + 1) / 2
    x = int(round(cx - mw / 2))
    A = np.zeros(G.shape, int)
    A[haut:haut + mh, max(0, x):x + mw] = np.where(m[:, max(0, -x):mw - max(0, x + mw - G.shape[1])], 255, 0)
    return fusion(pile, style.peint(A), style), o, w


def lettre_police(style, c, ref="E"):
    """Lettre absente de l'anglais : MS Gothic sans lissage (traits d'un pixel, comme l'original),
    à la taille où `ref` a la largeur de sa lettre d'origine, puis étirée à sa hauteur."""
    from PIL import ImageDraw, ImageFont
    pile, o, w = style.lettres[ref]
    rows = lignes_encre(style.intensite(pile))
    h = rows[-1] - rows[0] + 1

    def trace(t, taille):
        f = ImageFont.truetype("C:/Windows/Fonts/msgothic.ttc", taille)
        im = Image.new("L", (taille * 3, taille * 3), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((taille, taille), t, font=f, fill=255)
        return np.array(im) > 0

    for taille in range(8, 60):
        r = trace(ref, taille)
        ys, xs = np.nonzero(r)
        if xs.max() - xs.min() + 1 >= w:
            break
    sy = h / (ys.max() - ys.min() + 1)
    a = trace(c, taille)
    yc, xc = np.nonzero(a)
    a = a[yc.min():yc.max() + 1, xc.min():xc.max() + 1]
    hh = max(1, round(a.shape[0] * sy))
    g = np.array(Image.fromarray(a.astype(np.uint8) * 255).resize((a.shape[1], hh), Image.NEAREST))
    haut = rows[0] + round((yc.min() - ys.min()) * sy)
    G = np.zeros((style.H, a.shape[1] + 4), int)
    G[haut:haut + hh, 2:2 + a.shape[1]] = g
    return style.peint(G), 2, a.shape[1]


def lettre_faite(style, c):
    """Lettres des titres absentes de l'anglais : q (p retourné) et Q (O et sa queue)."""
    if c == "q":
        pile, o, w = style.lettres["p"]
        G = style.intensite(pile)[:, ::-1]
        return style.peint(G), pile.shape[2] - o - w, w
    if c == "Q":
        pile, o, w = style.lettres["O"]
        G = style.intensite(pile)
        rows = lignes_encre(G)
        b = rows[-1]
        queue = np.zeros_like(G)
        x = o + w // 2
        for i, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 1), (1, 2), (1, 3), (2, 3), (2, 4))):
            if b + dy < G.shape[0] and x + dx < G.shape[1]:
                queue[b + dy, x + dx] = 255
        return fusion(pile, style.peint(queue), style), o, w
    raise KeyError(c)


def glyphe(style, c, taille):
    if c in style.lettres:
        return style.lettres[c]
    if c in DECOMPOSE and DECOMPOSE[c][0] in style.lettres:
        return accentue(style, c, taille)
    if style.rendu == "titres":
        return lettre_faite(style, c)
    return lettre_police(style, c)


def compose(style, texte, taille=1, marge=4):
    """L'image (pile) du texte, centrée comme les originaux."""
    gl = [None if c == " " else glyphe(style, c, taille) for c in texte]
    ecart, espace, pas = style.ecart, style.espace, style.pas
    while True:
        places, x = [], 0
        for i, g in enumerate(gl):
            if style.fixe:
                places.append(i * pas)
                continue
            if g is None:
                x += espace - ecart
                places.append(None)
                continue
            places.append(x)
            x += g[2] + ecart
        if style.fixe:
            debut = min(places[i] for i, g in enumerate(gl) if g)
            fin = max(places[i] for i, g in enumerate(gl) if g) + pas
        else:
            debut, fin = 0, x - ecart
        if fin - debut <= style.W - 2 * marge:
            break
        # trop large : on resserre
        if style.fixe:
            pas -= 0.25
        elif ecart > 0:
            ecart -= 1
        elif espace > 4:
            espace -= 1
        else:
            raise ValueError(f"{style.nom} : « {texte} » trop large")
    st = np.zeros((2, style.H, style.W, 4), np.uint8)
    st[:] = style.fond[:, None, None, :]
    x0 = (style.W - (fin - debut)) / 2 - debut
    for c, p, g in zip(texte, places, gl):
        if g is None:
            continue
        pile, o, w = g
        if style.fixe:
            # le milieu du cœur au milieu de sa case, avec l'écart de la lettre d'origine
            xa = int(round(x0 + p + pas / 2 + style.decal.get(c, 0) - w / 2 - o))
        else:
            xa = int(round(x0 + p - o))
        a, b = max(0, xa), min(style.W, xa + pile.shape[2])
        tmp = st[:, :, a:b, :]
        st[:, :, a:b, :] = fusion(tmp, pile[:, :, a - xa:b - xa, :], style)
    return st


BRUT = ROOT / "work/brut/x3-en"  # fichiers du disque (iso_fichiers.py)


def ecrit(st, d, vues=("01", "02")):
    for v, im in zip(vues, st):
        p = OUT / d / f"{v}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(im, "RGBA").save(p)


# --- Planches d'images 8 bits (une image d'indices lue par plusieurs palettes, une vue par palette) ---

class Planche:
    """Une planche vue par plusieurs palettes : on retrouve l'indice de chaque pixel (le n-uplet de ses
    couleurs dans toutes les vues), on change les indices, puis on réécrit chaque vue."""

    def __init__(self, dossier, vues):
        self.dossier, self.vues = dossier, vues
        st = np.stack([np.array(Image.open(SRC / dossier / f"{v}.png").convert("RGBA")) for v in vues])
        V, H, W, _ = st.shape
        flat = st.transpose(1, 2, 0, 3).reshape(H * W, V * 4)
        keys, inv = np.unique(flat, axis=0, return_inverse=True)
        self.keys = keys.reshape(len(keys), V, 4)
        self.cl = inv.reshape(H, W)
        self.orig = self.cl.copy()

    def couleur(self, ref, cl=None):
        return self.keys[self.cl if cl is None else cl][..., ref, :]

    def efface(self, x0, y0, x1, y1, fond):
        self.cl[y0:y1, x0:x1] = fond

    def peint(self, x, y, cov, ref, texte_cl, fond=None):
        """Pose une couverture 0-1 : chaque pixel prend l'indice dont la couleur (vue ref) est la plus
        proche du mélange fond / texte, parmi les indices présents autour."""
        h, w = cov.shape
        assert x >= 0 and y >= 0 and x + w <= self.cl.shape[1] and y + h <= self.cl.shape[0], "hors de la planche"
        zone = self.orig[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4]
        cand = np.unique(zone)
        cols = self.keys[cand][:, ref, :].astype(float)
        tc = self.keys[texte_cl][ref].astype(float)
        for j in range(h):
            for i in range(w):
                c = cov[j, i]
                if c < 0.1:
                    continue
                b = self.keys[self.cl[y + j, x + i] if fond is None else fond][ref].astype(float)
                t = b * (1 - c) + tc * c
                self.cl[y + j, x + i] = cand[int(np.argmin(((cols - t) ** 2).sum(1)))]

    def ecrit(self, sortie):
        for n, v in enumerate(self.vues):
            p = sortie / self.dossier / f"{v}.png"
            p.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(self.keys[self.cl][..., n, :].astype(np.uint8), "RGBA").save(p)


ACC_PETIT = {"É": ("E", ["..#", ".#."]), "È": ("E", ["#..", ".#."]), "À": ("A", ["#..", ".#."])}


def lettres(texte, police, h, lw, sp, gras=False):
    """Couverture 0-1 d'un mot en capitales : chaque lettre tracée en grand puis réduite à lw x h,
    lw+sp par lettre ; deux lignes au-dessus pour les accents."""
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype(f"C:/Windows/Fonts/{police}", 200)
    hh = Image.new("L", (400, 400), 0)
    ImageDraw.Draw(hh).text((50, 50), "H", font=f, fill=255)
    xs = np.nonzero(np.array(hh).any(axis=0))[0]
    largeur_h = xs[-1] - xs[0] + 1
    cases = []
    for c in texte:
        if c == " ":
            cases.append(np.zeros((h + 2, lw)))
            continue
        base, acc = ACC_PETIT.get(c, (c, None))
        im = Image.new("L", (400, 400), 0)
        ImageDraw.Draw(im).text((50, 50), base, font=f, fill=255)
        ref = Image.new("L", (400, 400), 0)
        ImageDraw.Draw(ref).text((50, 50), "E", font=f, fill=255)
        ry = np.nonzero(np.array(ref).any(axis=1))[0]
        a = np.array(im)[ry[0]:ry[-1] + 1]
        xs = np.nonzero(a.any(axis=0))[0]
        a = a[:, xs[0]:xs[-1] + 1]
        # largeur proportionnelle à la lettre : `lw` est celle d'un H
        w = max(1, round(a.shape[1] * lw / largeur_h))
        g = np.array(Image.fromarray(a).resize((w, h), Image.BOX)) / 255.0
        if gras:
            g = np.clip(g * 1.25, 0, 1)
        case = np.zeros((h + 2, w))
        case[2:] = g
        if acc:
            m = masque(acc).astype(float)
            ox = (w - m.shape[1] + 1) // 2
            case[0:2, ox:ox + m.shape[1]] = np.maximum(case[0:2, ox:ox + m.shape[1]], m)
        cases.append(case)
    out = []
    for k, c in enumerate(cases):
        out.append(c)
        if k + 1 < len(cases):
            out.append(np.zeros((h + 2, sp)))
    return np.concatenate(out, axis=1)


def dilate(m):
    out = m.copy()
    out[1:] |= m[:-1]
    out[:-1] |= m[1:]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out


def remplace_mot(P, zone, ref, texte, police, lw, sp, h=None, seuil=130, halo=4, gras=False, dx=0,
                 voisin=False, net=None, sombre=False):
    """Efface le mot de la zone (x0, y0, x1, y1) et écrit `texte` à sa place, centré, à la hauteur des
    lettres d'origine. Fond, couleur des lettres et halo (teinte la plus fréquente à chaque distance des
    lettres) sont relevés sur l'original, dans la vue `ref`."""
    import collections
    x0, y0, x1, y1 = zone
    sub = P.orig[y0:y1, x0:x1]
    col = P.keys[sub][..., ref, :].astype(float)
    L = 0.3 * col[..., 0] + 0.59 * col[..., 1] + 0.11 * col[..., 2]
    T = ((L < seuil) if sombre else (L > seuil)) & (col[..., 3] > 100)
    ys, xs = np.nonzero(T)
    haut, bas = ys.min(), ys.max() + 1
    h = h or bas - haut
    texte_cl = collections.Counter(sub[T].ravel()).most_common(1)[0][0]
    bord = np.concatenate([sub[0], sub[-1], sub[:, 0], sub[:, -1]])
    fond = collections.Counter(bord.ravel()).most_common(1)[0][0]
    # contour : la teinte la plus fréquente au bord des lettres ; halo : autour de leur partie opaque
    contour = collections.Counter(sub[dilate(T) & ~T].ravel()).most_common(1)[0][0]
    opaque = col[..., 3] > 200
    anneaux, m, vu = [], opaque.copy(), opaque.copy()
    for _ in range(halo):
        m2 = dilate(m)
        ring = m2 & ~vu
        vals = sub[ring]
        anneaux.append(collections.Counter(vals.ravel()).most_common(1)[0][0] if len(vals) else fond)
        vu |= m2
        m = m2
    # efface : tout ce qui n'est pas le fond, sur les lignes du mot et son halo
    a, b = (max(0, haut - halo - 2), min(y1 - y0, bas + halo)) if halo else (0, y1 - y0)
    P.cl[y0 + a:y0 + b, x0:x1] = fond
    cov = lettres(texte, police, h, lw, sp, gras)
    W = cov.shape[1]
    cx = (xs.min() + xs.max() + 1) / 2 + dx
    nx = int(round(cx - W / 2))
    if nx < 0 or nx + W > x1 - x0:
        print(f"  {P.dossier} : « {texte} » déborde de sa zone ({W} px pour {x1 - x0})")
    ny = haut - 2
    plein = np.zeros((y1 - y0, x1 - x0), bool)
    for j in range(cov.shape[0]):
        for i in range(W):
            if cov[j, i] >= 0.5 and 0 <= ny + j < plein.shape[0] and 0 <= nx + i < plein.shape[1]:
                plein[ny + j, nx + i] = True
    bord = dilate(plein)
    if halo:
        dist = [bord]
        for _ in range(halo):
            dist.append(dilate(dist[-1]))
        for d in range(halo, 0, -1):
            P.cl[y0:y1, x0:x1][dist[d] & ~dist[d - 1]] = anneaux[d - 1]
        P.cl[y0:y1, x0:x1][bord] = contour
    if voisin:
        # dégradé : chaque pixel du mot prend l'indice du pixel de texte d'origine le plus proche
        ty, tx = np.nonzero(T)
        for j in range(cov.shape[0]):
            for i in range(W):
                if cov[j, i] < (net or 0.5):
                    continue
                y, x = ny + j, nx + i
                k = np.argmin((ty - y) ** 2 + (tx - x) ** 2)
                P.cl[y0 + y, x0 + x] = sub[ty[k], tx[k]]
        return
    P.peint(x0 + nx, y0 + ny, cov, ref, texte_cl)


def phrase_entree():
    """« Press ● button to enter this area. » (cartes de la Cinquième Jérusalem et de Miltia) : MS Gothic
    étirée comme l'original (6 px par signe, majuscule de 12 lignes), texte noir en alpha ; le rond de
    la touche est recopié de l'original."""
    from PIL import ImageDraw, ImageFont
    src = np.array(Image.open(SRC / MAP / "ef1210.esp#0/04.png").convert("RGBA"))
    rond = src[25:39, 48:63].copy()
    f = ImageFont.truetype("C:/Windows/Fonts/msgothic.ttc", 48)

    def trace(t):
        im = Image.new("L", (48 * len(t) + 96, 120), 0)
        ImageDraw.Draw(im).text((48, 20), t, font=f, fill=255)
        a = np.array(im)
        p = Image.new("L", (200, 120), 0)
        ImageDraw.Draw(p).text((48, 20), "P", font=f, fill=255)
        py = np.nonzero(np.array(p).any(axis=1))[0]
        a = a[py[0]:, 48:48 + 24 * len(t)]  # chasse fixe : 24 px par signe à cette taille
        hh = round(a.shape[0] * 12 / (py[-1] - py[0] + 1))
        return np.array(Image.fromarray(a).resize((6 * len(t), hh), Image.LANCZOS)) / 255.0

    g, d = trace("Appuyez sur "), trace(" pour entrer dans la zone.")
    W = g.shape[1] + rond.shape[1] + d.shape[1]
    x = (256 - W) // 2
    out = np.zeros_like(src)
    for part, px in ((g, x), (d, x + g.shape[1] + rond.shape[1])):
        h = min(part.shape[0], 64 - 27)
        out[27:27 + h, px:px + part.shape[1], 3] = np.clip(part[:h] * 1.15, 0, 1) * 253
    out[25:39, x + g.shape[1]:x + g.shape[1] + rond.shape[1]] = rond
    return out


# Mots des planches : zone à effacer (x0, y0, x1, y1), vue de référence (rang dans `vues`), texte,
# police, largeur d'un H, espace entre lettres, options de remplace_mot. Les trois planches window0-2
# ne diffèrent que par les portraits : mêmes mots aux mêmes places.
# BOOST devient TURBO (glossaire : vocabulaire de x2). Restent en anglais : STOCK (x2 : Stock), ACT, BMG, PLAYER / ENEMY (police en gros
# pixels, à dessiner à la main), les lettres et chiffres isolés (assemblés par le jeu).
FENETRES = [
    ((176, 33, 254, 42), 2, "ATTAQUANT", "arialbd.ttf", 6, 1, dict(gras=True, halo=0, seuil=200)),
    ((177, 44, 246, 53), 2, "RÉSERVE", "arialbd.ttf", 7, 2, dict(gras=True, halo=0, seuil=200)),
    ((512, 54, 602, 70), 33, "INFO ENNEMI", "timesbd.ttf", 7, 1, dict(gras=True)),
    ((668, 54, 768, 70), 33, "COMMANDE", "timesbd.ttf", 8, 3, dict(gras=True)),
    ((604, 54, 666, 70), 33, "TURBO", "timesbd.ttf", 8, 6, dict(gras=True)),
    ((513, 72, 572, 86), 33, "TURBO", "arialbd.ttf", 8, 2, dict(gras=True)),
]
# Effets communs du terrain (ef/esp/us/cfdef.esp) : (vues, mot)
CFDEF = [
    (["165", "166", "167", "168"], ((0, 0, 128, 26), 0, "ATTENTION!", "segoeuil.ttf", 13, 1,
                                    dict(halo=0, seuil=100, voisin=True, net=0.3))),
    (["42", "43", "44"], ((2, 9, 64, 21), 1, "BLOQUÉ", "bahnschrift.ttf", 8, 2,
                          dict(halo=0, seuil=60, voisin=True, sombre=True))),
]


def ligne(texte, police, cap, haut_libre=4, sx=1.0):
    """Couverture 0-1 d'une ligne de texte, majuscules de `cap` lignes, avec `haut_libre` lignes au-dessus
    pour les accents (tracé à 8 fois la taille, puis réduit)."""
    from PIL import ImageDraw, ImageFont
    k = 8
    taille = 10
    while True:
        f = ImageFont.truetype(f"C:/Windows/Fonts/{police}", taille * k)
        im = Image.new("L", (taille * k * 2, taille * k * 3), 0)
        ImageDraw.Draw(im).text((taille * k, taille * k), "E", font=f, fill=255)
        ys = np.nonzero(np.array(im).any(axis=1))[0]
        if ys[-1] - ys[0] + 1 >= cap * k:
            break
        taille += 1
    W = taille * k * (len(texte) + 2)
    im = Image.new("L", (W, taille * k * 3), 0)
    ImageDraw.Draw(im).text((taille * k, taille * k), texte, font=f, fill=255)
    a = np.array(im)
    xs = np.nonzero(a.any(axis=0))[0]
    a = a[ys[0] - haut_libre * k:ys[0] + cap * k, xs[0]:xs[-1] + 1]
    w = max(1, round(a.shape[1] / k * sx))
    return np.array(Image.fromarray(a).resize((w, cap + haut_libre), Image.BOX)) / 255.0


# Menu de l'écran titre (mnu/us/titleobj.xtx, 3 vues) : lignes centrées sur x = 61, sans doute dans un
# cadre de 122 px ; « NOUVELLE PARTIE » n'y tiendrait pas.
TITRE = [  # (haut des majuscules, hauteur, texte, police)
    (3, 13, "NOUVEAU JEU", "arial.ttf"),
    (21, 13, "CONTINUER", "arial.ttf"),
    (39, 13, "DONNÉES", "arial.ttf"),
    (78, 8, "DISQUE 1", "arialbd.ttf"),
    (96, 8, "DISQUE 2", "arialbd.ttf"),
]


def menu_titre():
    P = Planche("mnu/us/titleobj.xtx", ["01", "02", "03"])
    alpha = P.keys[:, 0, 3]
    vide, plein = int(np.argmin(alpha)), int(np.argmax(alpha))
    P.cl[:106] = vide
    for haut, cap, texte, police in TITRE:
        libre = min(4, haut)
        cov = ligne(texte, police, cap, libre)
        if cov.shape[1] > 120:  # resserré pour tenir dans le cadre
            cov = ligne(texte, police, cap, libre, sx=120 / cov.shape[1])
        x = int(round(61 - cov.shape[1] / 2))
        P.peint(x, haut - libre, cov, 0, plein, fond=vide)
    P.ecrit(OUT)
    return P


def planches():
    n = 0
    for f in ("window0", "window1", "window2"):
        P = Planche(f"mnu/us/{f}.xtx", [f"{i:02d}" for i in range(1, 38)])
        for zone, ref, texte, police, lw, sp, opt in FENETRES:
            remplace_mot(P, zone, ref, texte, police, lw, sp, **opt)
        P.ecrit(OUT)
        n += len(P.vues)
    for vues, (zone, ref, texte, police, lw, sp, opt) in CFDEF:
        P = Planche("ef/esp/us/cfdef.esp", vues)
        remplace_mot(P, zone, ref, texte, police, lw, sp, **opt)
        P.ecrit(OUT)
        n += len(vues)
    menu_titre()
    return n + 3


# Écran de fin de partie (mnu/us/gameov1.jpg, JPEG plein écran sans forme éditable : fichier entier dans files/).
# Lettres espacées gris clair à ombre portée, centre de ligne y = 223 ; l'anglais occupe y 208-237.
FIN = dict(texte="FIN DE PARTIE", police="timesbd.ttf", cap=14, pas=30, haut=216, ombre=(2, 3))


def fin_de_partie():
    from PIL import ImageDraw, ImageFilter, ImageFont
    src = Image.open(BRUT / "mnu/us/gameov1.jpg")
    a = np.array(src.convert("RGB")).astype(float)
    # efface la ligne anglaise : interpolation verticale entre les fonds lissés au-dessus et au-dessous
    y0, y1 = 205, 246
    lisse = lambda y: np.array(Image.fromarray(a[y - 2:y + 1].mean(0).astype(np.uint8)[None]).filter(
        ImageFilter.BoxBlur(6))).astype(float)[0]
    haut, bas = lisse(y0), lisse(y1 + 2)
    gen = np.random.default_rng(3)
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0)
        a[y] = haut * (1 - t) + bas * t + gen.normal(0, 1.6, (a.shape[1], 1))
    # texte tracé à 8 fois la taille : chaque lettre centrée sur sa place, espaces d'un pas
    k, taille = 8, 10
    while True:
        f = ImageFont.truetype(f"C:/Windows/Fonts/{FIN['police']}", taille * k)
        if f.getbbox("E")[3] - f.getbbox("E")[1] >= FIN["cap"] * k:
            break
        taille += 1
    W, H = a.shape[1], a.shape[0]
    grand = Image.new("L", (W * k, H * k), 0)
    dr = ImageDraw.Draw(grand)
    lettres = FIN["texte"]
    x = W / 2 - (len(lettres) - 1) * FIN["pas"] / 2
    for c in lettres:
        if c != " ":
            b = f.getbbox(c)
            dr.text((x * k - (b[0] + b[2]) / 2, FIN["haut"] * k - f.getbbox("E")[1]), c, font=f, fill=255)
        x += FIN["pas"]
    cov = np.array(grand.resize((W, H), Image.BOX)).astype(float) / 255
    # ombre portée floue, puis lettres en dégradé vertical (plus claires en haut)
    dx, dy = FIN["ombre"]
    om = np.roll(np.roll(cov, dy, 0), dx, 1)
    om = np.array(Image.fromarray((om * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.7))) / 255.0
    a = a * (1 - 0.9 * om[..., None]) + np.array([30, 36, 42]) * 0.9 * om[..., None]
    ys = np.arange(H)[:, None, None]
    t = np.clip((ys - FIN["haut"]) / FIN["cap"], 0, 1)
    teinte = np.array([200, 204, 208]) * (1 - t) + np.array([150, 158, 166]) * t
    a = a * (1 - cov[..., None]) + teinte * cov[..., None]
    out = ROOT / "traductions/x3-fr/files/mnu/us/gameov1.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    img = Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8))
    # mêmes tables de quantification et sous-échantillonnage que l'original (JPEG de base, lu par le jeu)
    img.save(out, "JPEG", qtables=src.quantization, subsampling=JpegImagePlugin.get_sampling(src), optimize=False)
    return out


def main():
    # deux titres écrits plus petit : leurs lettres ne servent qu'en dernier recours (N)
    petits = {"ce003_999.esd", "ce013_999.esd"}
    ordre = [d for d in SERIF if d not in petits] + sorted(petits)
    titres = Style("titres", [(ESD + d, SERIF[d]) for d in ordre], "titres", False)
    grandes = {"Orbital Elevator", "CAT Testing Ground", "Dabrye Mine", "Limestone Cave", "Labyrinthos"}
    grand = Style("grandes sous-zones", [(MAP + d, t) for d, t in GOTHIC.items() if t in grandes], "zones", True)
    petit = Style("petites sous-zones", [(MAP + d, t) for d, t in GOTHIC.items() if t not in grandes], "zones", True)
    faits, zones = [], set()
    for d, t in list((ESD + k, v) for k, v in SERIF.items()) + list((MAP + k, v) for k, v in SERIF_MAP.items()):
        if FR[t] == t:
            continue
        st = compose(titres, FR[t])
        ecrit(st, d)
        faits.append((d, t))
    for k, t in GOTHIC.items():
        style, taille = (grand, 2) if t in grandes else (petit, 1)
        st = compose(style, FR[t], taille)
        f, m = k.split(".esp#")
        cibles = [k] + [f"{c}.esp#{m}" for c in GOTHIC_COPIES.get(f, [])]
        cibles += [f"{c}.esp#{int(m) + n}" for c, (s, n) in GOTHIC_SHIFT.items() if s == f]
        for c in cibles:
            ecrit(st, MAP + c)
            faits.append((MAP + c, t))
            zones.add(MAP + c)
    # la phrase « Press ● button to enter this area. », la même dans toutes les cartes à sous-zones
    phrase = phrase_entree()
    vus = set()
    for d, t in faits:
        if d in zones and d not in vus:
            vus.add(d)
            p = OUT / d / "04.png"
            Image.fromarray(phrase, "RGBA").save(p)
    n = planches()
    print(f"{len(faits)} noms de lieux, {len(vus)} phrases d'entrée, {n} vues de planches écrites dans "
          f"{OUT.relative_to(ROOT)}")
    print("fin de partie :", fin_de_partie().relative_to(ROOT))
    if "montre" in sys.argv[1:]:
        montre(faits)


def montre(faits):
    vus, lignes = set(), []
    for d, t in faits:
        if t in vus:
            continue
        vus.add(t)
        for src in (SRC / d, OUT / d):
            a = Image.open(src / "01.png").convert("RGBA")
            b = Image.open(src / "02.png").convert("RGBA")
            fond = Image.new("RGBA", a.size, (70, 90, 110, 255))
            if a.size[1] == 32:  # titres : ombre puis texte en addition
                fond.alpha_composite(a)
                arr = np.minimum(255, np.array(fond).astype(int) + np.array(b).astype(int))
                arr[..., 3] = 255
                fond = Image.fromarray(arr.astype(np.uint8))
            else:  # sous-zones : ombre décalée puis texte
                sh = Image.new("RGBA", a.size, (0, 0, 0, 0))
                sh.paste(b, (2, 2))
                fond.alpha_composite(sh)
                fond.alpha_composite(a)
            lignes.append(fond.convert("RGB"))
    W = 2 * 256 + 8
    H = sum(l.size[1] for l in lignes[::2]) + 2 * len(lignes)
    planche = Image.new("RGB", (W, H), (255, 255, 255))
    y = 0
    for i in range(0, len(lignes), 2):
        planche.paste(lignes[i], (0, y))
        planche.paste(lignes[i + 1], (264, y))
        y += lignes[i].size[1] + 2
    out = ROOT / "work/x3-images.png"
    planche.resize((W * 2, H * 2), Image.NEAREST).save(out)
    print("planche :", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
