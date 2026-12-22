"""Ajoute à traductions/x1-fr ce que Noug a laissé en anglais, d'après tools/x1_trad/.

Usage : python tools/x1_complete.py [nom de table]

tools/x1_trad/<table>.txt contient des lignes « anglais = français » (« \\n » pour un retour à la ligne).
Un texte est cherché entier, puis ligne par ligne, puis champ par champ entre barres obliques.
Les entrées « #id = français » visent un texte par son id. Les traductions de Noug absentes de la
liste restent telles quelles ; ce que ce script a déjà ajouté est remplacé.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRAD, EN, FR = ROOT / "tools/x1_trad", ROOT / "extract/en/x1", ROOT / "traductions/x1-fr"
TABLES = {name: f"text/{name}.csv" for name in
          ("battle", "menus", "title-and-terminal", "casino", "card-game", "agws-game", "sound")}


def read(p):
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, fields, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


MACROS = {"$N": "{0b}{19 03}{0d 00}", "$B": "{0c 58 58 c0}", "$R": "{0c ff 40 40}",
          "$O": "{0c c8 08 08}○ $N", "$X": "{0c 28 08 ff}× $N"}
CELLS = ROOT / "vendor/project-zohar/games/x1/convert/x1_text_cells.inc"
PREFIX = re.compile(r"((?:\{[^}]*\}|\u3000+\{[^}]*\}○ )*)(.+)", re.S)


def macros(s):
    for k in ("$O", "$X", "$B", "$R", "$N"):
        s = s.replace(k, MACROS[k])
    return s


def width(s):
    """Largeur approchée d'une ligne, en lettres moyennes (police proportionnelle)."""
    s = re.sub(r"\{[^}]*\}", "", s)
    return sum(0.5 if c in "iljtfrI.,:;!'() " else 1.4 if c in "mwMW" else 1.8 if ord(c) > 0x2000 else 1 for c in s)


def page(original, lines):
    """Page d'aide : replie les lignes à la largeur de l'original, numéro de page à la même hauteur."""
    old, number = original.split("\n"), None
    if lines[-1].startswith("> "):
        number, lines = lines[-1][2:], lines[:-1]
    out = []
    for line in "\n".join(lines).split("\n"):
        words = re.split(r" (?![^{]*\})", line) if not line.startswith(" ") else [line]
        row = words[0]
        for w in words[1:]:
            if w not in (":", ";", "!", "?", "»") and width(row + " " + w) > 25.5:
                out.append(row)
                row = w
            else:
                row += " " + w
        out.append(row)
    if number:
        out += [""] * (len(old) - 1 - len(out)) + [" " * 35 + number]
    if len(out) > max(len(old), 17):
        print(f"  page de {len(out)} lignes au lieu de {len(old)} : {out[0]}")
    return "\n".join(out)


def load(p):
    words, key = {}, None
    for line in p.read_text(encoding="utf-8").replace("\\u3000", "\u3000").rstrip("\n").split("\n"):
        if line.startswith("@@ "):
            key = "#" + line[3:]
            words[key] = []
            continue
        if key:
            words[key].append(macros(line.replace("\\n", "\n")))
            continue
        if line.startswith("## ") or " = " not in line:
            continue
        a, b = line.split(" = ", 1)
        words[a.replace("\\n", "\n")] = macros(b.replace("\\n", "\n"))
    return words


def translate(text, words):
    def line(s):
        if s in words:
            return words[s]
        m = re.fullmatch(r"Phys (Def|Atk) (\+\d+)", s)
        if m:
            return f"{'Défense' if m[1] == 'Def' else 'Attaque'} physique {m[2]}"
        if "/" in s:
            parts, out, i = s.split("/"), [], 0
            while i < len(parts):
                for j in range(len(parts), i, -1):      # le plus long morceau connu
                    if "/".join(parts[i:j]) in words:
                        out.append(words["/".join(parts[i:j])])
                        i = j
                        break
                else:
                    if re.search(r"[a-z]{2}", parts[i]):
                        raise KeyError(parts[i])
                    out.append(parts[i])
                    i += 1
            return "/".join(out)
        if re.search(r"[a-z]{2}", s):
            raise KeyError(s)
        return s
    if text in words:
        return words[text]
    m = PREFIX.fullmatch(text)
    if m and m[1] and (m[2] in words or m[2].strip() in words):
        return m[1] + words.get(m[2], words.get(m[2].strip()))
    return "\n".join(line(s) for s in text.split("\n"))


def size(text):
    """Octets du texte dans le jeu : un accent en prend deux, une balise autant que de nombres."""
    tags = re.findall(r"\{([^}]*)\}", text)
    rest = re.sub(r"\{[^}]*\}", "", text)
    return sum(len(t.split()) for t in tags) + sum(1 if ord(c) < 128 else 2 for c in rest)


def pad(original, new):
    """Bloc de plusieurs textes à places fixes : « {0} » les sépare, on complète avec des zéros."""
    old = re.findall(r"((?:(?!\{00\}).)+)((?:\{00\})*)", original, re.S)
    parts = new.split("{0}")
    if len(parts) != len(old):
        raise ValueError(f"{len(old)} morceaux attendus : {new!r}")
    out = ""
    for (text, zeros), part in zip(old, parts):
        room = size(text) + len(zeros) // 4 - size(part)
        if room < 1 and zeros:
            raise ValueError(f"trop long de {1 - room} : {part!r}")
        out += part + "{00}" * (room if zeros else 0)
    return out


def main(only=None):
    sizes = {a: int(n) for a, n in re.findall(r'\{"ov1[01]", "([^"]+)", (\d+)\}', CELLS.read_text())}
    for table, name in TABLES.items():
        if (only and table != only) or not (TRAD / f"{table}.txt").exists():
            continue
        words, missing, added = load(TRAD / f"{table}.txt"), [], 0
        en, mine = read(EN / name), {r["id"]: r for r in read(FR / name)}
        for r in en:
            try:
                new = words.get("#" + r["id"]) or translate(r["original"], words)
            except KeyError as e:
                if r["id"] not in mine:
                    missing.append(f"{r['id']} : {e.args[0]!r}")
                continue
            if isinstance(new, list):
                new = page(r["original"], new)
            if "{0}" in new:
                new = pad(r["original"], new)
            if r["original"].endswith(" ") and not new.endswith(" "):
                new += " "                      # les phrases en morceaux ont besoin de cette espace
            if size(new) >= sizes.get(r["id"], 1 << 30) and new != r["original"]:
                print(f"  trop long de {size(new) - sizes[r['id']] + 1} : {r['id']} {new[:60]!r}")
            if new != r["original"]:
                mine[r["id"]] = {**r, "text": new}
                added += 1
        order = {r["id"]: i for i, r in enumerate(en)}
        write(FR / name, ["id", "context", "original", "text"], sorted(mine.values(), key=lambda r: order[r["id"]]))
        print(f"{name} : {added} lignes, {len(missing)} laissées en anglais")
        print("\n".join("  " + m for m in missing))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:])
