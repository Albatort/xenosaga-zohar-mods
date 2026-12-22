"""Importe les traductions européennes de l'Episode II dans traductions/x2-<langue>.

L'anglais européen sert de pivot : une ligne NTSC-U est reliée à la ligne européenne de même
texte anglais, puis à sa traduction. Les sous-titres sont reliés par leur minutage.
Usage : python tools/x2_importe.py [--force]
"""
import csv
import difflib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "extract/en/x2"
LANGS = {"fr": ("Français", "French"), "de": ("Deutsch", "German")}
TEXT_FIELDS = ["id", "context", "original", "text"]
CONTROL = re.compile(r"\{([0-9a-f]{2}(?: [0-9a-f]{2})*)\}")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


def clear(text):
    """Remet en lettres le Windows-1252 que zmod a lu comme des paires japonaises ou des octets."""
    if text.startswith("{jis}"):
        return text
    data, i, keep = bytearray(), 0, []
    while i < len(text):
        m = CONTROL.match(text, i)
        if m:
            b = bytes.fromhex(m[1])
            if b[0] < 0x20:                 # code de police : intact
                keep.append(m[0]); data += b"\x00"
            else:
                data += b
            i = m.end(); continue
        c = text[i]
        try:
            data += c.encode("cp1252" if ord(c) < 127 or "À" <= c <= "ÿ" or c in "®°" else "euc_jp")
        except UnicodeEncodeError:
            data += c.encode("cp1252")
        i += 1
    out, i, keep = [], 0, iter(keep)
    while i < len(data):
        b = data[i]
        if b == 0:
            out.append(next(keep)); i += 1
        elif 0xA1 <= b <= 0xA8 and i + 1 < len(data) and data[i + 1] >= 0xA1:
            try:
                out.append(data[i:i + 2].decode("euc_jp")); i += 2
            except UnicodeDecodeError:
                out.append("{%02x %02x}" % (b, data[i + 1])); i += 2
        else:
            c = bytes([b]).decode("cp1252", "replace")
            out.append("{%02x}" % b if c == "�" else c); i += 1
    return "".join(out)


DOUBTFUL = []


def pairs(en, pal):
    """id NTSC-U -> id européen, en suivant les textes anglais."""
    a, b = [r["text"] for r in en], [r["text"] for r in pal]
    old = {r["id"]: r["text"] for r in pal}
    same = sum(old.get(r["id"]) == r["text"] for r in en)
    found = {}
    if same >= 0.8 * len(en):               # numérotation identique, quelques textes retouchés
        found = {r["id"]: r["id"] for r in en if r["id"] in old}
        for r in en:
            t = old.get(r["id"], "")
            if difflib.SequenceMatcher(None, t, r["text"]).ratio() < 0.35:
                DOUBTFUL.append(f'{r["id"]}: {r["text"][:60]!r} / {t[:60]!r}')
        return found
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            found.update((en[i1 + k]["id"], pal[j1 + k]["id"]) for k in range(i2 - i1))
    return found


def captions(en, tr):
    """Chaque ligne anglaise reçoit le sous-titre traduit affiché à cet instant."""
    frames = lambda r: [int(x) for x in re.search(r"(\d+):(\d+):(\d+)", r["context"]).groups()]
    # $ay et $xx placent le texte pour l'écran européen : la version NTSC-U le place elle-même
    tr = [(frames(r), re.sub(r"^\$ay\d+;\$xx\d+,\d+;", "", clear(r["text"]))) for r in tr]
    times = [t for t, _ in tr]
    out, used, k = {}, set(), 0
    for r in en:
        if frames(r) in times:
            k = times.index(frames(r))
        out[r["id"]] = tr[k][1]
        used.add(k)
    return out, len(tr) - len(used)


def main(lang):
    pal, tr, out = ROOT / "extract/pal-en/x2", ROOT / f"extract/pal-{lang}/x2", ROOT / f"traductions/x2-{lang}"
    if out.exists() and "--force" not in sys.argv:
        sys.exit(f"{out} existe déjà : --force l'écraserait, corrections comprises")
    for old in out.rglob("*.csv"):
        old.unlink()                        # text/glyphs est dessiné à la main : on le garde
    count, missing = 0, []
    for path in sorted((EN / "text").rglob("*.csv")):
        name = path.relative_to(EN / "text")
        en, rows = read(path), []
        if name.as_posix() in ("menus.csv", "title.csv"):
            # textes du programme, absents des fichiers du disque : traduits à la main
            rows = [{**r, "text": PROGRAM[lang][r["id"]]} for r in en if r["id"] in PROGRAM[lang]]
            rows = [r for r in rows if r["text"] != r["original"]]
            write(out / "text" / name, TEXT_FIELDS, rows)
            count += len(rows)
            continue
        other = read(tr / "text" / name)
        if name.parts[0] == "captions":
            texts, lost = captions(en, other)
            if lost:
                missing.append(f"{name}: {lost} sous-titres sans ligne")
        else:
            by_id = {r["id"]: r["text"] for r in other}
            brut = {r["text"] for r in en}
            link = pairs(en, read(pal / "text" / name))
            texts = {i: clear(by_id[j]) for i, j in link.items() if j in by_id and by_id[j] not in brut}
            texts.update((r["id"], r["text"]) for r in en if by_id.get(link.get(r["id"])) in brut)
            texts.update((i, t) for i, t in FIXES[lang].items() if i.split(":")[0] == path.stem)
            lost = [r["id"] for r in en if r["id"] not in texts and r["text"].strip()]
            if lost:
                missing.append(f"{name}: {len(lost)} lignes sans traduction {lost[:8]}")
        for r in en:
            t = texts.get(r["id"])
            if t and t != r["text"] and r["text"].strip() and not re.search(r"\{8[0-9a-f]\}", r["text"]):
                rows.append({**r, "text": t.replace("P¨V", "PV")})
        if rows:
            write(out / "text" / name, TEXT_FIELDS, rows)
            count += len(rows)
    for path in sorted((tr / "tables").rglob("*.csv")):
        name = path.relative_to(tr / "tables")
        en = read(EN / "tables" / name)
        columns = [c for c in en[0] if c in ("name", "description", "text")]
        if not columns:
            continue
        new = {r["id"]: r for r in read(path)}
        base = {r["id"]: r for r in read(pal / "tables" / name)}
        odd = [r["id"] for r in en if r["id"] not in base or base[r["id"]][columns[0]] != r[columns[0]]]
        if odd:
            missing.append(f"tables/{name}: {len(odd)} noms anglais différents en Europe {odd[:8]}")
        rows = [{"id": r["id"], **{c: clear(new[r["id"]][c]) for c in columns}} for r in en
                if r["id"] in new and any(new[r["id"]][c] != r[c] for c in columns)]
        write(out / "tables" / name, ["id", *columns], rows)
        count += len(rows)
    (out / "mod.toml").write_text(
        f'id = "x2-{lang}"\nname = "Xenosaga Episode II - {LANGS[lang][0]}"\nversion = "0.2"\ngame = "x2"\n'
        f'author = "{AUTEUR[lang]}"\n'
        f'description = "{LANGS[lang][1]} text from the European release, for the NTSC-U discs. '
        'Enable only one language mod at a time."\n', encoding="utf-8")
    print(f"x2-{lang} : {count} lignes"); print("\n".join("  " + m for m in missing))


AUTEUR = {"fr": "Traduction officielle européenne ; adaptation pour Zohar",
          "de": "Offizielle europäische Übersetzung; Anpassung für Zohar"}


if __name__ == "__main__":
    import json
    FIXES = json.loads((ROOT / "tools/x2_retouches.json").read_text(encoding="utf-8"))
    PROGRAM = json.loads((ROOT / "tools/x2_programme.json").read_text(encoding="utf-8"))
    sys.stdout.reconfigure(encoding="utf-8")
    for code in LANGS:
        main(code)
    print("rapprochements à relire :", *sorted(set(DOUBTFUL)), sep="\n  ")
