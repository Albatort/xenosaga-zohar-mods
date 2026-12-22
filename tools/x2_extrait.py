"""Extrait les textes de l'Episode II : NTSC-U, et chaque langue du disque européen.

zmod ne lit que les chemins anglais de la version NTSC-U. Les fichiers d'une langue européenne
lui sont présentés sous ces chemins, par un mod temporaire posé sur les données européennes.
"""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZMOD = ROOT / "bin/zmod.exe"
TEXT = ["text/**", "cf/en/*.sbl", "model/map/en/*.sbl", "movie/en/*.txt", "yosikawa/*.txd"]
TABLES = ["yamamoto/batdat.us", "matumoto/*.dat", "cf/*.ene", "cf/sc1610.sb"]


def zmod(*args):
    r = subprocess.run([ZMOD, *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout + r.stderr)[-1500:])


def main():
    zmod("extract", "--quiet", "--game", "x2", "--data-dir", ROOT / "work/en/x2", ROOT / "extract/en/x2", *TEXT, *TABLES)
    pal = ROOT / "work/pal/x2"
    raw = ROOT / "extract/pal-brut/x2"
    for lang in ("en", "fr", "de"):
        zmod("extract", "--quiet", "--raw", "--game", "x2", "--data-dir", pal, raw,
             f"cf/{lang}/*.sbl", f"model/map/{lang}/*.sbl", f"movie/{lang}/*.txt",
             f"yosikawa/{lang}/*.txd", f"yamamoto/batdat.{lang}")
        mod = ROOT / f"work/pal/mod-{lang}"
        shutil.rmtree(mod, ignore_errors=True)
        src, dst = raw / "files", mod / "files"
        for folder in ("cf", "model/map", "movie"):
            shutil.copytree(src / folder / lang, dst / folder / "en")
        shutil.copytree(src / "yosikawa" / lang, dst / "yosikawa")
        (dst / "yamamoto").mkdir()
        shutil.copy(src / f"yamamoto/batdat.{lang}", dst / "yamamoto/batdat.us")
        (mod / "mod.toml").write_text(f'id = "pal-{lang}"\nname = "pal-{lang}"\nversion = "1"\ngame = "x2"\n')
        out = ROOT / f"extract/pal-{lang}/x2"
        shutil.rmtree(out, ignore_errors=True)
        zmod("extract", "--quiet", "--with-mods", "--mod", mod, "--game", "x2", "--data-dir", pal, out,
             *TEXT, "yamamoto/batdat.us")


if __name__ == "__main__":
    main()
