"""traductions/x3-fr -> mods/x3-fr, puis zmod check.

Usage : python tools/x3_construit.py
"""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, MOD = ROOT / "traductions/x3-fr", ROOT / "mods/x3-fr"


def main():
    if MOD.exists():
        shutil.rmtree(MOD)
    shutil.copytree(SRC, MOD)
    # L'index alphabétique reclassé (x3_index.py) remplace DBC2.bin entier, textes compris.
    if (MOD / "files/mnu/us/DBC2.bin").exists():
        (MOD / "text/database/DBC2.csv").unlink(missing_ok=True)
    subprocess.run([ROOT / "bin/zmod.exe", "check", "--game", "x3", "--data-dir", ROOT / "work/en/x3", MOD],
                   check=False)


if __name__ == "__main__":
    main()
