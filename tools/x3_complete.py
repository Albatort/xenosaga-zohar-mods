"""Ajoute à traductions/x3-fr ce que Noug a laissé en anglais, d'après tools/x3_trad/*.txt.

Usage : python tools/x3_complete.py [fichier...]       (à relancer après x3_importe.py --force)

Format des fichiers de tools/x3_trad/ :
    ## commentaire
    @ text/menus/menutext.csv          table visée par les lignes suivantes (texte ou données) ;
                                        un motif (text/scenes/*.csv) vise toutes les tables qu'il couvre
    #menutext:5 = Formation             par id : remplace aussi une traduction de Noug
    #12.description = Rend 50 PV.       table de données : id et colonne
    English = Français                  par texte anglais : toutes les lignes de la table qui l'ont,
                                        sauf celles que Noug a déjà traduites (tables de données :
                                        colonne name)
    @ tables                            dictionnaire commun aux descriptions et messages des tables
    Null Fire = Annule Feu              de données, essayé sur le texte entier puis ligne par ligne
    ~Slots Used: (\d+) = Empl. : \1    expression régulière sur une ligne
    Les lignes de statistiques (STR: 9  EATK: 8) prennent les abréviations de Noug (FOR, EATQ...).
    \\n dans un texte : retour à la ligne, écrit comme l'original (vrai saut de ligne ou « \\n »).
Une ligne qui finit par « \\ » se poursuit sur la suivante (le saut de ligne compte comme \\n).

Enfin, les mots-clés `<kMot>` des lieux sont recopiés des bulles traduites vers leurs lignes
extalk.KeyWait.
Dans les tables de données, zmod refuse les lettres accentuées : elles sont écrites {e9}, etc.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRAD, EN, OUT = ROOT / "tools/x3_trad", ROOT / "extract/en/x3", ROOT / "traductions/x3-fr"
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


def entries(path):
    """[(table, clé, texte)] ; clé = '#id' ou texte anglais (\\n littéral)."""
    out, table, pending = [], None, ""
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = pending + line
        if line.endswith("\\") and not line.endswith("\\\\"):
            pending = line[:-1] + "\\n"
            continue
        pending = ""
        if not line.strip() or line.startswith("##"):
            continue
        if line.startswith("@ "):
            table = line[2:].strip()
            continue
        if " = " not in line:
            sys.exit(f"{path.name}:{n} : pas de « = »")
        key, text = line.split(" = ", 1)
        out.append((table, key, text))
    return out


def shape(text, original):
    """\\n -> comme l'original ; espaces de bord de l'original conservés si la traduction n'en a pas."""
    if "\n" in original:
        text = text.replace("\\n", "\n")
    if re.match(r" +\S.*\S +$", original) and "\n" not in original and text.strip() == text:
        return text.center(max(len(original), len(text)))  # entrée de menu centrée par des espaces
    lead = re.match(r"\s*", original).group()
    tail = re.search(r"\s*$", original).group()
    if not text.startswith(lead):
        text = lead + text.lstrip()
    if tail and not text.endswith(tail):
        text = text.rstrip() + tail
    return text


def data_cell(text):
    """Lettres latines -> {e9}... ; les autres signes (Ω, Σ) restent tels quels, comme dans l'anglais."""
    out = []
    for c in text:
        try:
            b = c.encode("cp1252")
        except UnicodeEncodeError:
            b = b""
        out.append(c if ord(c) < 0x80 or not b else "".join(f"{{{x:02x}}}" for x in b))
    return "".join(out)


def text_table(name, items, quiet=False):
    en = read(EN / name)
    by_id = {r["id"]: r for r in en}
    ours = {r["id"]: r for r in read(OUT / name)}
    noug = set(ours)
    done = 0
    for key, text in items:
        if key.startswith("#"):
            rows = [by_id[key[1:]]] if key[1:] in by_id else sys.exit(f"{name} : id inconnu {key}")
        else:
            rows = [r for r in en if r["original"].replace("\n", "\\n") == key and r["id"] not in noug]
            if not rows and not quiet and not any(r["original"].replace("\n", "\\n") == key for r in en):
                print(f"  {name} : texte absent : {key[:60]}")
        for r in rows:
            ours[r["id"]] = {**r, "text": shape(text, r["original"])}
            done += 1
    order = {r["id"]: i for i, r in enumerate(en)}
    write(OUT / name, TEXT_FIELDS, sorted(ours.values(), key=lambda r: order[r["id"]]))
    return done


ABBR = {"PV": "HP", "PE": "EP", "LR": "BL", "FOR": "STR", "EATQ": "EATK", "CHAN": "LUCK"}
STATS = re.compile(r"(?:\s*\b(?:HP|EP|BL|STR|EATK|LUCK|VIT|EDEF|DEX|EVA|AGI|EN|SP)\b ?[:+=]? ?[+-]?\d+%?)+\s*")


EDGE = r"(?:(?<=\\n)|(?<![A-Za-z]))"  # début de mot, y compris après un « \n » littéral


def english(noug, original):
    """Une cellule de Noug où seules les abréviations ont changé reste de l'anglais."""
    noug = re.sub(EDGE + r"BL(?=[a-z])", "Bl", noug)  # « BLade », « BLue Lady » : défaut du patch
    return re.sub(EDGE + r"(PV|PE|LR|FOR|EATQ|CHAN)(?![A-Za-z])", lambda m: ABBR[m.group(1)], noug) == original


def abbreviate(line):
    return re.sub(r"\b(HP|EP|BL|STR|EATK|LUCK)\b", lambda m: {v: k for k, v in ABBR.items()}[m.group()], line)


def phrase(text, phrases, rules):
    """Texte entier, sinon ligne par ligne (« \\n » littéral), préfixe $colXXXXXX; gardé ;
    lignes de statistiques : abréviations de Noug. None si une ligne reste sans traduction."""
    if text in phrases:
        return phrases[text]
    out = []
    for line in text.split("\\n"):
        m = re.match(r"((?:\$\w+;)*)(.*?)(\s*)$", line)
        head, body, tail = m.groups()
        if body in phrases:
            body = phrases[body]
        elif not body or STATS.fullmatch(body):
            body = abbreviate(body)
        else:
            for pattern, repl in rules:
                if pattern.fullmatch(body):
                    body = pattern.sub(repl, body)
                    break
            else:
                return None
        out.append(head + body + tail)
    return "\\n".join(out)


def data_tables(by_table, phrases, rules):
    """Noms : par id ou par texte, table par table. Descriptions et messages : dictionnaire commun."""
    done, missing = 0, []
    for path in sorted(EN.glob("tables/*/*.csv")):
        name = path.relative_to(EN).as_posix()
        en = read(path)
        by_id = {r["id"]: r for r in en}
        ours = {r["id"]: r for r in read(OUT / name)}
        before = len(ours), sum(len(r) for r in ours.values())
        changed = False

        def put(rid, col, text):
            ours.setdefault(rid, {"id": rid})[col] = data_cell(shape(text, by_id[rid][col]))

        for key, text in by_table.get(name, []):
            if key.startswith("#"):
                rid, col = key[1:].rsplit(".", 1)
                if rid not in by_id or col not in by_id[rid]:
                    sys.exit(f"{name} : {rid}.{col} inconnu")
                targets = [(rid, col)]
            else:
                targets = [(r["id"], "name") for r in en if r.get("name", "").replace("\n", "\\n") == key]
                if not targets:
                    print(f"  {name} : nom absent : {key[:60]}")
            for rid, col in targets:
                put(rid, col, text)
                changed = True
                done += 1
        for r in en:
            for col in ("description", "text"):
                v = r.get(col, "")
                if not re.search(r"[a-z]{3}", v) or not english(ours.get(r["id"], {}).get(col, v), v):
                    continue
                if any(k == f"#{r['id']}.{col}" for k, _ in by_table.get(name, [])):
                    continue
                t = phrase(v, phrases, rules)
                if t is None:
                    missing.append(f"{name} {r['id']}.{col} : {v}")
                elif t != v:
                    put(r["id"], col, t)
                    changed = True
                    done += 1
        if not changed:
            continue
        fields = ["id", *dict.fromkeys(c for r in ours.values() for c in r if c != "id")]
        for r in ours.values():
            for c in fields:
                r.setdefault(c, by_id[r["id"]][c])
        order = {r["id"]: i for i, r in enumerate(en)}
        write(OUT / name, fields, sorted(ours.values(), key=lambda r: order[r["id"]]))
    for m in missing:
        print("  sans traduction : " + m)
    return done


KTAG = re.compile(r"<k([^>]*)>")


def keywords():
    """Mot-clé `<kMot>` d'une bulle = sa ligne extalk.KeyWait du même lieu : repris de la bulle traduite."""
    fixed, odd = 0, []
    for path in sorted((EN / "text/scenes").glob("*.csv")):
        name = path.relative_to(EN).as_posix()
        en = read(path)
        ours = {r["id"]: r for r in read(OUT / name)}
        changed = False
        for k in en:
            if "keyword of a <k" not in k["context"]:
                continue
            word = k["original"]
            found = None
            for r in en:
                tags = KTAG.findall(r["original"])
                if word in tags and r["id"] in ours:
                    fr = KTAG.findall(ours[r["id"]]["text"])
                    if len(fr) == len(tags):
                        found = fr[tags.index(word)]
                        break
            if found is None:
                continue
            current = ours.get(k["id"], {}).get("text", word)
            if current != found:
                if k["id"] in ours and current != word:
                    odd.append(f"{k['id']} : « {current} » -> « {found} »")
                ours[k["id"]] = {**k, "text": found}
                changed = True
                fixed += 1
        if changed:
            order = {r["id"]: i for i, r in enumerate(en)}
            write(OUT / name, TEXT_FIELDS, sorted(ours.values(), key=lambda r: order[r["id"]]))
    for o in odd:
        print("  mot-clé de Noug corrigé : " + o)
    return fixed


def main(names):
    files = [TRAD / (n if n.endswith(".txt") else n + ".txt") for n in names] or sorted(
        p for p in TRAD.glob("*.txt") if not p.name.startswith("base-"))  # base-* : x3_base.py
    texts, data, phrases, rules = {}, {}, {}, []
    for path in files:
        for table, key, text in entries(path):
            if table == "tables":
                if key.startswith("~"):
                    rules.append((re.compile(key[1:]), text))
                else:
                    phrases[key] = text
            elif table.startswith("tables/"):
                data.setdefault(table, []).append((key, text))
            else:
                texts.setdefault(table, []).append((key, text))
    total = 0
    expanded, globbed = {}, set()
    for name, items in texts.items():
        for path in sorted(EN.glob(name)) if "*" in name else [EN / name]:
            table = path.relative_to(EN).as_posix()
            expanded.setdefault(table, []).extend(items)
            if "*" in name:
                globbed.add(table)
    for name, items in expanded.items():
        n = text_table(name, items, quiet=name in globbed)
        total += n
        if n:
            print(f"{name} : {n} textes")
    n = keywords()
    total += n
    print(f"mots-clés repris des bulles : {n}")
    if data or phrases:
        n = data_tables(data, phrases, rules)
        total += n
        print(f"tables de données : {n} textes")
    print(f"{total} textes")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
