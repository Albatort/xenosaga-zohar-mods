"""Sous-titres des cinématiques de x1 : de l'image des vidéos de Noug vers du texte horodaté.

Le lecteur de cinématiques de x1 lit un fichier NOM.cap à côté de chaque data\\movie\\mpeg2\\NOM.pss
(game_movie.c de Zohar) et l'affiche en bas de l'image ; le disque américain n'en a aucun, d'où les
sous-titres incrustés par Noug. On les retrouve en comparant ses vidéos aux originales, on les lit par OCR,
et on garde le texte dans tools/x1_trad/sous-titres/<film>.txt, d'où sortent les .cap.

    python tools/x1_soustitres.py detecte [film...]   # work/x1-st/<film>/ : images des sous-titres, horaires
    python tools/x1_soustitres.py ocr [film...]       # OCR de Windows (tools/ocr.ps1) -> work/x1-st/<film>/ocr.json
    python tools/x1_soustitres.py ecrit [film...]     # -> tools/x1_trad/sous-titres/<film>.txt (n'écrase pas)
    python tools/x1_soustitres.py corrige             # applique tools/x1_trad/sous-titres/corrections.txt
    python tools/x1_soustitres.py planche <film>      # work/x1-st/<film>.png : images et texte, pour relire
    python tools/x1_soustitres.py cap [dossier]       # .cap de tous les films (accents en #xx), work/x1-cap par défaut

Sources : extract/en/x1vid (bin/zmod extract ... "data/movie/mpeg2/<film>.pss") et mods/x1-fr-complement.
Format des .txt : une ligne par sous-titre, « début fin texte », en images (29,97 par seconde, comme le
compteur du lecteur) ; « \\ » coupe la ligne ; # en tête : commentaire.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "extract/en/x1vid/movies/data/movie/mpeg2"
FR = ROOT / "mods/x1-fr-complement/movies/data/movie/mpeg2"
WORK = ROOT / "work/x1-st"
TXT = ROOT / "tools/x1_trad/sous-titres"
CAP = ROOT / "work/x1-cap"

BANDE = (300, 420)   # lignes où Noug écrit
ECART = 60           # écart de luminance qui compte
MIN_PX = 250         # pixels changés pour qu'un sous-titre soit là
MIN_IMAGES = 6       # plus court : bruit
SEUIL_CHANGE = 0.5   # recouvrement des masques sous lequel le sous-titre a changé


def films(args):
    return args or sorted(p.name[:-4] for p in FR.iterdir())


def images(p):
    import av
    c = av.open(str(p))
    s = c.streams.video[0]
    s.thread_type = "AUTO"
    for f in c.decode(s):
        yield f.to_ndarray(format="rgb24")


def lettres(a, b):
    """Lettres de Noug (blanches, ombrées) dans la bande : blanches que l'original n'a pas, ou blanches bordées
    de l'ombre que l'original n'a pas (sur un fond clair, l'intérieur des lettres ne change presque pas)."""
    ga, gb = a.astype(int).mean(-1), b.astype(int).mean(-1)
    blanc = gb > 185
    ombre = (ga - gb > ECART) & (gb < 110)
    pres = np.array(Image.fromarray(ombre.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
    return blanc & ((gb - ga > ECART) | pres)


def dilate(m, k=3):
    return np.array(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(k))) > 0


def cadre(m):
    """Cadre du texte : lignes et colonnes assez remplies (le bruit est clairsemé)."""
    rows = np.where(m.sum(1) >= 4)[0]
    if len(rows) == 0:
        return None
    t, b = rows.min(), rows.max()
    cols = np.where(m[t:b + 1].sum(0) >= 1)[0]
    # colonnes isolées : on garde la plus longue suite à trous de moins de 25 px
    groupes, d = [], cols[0]
    for x0, x1 in zip(cols, cols[1:]):
        if x1 - x0 > 25:
            groupes.append((d, x0))
            d = x1
    groupes.append((d, cols[-1]))
    l, r = max(groupes, key=lambda g: m[t:b + 1, g[0]:g[1] + 1].sum())
    return t, b, l, r


def detecte(film):
    y0, y1 = BANDE
    masques, comptes, couleurs = [], [], []
    for a, b in zip(images(EN / f"{film}.pss/movie.mkv"), images(FR / f"{film}.pss/movie.mkv")):
        m = lettres(a[y0:y1], b[y0:y1])
        masques.append(np.packbits(m))
        comptes.append(int(m.sum()))
        couleurs.append(b[y0:y1])
    forme = (y1 - y0, a.shape[1])

    def masque(i):
        return np.unpackbits(masques[i])[:forme[0] * forme[1]].reshape(forme).astype(bool)

    def recouvre(i, j):
        """Part commune des deux masques, rapportée au plus grand : sous 0,5, le texte a changé
        (un même sous-titre reste au-dessus de 0,6 malgré le bruit ; deux textes de même mise en page, vers 0,3)."""
        mi, mj = masque(i), masque(j)
        return (mi & mj).sum() / max(1, mi.sum(), mj.sum())

    evts, debut = [], None
    for i, c in enumerate(comptes + [0]):
        on = c > MIN_PX
        if debut is not None and (not on or recouvre(i, i - 1) < SEUIL_CHANGE):
            if i - debut >= MIN_IMAGES:
                evts.append([debut, i])
            debut = None
        if on and debut is None:
            debut = i
    # fusionne deux morceaux voisins du même texte (le bruit coupe parfois un sous-titre)
    fus = []
    for e in evts:
        if fus and e[0] - fus[-1][1] <= 3:
            a_, b_ = max(range(*fus[-1]), key=lambda k: comptes[k]), max(range(*e), key=lambda k: comptes[k])
            if recouvre(a_, b_) > 0.6:
                fus[-1][1] = e[1]
                continue
        fus.append(e)
    d = WORK / film
    d.mkdir(parents=True, exist_ok=True)
    for p in list(d.glob("*.png")) + list((d / "vu").glob("*.png")):
        p.unlink()
    (d / "vu").mkdir(exist_ok=True)
    out = []
    for n, (s, e) in enumerate(fus):
        # image retenue : la plus remplie ; masque OCR : pixels présents dans la plupart des images du sous-titre
        k = max(range(s, e), key=lambda k: comptes[k])
        pile = sum(masque(j).astype(int) for j in range(s, e))
        m = pile >= max(1, (e - s) * 0.6)
        c = cadre(m) or cadre(masque(k))
        if c is None:
            continue
        t, b, l, r = c
        # toute la largeur : sur un fond clair, l'intérieur des lettres manque au masque et le cadre en couperait
        t, b, l, r = max(0, t - 6), min(forme[0], b + 7), 0, forme[1]
        noir = Image.fromarray(np.where(m[t:b, l:r], 0, 255).astype(np.uint8))
        noir.resize((noir.width * 3, noir.height * 3), Image.LANCZOS).save(d / f"{n:03d}.png")
        vu = Image.fromarray(couleurs[k][t:b, l:r])
        vu.resize((vu.width * 2, vu.height * 2), Image.LANCZOS).save(d / "vu" / f"{n:03d}.png")
        out.append({"n": n, "debut": s, "fin": e, "image": k})
    (d / "horaires.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{film} : {len(comptes)} images, {len(out)} sous-titres")


def ocr(film):
    for d in (WORK / film, WORK / film / "vu"):
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                            str(ROOT / "tools/ocr.ps1"), str(d)], capture_output=True, text=True)
        if r.returncode or not (d / "ocr.json").exists():
            sys.exit(f"{film} : OCR en échec\n{r.stderr}")
    print(film, ":", r.stdout.strip())


_DICO = None


def score(t):
    """Part des mots reconnus par le dictionnaire français (pyspellchecker), pour choisir entre deux lectures."""
    global _DICO
    if _DICO is None:
        from spellchecker import SpellChecker
        _DICO = SpellChecker(language="fr")
    import re
    mots = re.findall(r"[A-Za-zÀ-ÿœŒ']+", t)
    if not mots:
        return 0
    ok = sum(1 for m in mots if m.lower().strip("'") in _DICO or m.isupper())
    return ok / len(mots) - 0.02 * len(re.findall(r"[^\w\s.,!?'\-\\…:;()\"]", t))


def lecture(film, n):
    lus = []
    for d in (WORK / film, WORK / film / "vu"):
        o = json.loads((d / "ocr.json").read_text(encoding="utf-8-sig"))
        lus.append(o.get(f"{n:03d}.png", "") or "")
    return max(lus, key=score)


def ecrit(film):
    p = TXT / f"{film}.txt"
    if p.exists():
        print(f"{p.name} existe : pas écrasé")
        return
    h = json.loads((WORK / film / "horaires.json").read_text(encoding="utf-8"))
    TXT.mkdir(parents=True, exist_ok=True)
    lignes = [f"# {film} : sous-titres de Noug (vidéo du patch), lus par OCR ; début fin texte, en images"]
    for e in h:
        t = lecture(film, e["n"]) or "?"
        lignes.append(f"{e['debut']} {e['fin']} {t}")
    p.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"{p.name} : {len(h)} sous-titres")


def corrige():
    """Applique tools/x1_trad/sous-titres/corrections.txt (« film début | texte », « - » supprime) aux .txt."""
    corr = {}
    for l in (TXT / "corrections.txt").read_text(encoding="utf-8").splitlines():
        if l.strip() and not l.startswith("#"):
            cle, t = l.split(" | ", 1)
            film, d = cle.split()
            corr[(film, int(d))] = t.strip()
    faits = set()
    for p in sorted(TXT.glob("*.txt")):
        if p.name == "corrections.txt":
            continue
        out = []
        for l in p.read_text(encoding="utf-8").splitlines():
            if l.strip() and not l.startswith("#"):
                d, f, t = l.split(" ", 2)
                k = (p.stem, int(d))
                if k in corr:
                    faits.add(k)
                    if corr[k] == "-":
                        continue
                    l = f"{d} {f} {corr[k]}"
            out.append(l)
        p.write_text("\n".join(out) + "\n", encoding="utf-8")
    manque = sorted(set(corr) - faits)
    print(f"{len(faits)} corrections appliquées" + (f", {len(manque)} sans sous-titre correspondant :" if manque else ""))
    for k in manque:
        print("  ", *k)


def lit(film):
    out = []
    for l in (TXT / f"{film}.txt").read_text(encoding="utf-8").splitlines():
        if not l.strip() or l.startswith("#"):
            continue
        d, f, t = l.split(" ", 2)
        out.append((int(d), int(f), t.strip()))
    return out


def planche(film):
    h = json.loads((WORK / film / "horaires.json").read_text(encoding="utf-8"))
    textes = {d: t for d, f, t in lit(film)} if (TXT / f"{film}.txt").exists() else {}
    police = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 22)
    ims = [Image.open(WORK / film / "vu" / f"{e['n']:03d}.png") for e in h]
    W = max(i.width for i in ims) + 20
    H = sum(i.height + 40 for i in ims)
    out = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(out)
    y = 0
    for e, im in zip(h, ims):
        out.paste(im, (10, y))
        y += im.height
        dr.text((10, y + 6), f"{e['n']:03d} [{e['debut']}-{e['fin']}] " + textes.get(e["debut"], ""), fill="black",
                font=police)
        y += 40
    out.save(WORK / f"{film}.png")
    print(WORK / f"{film}.png")


# accents de x1 : glyphes #00-#3f (docs/x1/translations.md)
UPPER, LOWER = "ÆÀÂÄÁÅÃÇÉÊËÈÍÎÏÌÐÑŒÓÔÖÒÕØÚÛÜÙÝŸ", "æàâäáåãçéêëèﬁﬂíîïìñœóôöòõøúûüùýÿ"
CODES = {c: f"#{i:02x}" for i, c in enumerate(UPPER)} | {c: f"#{0x20 + i:02x}" for i, c in enumerate(LOWER)}
CODES |= {"’": "'", "«": '"', "»": '"', "…": "...", "—": "#86", "\u00a0": " ", "°": "o"}
# le lecteur de vidéos dessine avec font0, qui échange aigu et grave par rapport à font1 (SWAP de x1_texte)
SWAP_FONT0 = str.maketrans("éèíìóòúùÍÌÓÒÚÙ", "èéìíòóùúÌÍÒÓÙÚ")


def horodate(n):
    return f"{n // 1800}:{n % 1800 // 30}:{n % 30}"


def cap(dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(TXT.glob("*.txt")):
        film = p.stem
        if film == "corrections":
            continue
        lignes = [f";{film} : sous-titres francais (Noug)".encode("ascii")]
        fin_prec = None
        for d, f, t in lit(film):
            if fin_prec is not None and d > fin_prec:
                lignes.append(f"{horodate(fin_prec)} ".encode("ascii"))   # efface entre deux répliques
            texte = "".join(CODES.get(c, c) for c in t.translate(SWAP_FONT0)).replace("\\", "\\n")   # le jeu saute le signe après « \\ »
            assert all(ord(c) < 128 for c in texte), (film, t)
            lignes.append(f"{horodate(d)} {texte}".encode("ascii"))
            fin_prec = f
        if fin_prec is not None:
            lignes.append(f"{horodate(fin_prec)} ".encode("ascii"))
        (dossier / f"{film}.cap").write_bytes(b"\r\n".join(lignes) + b"\r\n")
        n += 1
    print(f"{n} fichiers .cap -> {dossier}")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "corrige":
        return corrige()
    if cmd == "cap":
        return cap(Path(args[0]) if args else CAP)
    for f in films(args) if cmd != "planche" else args:
        {"detecte": detecte, "ocr": ocr, "ecrit": ecrit, "planche": planche}[cmd](f)


if __name__ == "__main__":
    main()
