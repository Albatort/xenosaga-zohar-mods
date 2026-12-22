"""Construit mods/x1-fr depuis traductions/x1-fr (accents en clair) et vérifie le mod.

Ajoute les sous-titres des vidéos (tools/x1_trad/sous-titres -> files/data/movie/mpeg2/*.cap) ;
le bandeau sombre derrière eux vient de `caption_background` dans mod.toml (Zohar 0.4.0)."""
import csv
import shutil
import subprocess
from pathlib import Path

from x1_soustitres import cap
from x1_tutoriels import main as tutoriels
from x1_texte import SWAP

ROOT = Path(__file__).resolve().parent.parent
SRC, MOD = ROOT / "traductions/x1-fr", ROOT / "mods/x1-fr"
VIDEOS = Path("files/data/movie/mpeg2")
# font0 dessine ces capitales sans accent : on écrit la lettre simple
PLAIN = str.maketrans("ÉÈÊË", "EEEE")

# Le jeu de cartes remplace « # » par une apostrophe, or Zohar code les accents « #xx » :
# on y écrit le code japonais à deux octets du même glyphe.
UPPER, LOWER = "ÆÀÂÄÁÅÃÇÉÊËÈÍÎÏÌÐÑŒÓÔÖÒÕØÚÛÜÙÝŸ", "æàâäáåãçéêëèﬁﬂíîïìñœóôöòõøúûüùýÿ"


def euc(glyph):
    row, col = divmod(0x20 + glyph, 94)
    return f"{{{0xD0 + row:02x} {0xA1 + col:02x}}}"


CARDS = str.maketrans({c: euc(i + base) for base, s in ((0, UPPER), (0x20, LOWER)) for i, c in enumerate(s)})


def main():
    tutoriels()  # tutoriels de combat de Noug, repris de son ISO s'ils manquent
    if MOD.exists():
        shutil.rmtree(MOD)
    shutil.copytree(SRC, MOD)
    for path in [*(MOD / "text/scenes").glob("SCE*.csv"), MOD / "text/card-game.csv"]:
        with open(path, encoding="utf-8", newline="") as f:
            r = csv.DictReader(f)
            fields, rows = r.fieldnames, list(r)
        for row in rows:
            text = row["text"]
            row["text"] = text.translate(CARDS) if path.stem == "card-game" else text.translate(PLAIN).translate(SWAP)
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fields)
            w.writeheader()
            w.writerows(rows)
    cap(MOD / VIDEOS)
    subprocess.run([ROOT / "bin/zmod.exe", "check", "--game", "x1", "--data-dir", ROOT / "work/en/x1", MOD],
                   check=False)


if __name__ == "__main__":
    main()
