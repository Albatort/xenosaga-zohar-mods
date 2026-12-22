"""Images redessinées de x1 -> traductions/x1-fr/textures.

Logo « Boost » du combat (data/yamamoto/stat/stat.xtx) -> « Turbo » (vocabulaire de x2).
Commandes du combat (data/yamamoto/stat/manu.xtx, une seule vue) : ITEM, MOVE, GUARD -> OBJET, BOUGER,
GARDE, avec les lettres de l'image (B et J fabriqués d'après R et U). ETHER, A.G.W.S. et W-ACT restent.

La planche est en 8 bits, vue par 7 palettes et 4 adresses de base : la mémoire va par pages de
128 x 64 pixels, et une base plus grande de 0x20 montre les mêmes pixels une page plus tôt (vers_vue). On retrouve l'indice de chaque pixel d'après ses couleurs
dans toutes les vues (comme x3_images.Planche), on redessine dans la vue 00, puis on réécrit toutes les vues.

Sources : bin/zmod extract --game x1 --data-dir work/en/x1 extract/en/x1img "data/yamamoto/**"

    python tools/x1_images.py [montre]   # montre : work/x1-images.png (avant / après, agrandi)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "extract/en/x1img/textures"
OUT = ROOT / "traductions/x1-fr/textures"
STAT = "data/yamamoto/stat/stat.xtx"
VUES = {"00": 0, "01": 0, "02": 0xC0, "03": 0xC0, "04": 0xC0, "05": 0x40, "06": 0x80}  # vue -> base
ZONE = (912, 92, 1012, 128)  # x0, y0, x1, y1 du logo dans la vue 00 (base 0)
FONTS = Path("C:/Windows/Fonts")


def vers_vue(b, X, Y):
    """Coordonnées dans la vue de base b du pixel (X, Y) de la vue 00 (base 0). La mémoire va par pages
    de 128 x 64 pixels, 8 par rangée ; une base plus grande de 0x20 recule d'une page."""
    P = (Y // 64) * 8 + X // 128 - b // 0x20
    x, y = (P % 8) * 128 + X % 128, (P // 8) * 64 + Y % 64
    return x, y, (P >= 0) & (y < 256)


def images():
    return {v: np.array(Image.open(SRC / STAT / f"{v}.png").convert("RGBA")) for v in VUES}


def enregistre(img):
    for v, im in img.items():
        p = OUT / STAT / f"{v}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(im.astype(np.uint8), "RGBA").save(p)


class Planche:
    """Une zone de la planche (coordonnées de la vue 00), suivie dans toutes les vues qui la montrent."""

    def __init__(self, zone, img):
        x0, y0, x1, y1 = zone
        self.img = img
        Y, X = np.mgrid[y0:y1, x0:x1]
        self.vues, st = [], []
        for v, b in VUES.items():
            xs, ys, ok = vers_vue(b, X, Y)
            if ok.all():
                self.vues.append((v, ys, xs))
                st.append(img[v][ys, xs])
        st = np.stack(st)
        V, H, W, _ = st.shape
        keys, inv = np.unique(st.transpose(1, 2, 0, 3).reshape(H * W, V * 4), axis=0, return_inverse=True)
        self.keys = keys.reshape(len(keys), V, 4).astype(int)
        self.cl = inv.reshape(H, W)
        self.orig = self.cl.copy()
        self.freq = np.bincount(inv.ravel(), minlength=len(keys))

    def rgba(self, cl=None):
        return self.keys[self.cl if cl is None else cl][..., 0, :]

    def indice(self, c):
        """Indice dont la couleur (vue 00) est la plus proche de c ; à égalité, le plus fréquent."""
        d = ((self.keys[:, 0, :] - np.array(c)) ** 2).sum(1)
        m = d.min()
        ok = np.where(d == m)[0]
        return ok[np.argmax(self.freq[ok])]

    def ecrit(self):
        for n, (v, ys, xs) in enumerate(self.vues):
            self.img[v][ys, xs] = self.keys[self.cl][..., n, :]


def classe(c):
    r, g, b, a = (int(x) for x in c)
    if a < 10:
        return "."
    if r + g + b < 150:
        return "#"
    if min(r, g, b) > 170:
        return "w"
    if r > g + 50:
        return "r"
    if b > r + 30:
        return "b"
    return "o"


def trait(P):
    """Le trait sous le mot : bande inclinée (pente 1/10), dégradé horizontal bleu -> blanc.
    Renvoie (masque, couleur par colonne) en coordonnées de la zone."""
    x0, y0, x1, y1 = ZONE
    H, W = P.cl.shape
    m = np.zeros((H, W), bool)
    for y in range(H):
        for x in range(W):
            X, Y = x + x0, y + y0
            haut = 117 - (X - 928) / 10.4      # bord supérieur (caché sous les lettres)
            bas = 126 - (X - 930) / 10.4       # bord inférieur
            gauche = 922 + (Y - 118)           # bout gauche, à 45°
            droite = 990 + (Y - 111) * 2       # bout droit
            if Y >= 118 and X < gauche:
                continue
            if Y < 118 and X < 928 - (118 - Y) * 6:
                continue
            if haut - 0.5 <= Y <= bas + 0.5 and X <= droite and X >= 920:
                m[y, x] = True
    # couleur par colonne : pixels visibles du trait (bleus ou blancs, loin du contour)
    rgba = P.rgba(P.orig)
    cols = {}
    for x in range(W):
        vus = [rgba[y, x] for y in range(H) if m[y, x] and classe(rgba[y, x]) in "bw"
               and all(classe(rgba[yy, x]) in "bw." for yy in range(max(0, y - 1), min(H, y + 2)))]
        if vus:
            cols[x] = np.median(np.array(vus), axis=0)
    xs = sorted(cols)
    couleur = np.zeros((W, 4))
    for x in range(W):
        if x in cols:
            couleur[x] = cols[x]
        else:  # plus proche colonne connue
            couleur[x] = cols[min(xs, key=lambda k: abs(k - x))]
    lisse = couleur.copy()  # moyenne glissante : un dégradé régulier
    for x in range(W):
        lisse[x] = couleur[max(0, x - 6):x + 7].mean(0)
    return m, lisse


def mot(texte, police, taille, pente=0.25):
    """Couverture 0-1 du mot (avant contour), penché, en coordonnées libres."""
    f = ImageFont.truetype(str(FONTS / police), taille)
    l, t, r, b = f.getbbox(texte)
    im = Image.new("L", (r - l + 20 + int(pente * (b - t)), b - t + 10), 0)
    ImageDraw.Draw(im).text((10 - l, 5 - t), texte, font=f, fill=255)
    if pente:
        w, h = im.size
        im = im.transform((w, h), Image.AFFINE, (1, pente, -pente * h, 0, 1, 0), Image.BICUBIC)
    a = np.array(im) / 255.0
    ys, xs = np.where(a > 0.05)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def logo(P, texte="Turbo", police="segoescb.ttf", taille=40, pente=0.2, boite=(926, 96, 1003, 122), graisse=0):
    x0, y0, x1, y1 = ZONE
    H, W = P.cl.shape
    fond = P.indice((0, 0, 0, 0))
    m, couleur = trait(P)
    P.cl[:] = P.orig
    # on efface lettres et trait (tout ce qui n'est pas transparent dans le rectangle du logo)
    for y in range(H):
        for x in range(W):
            X, Y = x + x0, y + y0
            if 920 <= X <= 1007 and 96 <= Y <= 126:
                P.cl[y, x] = fond
    for y in range(H):
        for x in range(W):
            if m[y, x]:
                P.cl[y, x] = P.indice(couleur[x])
    a = mot(texte, police, taille, pente)
    bw, bh = boite[2] - boite[0] - 2 * graisse, boite[3] - boite[1] - 2 * graisse
    k = min(bw / a.shape[1], bh / a.shape[0])  # proportions de la police gardées
    nw, nh = round(a.shape[1] * k), round(a.shape[0] * k)
    a = np.pad(a, 2)
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((nw + 4, nh + 4), Image.LANCZOS)
    for _ in range(graisse):  # traits plus gras, comme l'original
        im = im.filter(ImageFilter.MaxFilter(3))
    a = np.array(im) / 255.0
    h, w = a.shape
    pos = (boite[0] - 2 + graisse, boite[3] - graisse - nh - 2)  # calé en bas à gauche
    # contour noir : dilatation de 1 px, plus une ombre décalée vers le bas à droite
    m8 = Image.fromarray((a > 0.35).astype(np.uint8) * 255)
    bord = np.array(m8.filter(ImageFilter.MaxFilter(3))) > 0
    ombre = np.zeros_like(bord)
    ombre[1:, 1:] = bord[:-1, :-1]
    contour = bord | ombre
    rouge, rose, blanc = np.array([236, 66, 42, 255.]), np.array([246, 150, 140, 255.]), np.array([252, 236, 236, 255.])
    noir = np.array([16, 12, 16, 255.])
    px, py = pos[0] - x0, pos[1] - y0
    for j in range(h + 1):
        for i in range(w + 1):
            if j >= h or i >= w:
                continue
            yy, xx = py + j, px + i
            if not (0 <= yy < H and 0 <= xx < W):
                continue
            c = a[j, i]
            if contour[j, i] and c < 0.35:
                P.cl[yy, xx] = P.indice(noir)
            elif c >= 0.35:
                t = j / max(1, h - 1)  # rouge en haut, blanc en bas
                if t < 0.55:
                    col = rouge + (rose - rouge) * (t / 0.55)
                else:
                    col = rose + (blanc - rose) * ((t - 0.55) / 0.45)
                P.cl[yy, xx] = P.indice(col)
    return a.shape


def montre(P):
    x0, y0, x1, y1 = ZONE
    av, ap = P.rgba(P.orig), P.rgba()
    bg = np.zeros_like(av, dtype=float)
    bg[...] = (40, 40, 60, 255)
    out = []
    for r in (av, ap):
        al = r[..., 3:4] / 255.0
        out.append((r * al + bg * (1 - al)).astype(np.uint8))
    im = Image.fromarray(np.concatenate(out, axis=0)[..., :3])
    im = im.resize((im.width * 6, im.height * 6), Image.NEAREST)
    p = ROOT / "work/x1-images.png"
    im.save(p)
    print(p)


# --- Commandes : lettres carrées de 14 lignes, ombre décalée vers le bas et la droite ---

MANU = "data/yamamoto/stat/manu.xtx"
LIGNES = {"ETHER": 2, "ITEM": 22, "MOVE": 42, "GUARD": 102}  # haut des lettres
X0, X1, CENTRE = 143, 247, 194.5  # colonnes des mots ; ils sont centrés
COMMANDES = {"ITEM": "OBJET", "MOVE": "BOUGER", "GUARD": "GARDE"}
LARGEUR_MAX = X1 - X0 - 4


def est_texte(a):
    return (a[..., 3] > 0) & (a[..., 1] > 150)


def glyphes(a):
    """Lettres des mots anglais : masques 14 x l, découpés aux colonnes vides."""
    g = {}
    for mot, y in LIGNES.items():
        m = est_texte(a[y:y + 14, X0:X1])
        cols = m.any(0)
        runs, x = [], 0
        while x < len(cols):
            if cols[x]:
                d = x
                while x < len(cols) and cols[x]:
                    x += 1
                runs.append(m[:, d:x])
            x += 1
        assert len(runs) == len(mot), (mot, len(runs))
        for c, r in zip(mot, runs):
            g.setdefault(c, r)
    # B : R fermé en bas ; J : U sans le haut de la branche gauche
    B = g["R"].copy()
    B[12:14, :] = True
    B[12:14, -1] = False
    B[13, 0] = False
    g["B"] = B
    J = g["U"].copy()
    J[:8, :5] = False
    g["J"] = J
    return g


def serre(m):
    """Retire une colonne au milieu d'une lettre (barres horizontales seulement)."""
    w = m.shape[1]
    for x in range(w // 2, w - 5):
        if not any((m[:, x] != m[:, x + 1])):
            return np.delete(m, x, 1)
    return m


def commandes():
    a = np.array(Image.open(SRC / MANU / "00.png").convert("RGBA")).astype(int)
    g = glyphes(a)
    # couleurs par ligne de la lettre (texte) et de l'ombre, prises sur ETHER
    y = LIGNES["ETHER"]
    zone = a[y:y + 15, X0:X1]
    t = est_texte(zone)
    ombre_ok = (zone[..., 3] > 0) & ~t
    coul_t = [np.median(zone[j][t[j]], 0) if t[j].any() else None for j in range(15)]
    coul_o = [np.median(zone[j][ombre_ok[j]], 0) if ombre_ok[j].any() else None for j in range(15)]
    for j in range(15):
        coul_t[j] = coul_t[j] if coul_t[j] is not None else coul_t[j - 1]
        coul_o[j] = coul_o[j] if coul_o[j] is not None else coul_o[j - 1]
    for en, fr in COMMANDES.items():
        lettres = [g[c] for c in fr]
        while sum(l.shape[1] for l in lettres) + 2 * (len(lettres) - 1) > LARGEUR_MAX:
            lettres = [serre(l) for l in lettres]
        mot = np.concatenate(sum([[l, np.zeros((14, 2), bool)] for l in lettres], [])[:-1], 1)
        h, w = mot.shape
        x = round(CENTRE - w / 2)
        y = LIGNES[en]
        a[y:y + 15, X0:X1] = 0  # efface le mot anglais (lettres et ombre)
        texte = np.zeros((16, w + 3), bool)
        texte[:14, :w] = mot
        ombre = np.zeros_like(texte)
        for dx, dy in ((1, 1), (2, 1)):
            ombre[dy:, dx:] |= texte[:-dy, :-dx]
        ombre &= ~texte
        for j in range(15):
            for i in range(w + 3):
                if texte[j, i]:
                    a[y + j, x + i] = coul_t[j]
                elif ombre[j, i]:
                    a[y + j, x + i] = coul_o[j]
    p = OUT / MANU / "00.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(a.astype(np.uint8), "RGBA").save(p)
    print(f"commandes {', '.join(COMMANDES.values())} -> {p}")
    return a


# --- Bandeau « L1◀CHANGE ... BOOST▶R1 » (même planche) : lettres de 6 px, une bande de 8 colonnes chacune ---

BANDEAU = (100, 174, 250, 187)  # zone, vue 00
BANDES = {"C": 105, "H": 113, "A": 121, "N": 129, "G": 137, "B": 183, "O": 191, "S": 207}  # début, 8 colonnes
BANDES_L = {"E": (145, 152), "T": (215, 224)}  # (début, fin) : E étroit, T large
BARRE = 170  # colonne de barre vide


def bandeau(img):
    """L1◀CHANGE -> L1◀CHANGER, BOOST▶R1 -> TURBO▶R1 (U d'après O, R d'après B et A)."""
    P = Planche(BANDEAU, img)
    x0, y0 = BANDEAU[:2]
    o = P.orig

    def bande(c):
        if c == "U":
            u = bande("O").copy()
            fond = o[:, BARRE - x0]
            u[1, 3:5] = fond[1]  # ligne du contour au-dessus des jambages
            u[2:4] = u[5]         # haut ouvert : le motif des côtés
            return u
        if c == "R":  # haut du B, bas du A (le R de R1 est plus gras)
            r = bande("B").copy()
            r[7:] = bande("A")[7:]
            return r
        d, f = BANDES_L.get(c, (BANDES.get(c), BANDES.get(c, 0) + 8))
        return o[:, d - x0:f - x0]

    gauche = np.concatenate([bande(c) for c in "CHANGER"], 1)
    droite = np.concatenate([bande(c) for c in "TURBO"], 1)
    debut, fin = 105, 224  # de C au bout de T (▶ commence après)
    n = fin - debut - gauche.shape[1] - droite.shape[1]
    assert n >= 0, "CHANGER et TURBO ne tiennent pas"
    barre = np.repeat(o[:, BARRE - x0:BARRE - x0 + 1], n, 1)
    P.cl[:, debut - x0:fin - x0] = np.concatenate([gauche, barre, droite], 1)
    P.ecrit()
    return P


# --- HI-CRITICAL -> HI-CRITIQUE : lettres dessinées à la main, recomposées par bandes de colonnes ---

HICRIT = (153, 24, 254, 42)  # zone, vue 00 ; lettres sur les lignes 28-36


def hi_critique(img):
    """Garde HI-CRITI, remplace CAL par QUE : U = H sans barre du milieu, avec la barre du bas de C ;
    Q = U fermé en haut, avec une queue ; E = H sans jambage droit, avec les barres de C."""
    P = Planche(HICRIT, img)
    x0, y0 = HICRIT[:2]
    o = P.orig

    def cols(a, b):
        return o[:, a - x0:b - x0 + 1].copy()

    def lig(y):
        return y - y0

    fond = P.indice((0, 0, 0, 0))
    vide = cols(219, 220)              # deux colonnes de plaque entre deux lettres
    U = cols(158, 165)                  # H : jambages en 0-1 et 6-7
    U[lig(32):lig(34), 2:6] = U[lig(30), 2:6]           # sans barre du milieu
    U[lig(36), 2:6] = o[lig(36), 186 - x0:190 - x0]     # barre du bas (C)
    U[lig(37), 2:6] = o[lig(37), 184 - x0:188 - x0]     # son ombre
    Q = U.copy()
    Q[lig(28), 2:6] = o[lig(28), 186 - x0:190 - x0]     # barre du haut (C)
    Q[lig(29), 2:6] = o[lig(29), 186 - x0:190 - x0]
    blanc = o[lig(28), 186 - x0]
    gap_q = vide.copy()
    Q[lig(34), 4] = Q[lig(35), 5] = blanc               # queue du Q, en diagonale
    gap_q[lig(37), 0] = blanc
    E = cols(158, 165)                  # H : jambage gauche, barre du milieu
    for y in range(29, 36):
        if y not in (32, 33):
            E[lig(y), 6:8] = o[lig(y), 219 - x0]       # sans jambage droit
    E[lig(32), 6:8] = o[lig(32), 219 - x0]
    E[lig(33), 6:8] = o[lig(33), 219 - x0]
    for y, src in ((28, 186), (29, 186), (36, 185), (37, 184)):  # barres du haut et du bas (C)
        E[lig(y), 2:8] = o[lig(y), src - x0:src - x0 + 6]
    E = np.concatenate([E, vide[:, :1]], 1)
    bord = cols(155, 157)[:, ::-1]      # bord gauche de la plaque HI, retourné
    neuf = np.concatenate([vide, Q, gap_q, U, vide, E, bord], 1)
    P.cl[:, 219 - x0:] = fond
    P.cl[:, 219 - x0:219 - x0 + neuf.shape[1]] = neuf
    P.ecrit()
    return P


# --- Messages de dégâts (x1_dmgMsgUVTbl) : lettres claires d'un seul indice, contour sombre d'un pixel ---

MESSAGES = (128, 205, 210, 252)
CASES = {"CRTC": (132, 209, 43), "REV": (175, 209, 31), "ST": (132, 223, 43), "DEF": (175, 223, 31),
         "MISS": (132, 237, 43)}
NOUVEAUX = {"CRTC": "CRIT", "REV": "INV", "MISS": "RATE"}  # REV : dégâts inversés en soins ; ST, DEF restent


def messages(img):
    P = Planche(MESSAGES, img)
    x0, y0 = MESSAGES[:2]
    r = P.rgba(P.orig)
    clair = (r[..., :3].min(-1) > 150) & (r[..., 3] > 0)
    sombre = (r[..., 3] > 0) & ~clair & (r[..., :3].sum(-1) < 120)
    i_clair = np.bincount(P.orig[clair]).argmax()
    i_sombre = np.bincount(P.orig[sombre]).argmax()
    fond = P.indice((0, 0, 0, 0))
    g = {}
    for mot, (x, y, w) in CASES.items():
        m = clair[y + 1 - y0:y + 13 - y0, x - x0:x + w - x0]
        c = m.any(0)
        runs, i = [], 0
        while i < len(c):
            if c[i]:
                d = i
                while i < len(c) and c[i]:
                    i += 1
                runs.append(m[:, d:i])
            i += 1
        assert len(runs) == len(mot), (mot, len(runs))
        for ch, run in zip(mot, runs):
            g.setdefault(ch, run)
    A = np.zeros((12, 9), bool)          # sommet arrondi, barre au milieu
    A[0, 2:7] = A[1, 1:8] = True
    A[2:, 0:2] = A[2:, 7:9] = True
    A[6:8, :] = True
    g["A"] = A
    N = np.zeros((12, 9), bool)
    N[:, 0:2] = N[:, 7:9] = True
    for j in range(12):
        k = 2 + round(j * 3 / 11)
        N[j, k:k + 2] = True
    g["N"] = N
    for en, fr in NOUVEAUX.items():
        x, y, w = CASES[en]
        lettres = [g[c] for c in fr]
        ecart = 2 if sum(l.shape[1] for l in lettres) + 2 * (len(lettres) - 1) <= w - 2 else 1
        mot = np.concatenate(sum([[l, np.zeros((12, ecart), bool)] for l in lettres], [])[:-1], 1)
        assert mot.shape[1] <= w - 2, (fr, mot.shape[1], w)
        case = np.zeros((14, w), bool)
        case[1:13, 1:1 + mot.shape[1]] = mot
        bord = np.array(Image.fromarray(case.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
        zone = P.cl[y - y0:y + 14 - y0, x - x0:x + w - x0]
        zone[:] = fond
        zone[bord] = i_sombre
        zone[case] = i_clair
    P.ecrit()
    return P


# Menu de l'écran titre (data/yajima/title_obj.xtx, 120 x 72, opaque) : une rangée de 18 px par entrée,
# « New Game » puis « Continue », gris 62 sur blanc, capitales de 11 px (y 4 à 14 de la rangée), centrées
# vers x = 60. « Options » est dessiné par Zohar (title_options_label.inc), même mot en français.
TITRE = Path("data/yajima/title_obj.xtx")
MENU_TITRE = ["Nouvelle partie", "Continuer"]


def menu_titre():
    from PIL import ImageDraw, ImageFont
    src = Image.open(SRC / TITRE / "00.png").convert("RGBA")
    a = np.array(src).astype(float)
    k, cap, haut = 8, 11, 4
    taille = 8
    while True:
        f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", taille * k)
        b = f.getbbox("N")
        if b[3] - b[1] >= cap * k:
            break
        taille += 1
    for rang, texte in enumerate(MENU_TITRE):
        y0 = rang * 18
        grand = Image.new("L", (120 * k, 18 * k), 0)
        bb = f.getbbox(texte)
        largeur = (bb[2] - bb[0]) / k
        assert largeur <= 116, (texte, largeur)
        x = 60 - largeur / 2
        ImageDraw.Draw(grand).text((x * k - bb[0], haut * k - f.getbbox("N")[1]), texte, font=f, fill=255)
        cov = np.array(grand.resize((120, 18), Image.BOX)).astype(float)[..., None] / 255
        a[y0:y0 + 18, :, :3] = 255 * (1 - cov) + 62 * cov
    out = OUT / TITRE / "00.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), "RGBA").save(out)
    return out


def main():
    img = images()
    P = Planche(ZONE, img)
    logo(P)
    P.ecrit()
    Q = bandeau(img)
    H = hi_critique(img)
    M = messages(img)
    enregistre(img)
    print(f"HI-CRITIQUE : {len(H.vues)} vues ; messages CRIT, INV, RATE : {len(M.vues)} vues")
    print(f"bandeau L1 CHANGER, TURBO R1 : {len(Q.vues)} vues")
    print(f"logo Turbo : {len(P.vues)} vues de {STAT} -> {OUT}")
    a = commandes()
    print("menu titre :", menu_titre().relative_to(ROOT))
    if "montre" in sys.argv[1:]:
        montre(P)
        r = np.concatenate([Q.rgba(Q.orig), Q.rgba()], 0)
        al = r[..., 3:4] / 255.0
        im = Image.fromarray((r * al + np.array([40, 40, 60, 255]) * (1 - al)).astype(np.uint8)[..., :3])
        im.resize((im.width * 6, im.height * 6), Image.NEAREST).save(ROOT / "work/x1-bandeau.png")
        for nom, Z in (("hicrit", H), ("messages", M)):
            r = np.concatenate([Z.rgba(Z.orig), Z.rgba()], 1)
            al = r[..., 3:4] / 255.0
            im = Image.fromarray((r * al + np.array([0, 0, 0, 255]) * (1 - al)).astype(np.uint8)[..., :3])
            im.resize((im.width * 6, im.height * 6), Image.NEAREST).save(ROOT / f"work/x1-{nom}.png")
        print(ROOT / "work/x1-bandeau.png")
        av = Image.open(SRC / MANU / "00.png").convert("RGBA")
        ap = Image.fromarray(a.astype(np.uint8), "RGBA")
        out = Image.new("RGBA", (260, 280), (40, 40, 60, 255))
        for k, im in enumerate((av, ap)):
            c = im.crop((0, 0, 260, 140))
            out.alpha_composite(c, (0, 140 * k))
        out = out.resize((out.width * 4, out.height * 4), Image.NEAREST)
        out.save(ROOT / "work/x1-commandes.png")
        print(ROOT / "work/x1-commandes.png")


if __name__ == "__main__":
    main()
