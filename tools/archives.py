"""Archives à diffuser : mods/<mod>.zpk (zmod pack), puis dist/<mod>-<version>.zip.

Usage : python tools/archives.py [mod...]   (par défaut : les quatre traductions et les trois polices HD)

Un .zpk ne peut contenir que les dossiers d'un mod (zmod pack écarte tout autre fichier) : le lisez-moi
(traductions/lisez-moi/<mod>.txt), celui de Noug pour x1 et x3 (patches/, octets inchangés) et les captures
d'écran (traductions/captures/<mod>/*.png, dans captures/) vont donc dans un .zip, à côté du .zpk.
Lancer les *_construit.py avant.
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = ["x1-fr", "x2-fr", "x2-de", "x3-fr", "x1-polices-hd", "x2-polices-hd", "x3-polices-hd"]
NOUG = {
    "x1-fr": "Lisez-moi_Traduction Xenosaga_v1.30.txt",
    "x3-fr": "Lisez-moi_Traduction Xenosaga3.txt",
}


def version(mod):
    texte = (ROOT / "mods" / mod / "mod.toml").read_text(encoding="utf-8")
    return re.search(r'^version = "(.*)"$', texte, re.M).group(1)


def main():
    mods = sys.argv[1:] or MODS
    (ROOT / "dist").mkdir(exist_ok=True)
    for mod in mods:
        zpk = ROOT / "mods" / f"{mod}.zpk"
        subprocess.run([ROOT / "bin/zmod.exe", "pack", "--game", mod.split("-")[0], ROOT / "mods" / mod, zpk],
                       check=True, capture_output=True)
        sortie = ROOT / "dist" / f"{mod}-{version(mod)}.zip"
        lisez = (ROOT / "traductions/lisez-moi" / f"{mod}.txt").read_text(encoding="utf-8")
        with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(zpk, zpk.name)
            z.writestr("README.txt" if mod.endswith("-hd") else "LIESMICH.txt" if mod.endswith("-de") else "LISEZ-MOI.txt", lisez.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8-sig"))
            if mod in NOUG:
                z.write(ROOT / "patches" / NOUG[mod], NOUG[mod])
            for image in sorted((ROOT / "traductions/captures" / mod).glob("*.png")):
                z.write(image, f"captures/{image.name}")
        print(sortie.relative_to(ROOT), [i.filename for i in zipfile.ZipFile(sortie).infolist()])


if __name__ == "__main__":
    main()
