"""Noms et descriptions des mondes du puzzle HaKox (mg1/com/Stage/World.Dat).

zmod n'en donne pas de forme éditable : on réécrit le fichier (1656 octets) dans
traductions/x3-fr/files/. Cases fixes : 10 noms de 32 octets à 0x38, 10 descriptions de 128 octets
à 0x178, zéro final compris. Textes en cp1252 ; `\\n` reste écrit tel quel (barre oblique et n).
Le menu affiche les noms ; les descriptions visibles viennent de Message 399-408.

Usage : python tools/x3_mondes.py   (à relancer après x3_importe.py --force)
Source : work/brut/x3-en/mg1/com/Stage/World.Dat, copié du disque 1 avec tools/iso_fichiers.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "work/brut/x3-en/mg1/com/Stage/World.Dat"
DST = ROOT / "traductions/x3-fr/files/mg1/com/Stage/World.Dat"

NOMS = [
    "1. Débutant : très facile",
    "2. Moyen : casse-tête",
    "3. Avancé : primitif",
    "4. Expert : sens dessus dessous",
    "5. Extrême : lésions neurales",
    "6. Maître : champion",
    "X: Mystères : monde caché 1",
    "Z: Abandon : monde caché 2",
    "E: Atelier : édition ",
    "S. Niveau système",
]
DESCRIPTIONS = [
    r"Apprenez les bases de ce monde.\nJouez-y en premier.",
    r"Ça devient un jeu de réflexion.",
    r"Plutôt un jeu d'action.\nTrop dur seul ? Demandez de l'aide.",
    r"Ça commence à vous embrouiller.\nBloqué ? Allez jouer au jeu principal.",
    r"Faites pause et réfléchissez.\nNe jouez qu'une heure par jour.",
    r"Pour joueurs confirmés.\nEn théorie, c'est faisable.\nMais personne ne l'a vérifié.",
    r"Niveaux cachés qu'on ne peut pas\nchoisir depuis le menu principal.",
    r"Dossier des niveaux cachés\nultra-secrets.",
    r"Jouez aux niveaux créés par les joueurs.",
    r"Pour le choix des personnages\net des titres.",
]


def cases(d, base, size, texts):
    for k, t in enumerate(texts):
        b = t.encode("cp1252")
        if len(b) >= size:
            raise SystemExit(f"trop long ({len(b)} octets, {size - 1} au plus) : {t}")
        d[base + size * k:base + size * (k + 1)] = b.ljust(size, b"\0")


def main():
    d = bytearray(SRC.read_bytes())
    assert len(d) == 1656 and d[0x38:0x40] == b"1. Begin", "World.Dat inattendu"
    cases(d, 0x38, 32, NOMS)
    cases(d, 0x178, 128, DESCRIPTIONS)
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_bytes(d)
    print(f"{DST.relative_to(ROOT)} : {len(NOMS)} noms, {len(DESCRIPTIONS)} descriptions")


if __name__ == "__main__":
    main()
