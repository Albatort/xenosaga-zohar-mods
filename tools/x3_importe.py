"""Episode III : textes du patch de Noug -> traductions/x3-fr (une seule fois ; --force pour refaire).

Usage : python tools/x3_importe.py [--force]

- Scripts (`cf/us/*.sb`, `bat/us/*.sb`) : zmod n'en extrait qu'une partie de la version de Noug, dont
  les sections ne sont plus alignées. On lit donc directement la table de chaînes des deux versions
  (copiées du disque par iso_fichiers.py) : l'id zmod `<lieu>:<n>` est le numéro de la chaîne.
  Accents de Noug : octets de la page de code 1252, comme la police du jeu.
- `bat/us/batdat.bin` : l'offset de la section 10 vaut 0x10001948 au lieu de 0x11948 et la taille
  du fichier n'est pas à jour. Une copie corrigée est passée à zmod par un mod temporaire.
- `mnu/us/njDBcommon.bin` : texte agrandi sans mettre à jour la taille de l'en-tête, que zmod refuse.
  On lit ses chaînes directement (décalages comptés depuis 0x10) ; l'id zmod `njDBcommon:0:<n>` est le
  numéro de la chaîne.
- Sous-titres : appariés par horaire (voir captions()).
- Le reste (sous-titres, menus, narrations, base de données, puzzle) vient de extract/fr/x3.
"""
import csv
import difflib
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin"
EN, FR = ROOT / "extract/en/x3", ROOT / "extract/fr/x3"
RAW_EN, RAW_FR = ROOT / "work/brut/x3-en", ROOT / "work/brut/x3-fr"
OUT = ROOT / "traductions/x3-fr"
FIX = ROOT / "work/x3-fix"
ISO_EN = ROOT / "iso/ntsc/Xenosaga Episode III - Also sprach Zarathustra (USA) (Disc 1).iso"
ISO_FR = ROOT / "iso/fr/x3-fr-disc1.iso"
TEXT_FIELDS = ["id", "context", "original", "text"]


def read(p):
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, fields, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, lineterminator="\r\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def strings(path):
    d = path.read_bytes()
    table = struct.unpack_from("<I", d, 0x10)[0]
    at, count = struct.unpack_from("<2I", d, table)
    offsets = struct.unpack_from(f"<{count}I", d, table + at)
    base = table + at + 4 * count
    return [d[base + o:d.index(b"\0", base + o)] for o in offsets]


def decode(raw):
    """Octets d'une chaîne -> forme des tables : ASCII, lettres 1252, symboles en paires JIS (Σ, ０...),
    codes de police entre accolades."""
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if b in (0xA1, 0xA2, 0xA3, 0xA6, 0xAD) and i + 1 < len(raw) and raw[i + 1] >= 0xA1:
            try:
                out.append(raw[i:i + 2].decode("euc_jp"))
                i += 2
                continue
            except UnicodeDecodeError:
                pass
        if b == 0x0A:
            out.append("\n")
        elif b < 0x20:
            out.append(f"{{{b:02x}}}")
        elif b < 0x80:
            out.append("{{" if b == 0x7B else "}}" if b == 0x7D else chr(b))
        else:
            c = bytes([b]).decode("cp1252", "replace")
            out.append(c if c != "\ufffd" and b != 0xA0 else f"{{{b:02x}}}")
        i += 1
    return "".join(out)


def scripts():
    """{table: [lignes]} des scripts, et le nombre de lignes qui diffèrent de zmod là où il a pu extraire."""
    out, checked, wrong = {}, 0, []
    for kind, folder in (("scenes", "cf/us"), ("battles", "bat/us")):
        for table in sorted((EN / "text" / kind).glob("*.csv")):
            raw_en, raw_fr = RAW_EN / folder / f"{table.stem}.sb", RAW_FR / folder / f"{table.stem}.sb"
            e, f = strings(raw_en), strings(raw_fr)
            if len(e) != len(f):
                print(f"  {kind}/{table.stem} : {len(e)} chaînes contre {len(f)}, ignoré")
                continue
            zmod = {r["id"]: r["text"] for r in read(FR / "text" / kind / table.name)}
            rows = []
            for r in read(table):
                n = int(r["id"].rsplit(":", 1)[1])
                if e[n] == f[n]:
                    continue
                text = decode(f[n])
                if r["id"] in zmod:
                    checked += 1
                    if zmod[r["id"]] != text:
                        wrong.append((r["id"], zmod[r["id"]], text))
                rows.append({**r, "text": text})
            if rows:
                out[f"text/{kind}/{table.name}"] = rows
    print(f"scripts : {sum(map(len, out.values()))} lignes ; contrôle sur {checked} lignes extraites par zmod : "
          f"{len(wrong)} écarts")
    for w in wrong[:8]:
        print("   ", w)
    return out


def batdat():
    """Tables de bat/us/batdat.bin, extraites de la copie réparée."""
    data = bytearray((RAW_FR / "bat/us/batdat.bin").read_bytes())
    if struct.unpack_from("<I", data, 4 * 13)[0] == 0x10001948:
        struct.pack_into("<I", data, 4 * 13, 0x11948)
    struct.pack_into("<I", data, 4, len(data))
    shutil.rmtree(FIX, ignore_errors=True)
    (FIX / "mod/files/bat/us").mkdir(parents=True)
    (FIX / "mod/files/bat/us/batdat.bin").write_bytes(data)
    (FIX / "mod/mod.toml").write_text('id = "x3-fix"\nname = "batdat"\nversion = "0"\ngame = "x3"\n')
    subprocess.run([BIN / "zmod.exe", "extract", "--game", "x3", "--data-dir", ROOT / "work/fr/x3", "--mod",
                    FIX / "mod", "--with-mods", FIX / "out", "bat/us/batdat.bin"], check=True, capture_output=True)
    out = {}
    hexa = lambda s: re.sub(r"\{([89a-f][0-9a-f])\}", lambda m: bytes([int(m[1], 16)]).decode("cp1252"), s)
    for table in sorted((FIX / "out/tables").rglob("*.csv")):
        name = table.relative_to(FIX / "out").as_posix()
        en = {r["id"]: r for r in read(EN / name)}
        rows = []
        for r in read(table):
            e = en[r["id"]]
            # « 18 (Remover) » : un numéro, et entre parenthèses un nom pour information seulement
            changed = {c: v for c, v in r.items() if c != "id" and v != e[c] and re.search("[A-Za-z]", e[c])
                       and not re.fullmatch(r"-?\d+ \(.*\)", e[c])}
            if changed:
                rows.append({"id": r["id"], **changed})
        cols = list(dict.fromkeys(c for r in rows for c in r))
        rows = [{c: r.get(c, en[r["id"]][c]) for c in cols} for r in rows]
        if rows:
            out[name] = rows
    print(f"batdat.bin : {sum(map(len, out.values()))} lignes dans {len(out)} tables")
    return out


def captions(en, fr):
    """Sous-titres : Noug en a redécoupé, décalé ou ajouté. Appariement par horaire (colonne context) ;
    un sous-titre français en plus est accolé au précédent, ses crédits (fin des vidéos) sont écartés."""
    out, notes = {}, []
    sm = difflib.SequenceMatcher(None, [r["context"] for r in en], [r["context"] for r in fr], autojunk=False)
    last = None
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        a, b = en[i1:i2], fr[j1:j2]
        if len(b) > len(a):
            b = b[:len(a)] + [r for r in b[len(a):] if not CREDITS.search(r["text"])]
        for x, y in zip(a, b):
            out[x["id"]] = y["text"]
            last = x["id"]
        if not a and len(b) > 1:
            notes.append(f"{len(b)} sous-titres ajoutés écartés « {b[0]['text'][:40]} »")
            continue
        for y in b[len(a):]:
            if last:
                out[last] += " " + y["text"]
                notes.append(f"{last} : accolé « {y['text'][:40]} »")
        for x in a[len(b):]:
            notes.append(f"{x['id']} : sans traduction « {x['original'][:40]} »")
    return out, notes


CREDITS = re.compile(r"Noug|Patch Fran|Merci à :|merci tous ceux")


def others():
    out, notes = {}, []
    for table in sorted((FR / "text").rglob("*.csv")):
        name = table.relative_to(FR).as_posix()
        if name.startswith(("text/scenes/", "text/battles/")):
            continue
        en = read(EN / name)
        by_id = {r["id"]: r for r in en}
        fr = read(table)
        if name.startswith("text/captions/"):
            texts, n = captions(en, fr)
            notes += [f"{name} {x}" for x in n]
        else:
            texts = {r["id"]: r["text"] for r in fr if r["id"] in by_id}
        rows = [{**r, "text": texts[r["id"]]} for r in en if r["id"] in texts and texts[r["id"]] != r["original"]]
        if rows:
            out[name] = rows
    print(f"autres textes : {sum(map(len, out.values()))} lignes dans {len(out)} tables")
    for n in notes:
        print("  " + n)
    return out


def njdb():
    def texts(path):
        d = path.read_bytes()
        offsets = struct.unpack_from(f"<{struct.unpack_from('<I', d, 0x10)[0] // 4}I", d, 0x10)
        return [decode(d[0x10 + o:d.index(b"\0", 0x10 + o)]) for o in offsets]
    name = "text/database/njDBcommon.csv"
    fr = texts(RAW_FR / "mnu/us/njDBcommon.bin")
    rows = []
    for r in read(EN / name):
        n = int(r["id"].rsplit(":", 1)[1])
        if texts(RAW_EN / "mnu/us/njDBcommon.bin")[n] != r["original"]:
            sys.exit(f"njDBcommon : {r['id']} ne correspond pas à l'anglais")
        if fr[n] != r["original"]:
            rows.append({**r, "text": fr[n]})
    print(f"njDBcommon : {len(rows)} lignes")
    return {name: rows}


def main(force=False):
    if OUT.exists() and not force:
        sys.exit(f"{OUT} existe : --force pour l'écraser")
    for iso, raw in ((ISO_EN, RAW_EN), (ISO_FR, RAW_FR)):
        if not (raw / "mnu/us/njDBcommon.bin").exists():
            subprocess.run([sys.executable, ROOT / "tools/iso_fichiers.py", iso, raw, "cf/us/*.sb", "bat/us/*",
                            "mnu/us/njDBcommon.bin"],
                           check=True)
    tables = {**scripts(), **others(), **njdb(), **batdat()}
    shutil.rmtree(OUT, ignore_errors=True)
    for name, rows in tables.items():
        fields = TEXT_FIELDS if name.startswith("text/") else ["id", *[c for c in rows[0] if c != "id"]]
        if not name.startswith("text/"):
            fields = ["id", *dict.fromkeys(c for r in rows for c in r if c != "id")]
        write(OUT / name, fields, rows)
    (OUT / "mod.toml").write_text(
        'id = "x3-fr"\nname = "Xenosaga Episode III - Français"\nversion = "0.1"\ngame = "x3"\n'
        'author = "Traduction : Noug ; adaptation pour Zohar"\n'
        'description = "Textes français, d\'après le patch de Noug. Pour la version NTSC-U (SLUS-21389/21417)."\n',
        encoding="utf-8")
    print(f"{len(tables)} tables -> {OUT}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main("--force" in sys.argv)
