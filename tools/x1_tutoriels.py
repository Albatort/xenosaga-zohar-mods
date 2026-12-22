"""Tutoriels de combat traduits par Noug -> traductions/x1-fr/files/ (fichiers du jeu, hors git).

Usage : python tools/x1_tutoriels.py

Noug les a traduits dans les fichiers du jeu eux-mêmes (data/yamamoto/think/think*.bin et des membres
de data/scene/cf*.a), sans forme éditable : on les reprend tels quels de son ISO convertie
(work/fr/x1, voir CLAUDE.md), par « zmod extract --raw ». Lancé aussi par x1_construit.py.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DONNEES = ROOT / "work/fr/x1"
CIBLE = ROOT / "traductions/x1-fr/files"
FICHIERS = [
    "data/yamamoto/think/think001.bin", "data/yamamoto/think/think004.bin", "data/yamamoto/think/think011.bin",
    "data/yamamoto/think/think040.bin", "data/yamamoto/think/think089.bin", "data/yamamoto/think/think091.bin",
    "data/scene/cf0210.a#15", "data/scene/cf0241.a#0", "data/scene/cf0241.a#32", "data/scene/cf0241.a#35",
    "data/scene/cf0321.a#17", "data/scene/cf0324.a#40", "data/scene/cf0325.a#40", "data/scene/cf0329.a#0",
    "data/scene/cf0329.a#41",
]


def main():
    if all((CIBLE / f).exists() for f in FICHIERS):
        return
    if not (DONNEES / "data/x1/main.zpk").exists():
        sys.exit(f"{DONNEES.relative_to(ROOT)} manque : convertir iso/fr/x1-fr.iso (bin/zconv convert iso/fr/x1-fr.iso "
                 "work/fr/x1/data/x1)")
    motifs = sorted({f.split("#")[0] for f in FICHIERS})
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([ROOT / "bin/zmod.exe", "extract", "--game", "x1", "--data-dir", DONNEES, "--raw", "--quiet",
                        tmp, *motifs], check=True, capture_output=True)
        for f in FICHIERS:
            (CIBLE / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(tmp) / "files" / f, CIBLE / f)
    print(f"{len(FICHIERS)} tutoriels de combat -> {CIBLE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
