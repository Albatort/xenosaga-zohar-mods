"""Liste les textes du programme de x2 que le jeu dessine avec ses bandes de capitales (sans accents)."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "vendor/project-zohar/games/x2/src/main"
CALL = re.compile(r"x2_(textDrawGlyphString|textDrawShadow|textDrawStringAlt\w*|textDrawShadowAlt\w*|menuDrawTitledFrame)\(([^;]{0,300});")


def ids():
    found, other = set(), set()
    for p in SRC.glob("*.c"):
        for name, args in CALL.findall(p.read_text(encoding="utf-8")):
            m = re.findall(r"X2_TEXT_MAIN_(\w+)", args)
            found.update(x.lower() for x in m)
            if not m:
                other.add(f"{p.name} {name}({' '.join(args.split())[:120]}")
    return found, other


if __name__ == "__main__":
    for part in ids():
        print(*sorted(part), sep="\n"), print()
