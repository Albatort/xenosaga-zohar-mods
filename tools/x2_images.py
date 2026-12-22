"""Copie dans traductions/x2-<langue>/files/ les images du disque européen qui portent du texte.

Les fichiers de <dossier>/<langue>/ remplacent ceux de <dossier>/ de la version NTSC-U ; les résumés
illustrés yajima/<langue>/NN.jpg vont dans yajima/synopsis/. On ne prend que ce qui est traduit.
"""
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "extract/images-x2"
FOLDERS = ["yosikawa", "yajima", "yamamoto/stat", "simajiri/esd"]
# police : remplacée par nos glyphes. Autres : mise en page propre au programme européen.
SKIP = {"yosikawa/font.xtx"}


def extract(side, data, patterns):
    if not (RAW / side / "files").exists():
        subprocess.run([ROOT / "bin/zmod.exe", "extract", "--quiet", "--raw", "--game", "x2", "--data-dir", ROOT / data,
                        RAW / side, *patterns], check=True, stdout=subprocess.DEVNULL)
    return RAW / side / "files"


def main():
    pal = extract("brut-pal", "work/pal/x2", [f"{d}/*/*" for d in FOLDERS])
    en = extract("brut-en", "work/en/x2", [f"{d}/*" for d in FOLDERS] + ["yajima/synopsis/*"])
    for lang in ("fr", "de"):
        out = ROOT / f"traductions/x2-{lang}/files"
        shutil.rmtree(out, ignore_errors=True)
        count = 0
        for d in FOLDERS:
            for f in sorted((pal / d / lang).iterdir()):
                name = f"{d}/{f.name}"
                if re.fullmatch(r"\d\d\.jpg", f.name):
                    name = f"{d}/synopsis/{f.name}"
                twin = pal / d / "en" / f.name
                if f.is_dir() or "#" in f.name or f.suffix not in (".xtx", ".jpg", ".esd") or name in SKIP:
                    continue
                if not (en / name).exists():
                    print("absent de la version NTSC-U :", name)
                elif not twin.exists() or twin.read_bytes() != f.read_bytes():
                    (out / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, out / name)
                    count += 1
        print(f"x2-{lang} : {count} images")


if __name__ == "__main__":
    main()
