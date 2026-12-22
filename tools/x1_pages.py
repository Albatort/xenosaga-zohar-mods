"""Pages du terminal de x1 : montre l'anglais sous forme compacte, ou monte la traduction.

Usage : python tools/x1_pages.py montre 9000 9120    paragraphes recollés, couleurs abrégées
        python tools/x1_pages.py                     tools/x1_trad/pages*.txt -> traductions/x1-fr

Dans pages*.txt : « @@ 9000 Titre », puis le texte. Une ligne = un paragraphe, replié par le script
avec son retrait. « | » en tête : ligne à garder telle quelle.
"""
import csv
import re
import sys
import unicodedata
from pathlib import Path

from x1_largeur import pixels
from x1_complete import EN, FR, TRAD, read, width, write

MARKS = {"<n>": "{0c}TTH", "<w>": "{0c 80 80 80}", "<r>": "{0c}x**", "<c>": "{0c 30 80 80}", "<y>": "{0c 80 80 40}",
         "<b>": "{0c 20 48 80}", "<t>": "{0c}THH", "<v>": "{0c}]]W", "<p>": "{0c}TTP", "<g>": "{0c 4c 60 80}"}
PAGES, KEYS, MAILS = (f"tables/terminal/{n}.csv" for n in ("pages", "keywords", "mails"))
RULE = "―" * 24


def short(s):
    for k, v in MARKS.items():
        s = s.replace(v, k)
    return s


def bare(s):
    return re.sub(r"\{0c\}...|\{[^}]*\}|<.>|@[*()<>]", "", s)


def long(s):
    for k, v in MARKS.items():
        s = s.replace(k, v)
    return s


def joined(text, limit):
    """Recolle les lignes coupées à la main."""
    out, prev = [], ""
    for line in short(text).split("\n"):
        b = bare(line)
        if out and prev.strip() and b.strip() and len(prev) > limit and not re.search(r"[─━―┃■]", prev + b):
            out[-1] = out[-1].rstrip() + " " + line.strip()
        else:
            out.append(line.rstrip())
        prev = b
    return "\n".join(out)


SIGN = "━" * 21
BLOCKS = {
    "$SIG1": f"|{SIGN}\n|  Vector Net Secure Service, Inc.\n|  Centre de contrôle\n|   Ange Roppa\n|{SIGN}",
    "$SIG2": "<g>\n[[21\n Sugiyama Securities, Inc.\n  ▽ Service commercial U.M.N.\n  △ Contact : K.T.\n]]",
    "$SIG3": f"|{SIGN}\n| Vector Industries, Inc.\n|  Première Division R&D / Contact : Ross\n|{SIGN}",
    "$SIG4": f"|{SIGN}\n| Vector Industries, Inc.\n|  Première Division R&D / Contact : Lane\n|{SIGN}",
    "$FUNDINTRO": """<w>■ Qu'est-ce que le Fonds UM ?<n>
   Nos spécialistes ont choisi pour vous les meilleurs placements. Parmi les nombreuses possibilités, choisissez librement, <w>mais une seule société par investissement.<n>

<w>■ Pourquoi investir ?<n>
   <c>Les sociétés<w> versent des <c>dividendes<w>, parfois sous forme d'<c>objets<w> qu'elles fabriquent. Certains <c>prix de vente<w> peuvent aussi baisser.<n>

      <r>━━━━━━━━━━━━━━━━━━<n>

  Voici les excellentes valeurs que vous propose aujourd'hui le Fonds UM.<w>""",
    "$FUNDEND": """  Lisez attentivement les articles sur ces valeurs, puis <w>répondez au plus vite à ce courriel en indiquant votre choix.

  <r>Passé un certain délai, les réponses ne seront plus acceptées.<w>""",
    "%SPEEDSTIM%": "Stim vitesse DX",
    "$7": "{15 02 04 07}", "$1": "{15 02 04 01}",
}


SENDERS = {"Vector First R&D Division": "Vector, Première Division R&D"}


def sender(text):
    for k, v in SENDERS.items():
        text = text.replace(k, v)
    return text



INDEX = "ABCDEFGHIJKLMNOPRSTUVWYZ#"  # la barre du jeu : ni Q ni X


def sort_key(title):
    key = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().upper()
    key = re.sub(r"^(LA |LE |LES |L')", "", key.lstrip(". "))
    return "#" if key[0].isdigit() else key[0], re.sub(r"[^A-Z0-9 ]", "", key)


def order(fr):
    """Classe les mots-clés en français. Le jeu suppose que la liste suit les numéros de page
    (lettre surlignée, compteur) : chaque entrée prend donc le numéro de sa place, et
    data/umn/db_fileno.txt ne fait que placer les séparateurs des lettres de la barre d'index.
    Rend {numéro d'origine: nouveau numéro}."""
    ids = sorted(k for k in fr if k >= "9")
    ranked = sorted(ids, key=lambda k: (INDEX.index(sort_key(fr[k][0])[0]), sort_key(fr[k][0])[1]))
    moved = {old: f"{9000 + i}" for i, old in enumerate(ranked)}
    groups = {c: [] for c in INDEX}
    for old in ranked:
        groups[sort_key(fr[old][0])[0]].append(moved[old])
    text = "\r\n".join("//\t" + c + "\r\n" + "".join(f"{n}.uml,\r\n" for n in g) + "-1,\r\n"
                       for c, g in groups.items())
    path = FR / "files/data/umn/db_fileno.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.removesuffix("-1,\r\n").encode())
    return moved


def tree(items):
    """Arbre de menus : chaque niveau est une case décalée sous la précédente, la dernière étoilée."""
    out = []
    for k, item in enumerate(items):
        last = k == len(items) - 1
        pad, name = " " * (6 * k), f"★ {item}" if last else item
        room = 14 - cols(name)
        name = " " * (room // 2) + (name.replace("★", "<r>★<w>") if last else name) + " " * (room - room // 2)
        star = "<w>" if last else ""
        out.append(f"|  {pad}┏━━━━━━━┓" if not k else f"|{pad}{star}┃┏━━━━━━━┓")
        out.append(f"|  {pad}┃{name}┃" if not k else f"|{pad}┗┫{name}┃")
        out.append(f"|  {pad}┗━━━━━━━┛" if last else f"|  {pad}┗━┳━━━━━┛")
    return out


def cols(s):
    """Colonnes d'un texte de courriel : un signe japonais en vaut deux."""
    return sum(2 if ord(c) > 0x2000 and c not in "’" else 1 for c in bare(long(s)))


def expand(text, original):
    """Développe les abréviations des courriels : blocs, arbres, cadres « [[19 ... ]] », « $AT »."""
    for k, v in BLOCKS.items():
        text = text.replace(k, v)
    lines = []
    for line in text.split("\n"):
        lines += tree(line[6:].split("|")) if line.startswith("$TREE ") else [line]
    out, box = [], 0
    for line in lines:
        m = re.fullmatch(r"(.*?)\[\[(\d+)", line)
        if m:
            box = int(m[2])
            side = " " * (len(bare(long(m[1]))) if not bare(long(m[1])).strip() else 0)
            out.append("|" + m[1] + "┏" + "━" * box + "┓")
        elif box and line.strip().startswith("]]"):
            out.append("|" + side + "┗" + "━" * box + "┛" + line.strip()[2:])
            box = 0
        elif box and line.strip() in ("---", "├"):
            a, b, c = "┠─┨" if line.strip() == "---" else "┣━┫"
            out.append("|" + side + a + b * box + c)
        elif box:
            room = 2 * box - cols(line)
            if room < 0:
                print(f"  cadre trop étroit de {-room} : {line}")
            out.append("|" + side + "┃" + line + ("<w>" if "<" in line else "") + " " * room + "┃")
        else:
            out.append(line)
    return out


def mail(text, original, name):
    """Replie un courriel à 43 colonnes ; « $AT texte » remet à la hauteur d'origine ce qui suit une image."""
    old, out, seen = short(original).split("\n")[2:], [], 0
    for line in expand(text, original):
        if line.startswith("$AT "):
            spot = next(i for i in range(seen, len(old)) 
                        if line[4:] == bare(long(old[i])).strip() or len(line) > 6 and line[4:] in old[i])
            if len(out) > spot:
                print(f"  {name} : {len(out) - spot} lignes de trop avant « {line[4:]} »")
            out += [""] * (spot - len(out))
            seen = spot
        else:
            out += wrap(line, 43, cols).split("\n")
    return "\n".join(out)


def wrap(text, limit, measure=width):
    out = []
    for line in text.split("\n"):
        if line.startswith("|"):
            out.append(line[1:])
            continue
        indent = re.match(r" *", line)[0]
        words = re.split(r" (?![^{]*\})", line[len(indent):])
        hang = "   " if measure is cols and bare(long(line)).strip()[:1] in ("◆", "●") else ""  # puce
        row = indent + words[0]
        for w in words[1:]:
            if w not in (":", ";", "!", "?", "»") and measure(bare(long(row + " " + w))) > limit:
                out.append(row)
                row = indent + hang + w
            else:
                row += " " + w
        out.append(row)
    return long("\n".join(out))


def load():
    """{id: (titre, texte)}"""
    pages = {}
    for p in sorted(TRAD.glob("pages*.txt")):
        for block in re.split(r"^@@ ", p.read_text(encoding="utf-8"), flags=re.M)[1:]:
            head, body = block.split("\n", 1)
            number, _, title = head.partition(" ")
            pages[number] = (title, body.rstrip("\n"))
    return pages


def main(*args):
    en = read(EN / PAGES)
    if args:
        for r in en:
            if args[1] <= r["id"] <= args[2]:
                text = re.sub(r"^\{0d 02\}(.*)\{0d 00\}\n―+\n", r"\1\n", r["text"])
                print(f"@@ {r['id']} {joined(text.rstrip(), 45 if r['id'] >= '9' else 32)}")
        return
    fr, rows, left = load(), [], []
    moved = order(fr)
    fr = {moved.get(k, k): v for k, v in fr.items()}
    flags = {r["id"]: r["flag"] for r in read(EN / KEYS)}
    for r in en:
        if r["id"] not in fr:
            left.append(r["id"])
            continue
        title, body = fr[r["id"]]
        if r["id"] >= "9":
            text = f"{{0d 02}}{title}{{0d 00}}\n{RULE}\n{wrap(body, 479, pixels)}\n"
        else:
            head = re.match(r"(\s*Subject: )\{0d 02\}.*(\n\s*Sender: .*\n)", r["text"])
            tail = re.search(r"(\{0d 00\}\s*)?\{15 02 04 00\}\s*$", r["text"])
            text = head[1] + "{0d 02}" + title + sender(head[2]) + mail(body, r["text"], r["id"]).rstrip() + tail[0]
        rows.append({"id": r["id"], "text": text})
    write(FR / PAGES, ["id", "text"], rows)
    back = {v: k for k, v in moved.items()}
    keys = [{"id": r["id"], "flag": flags[back[r["id"]]], "title": f"{{0d 02}}{fr[r['id']][0]}{{0d 00}}"}
            for r in read(EN / KEYS) if r["id"] in fr]
    write(FR / KEYS, ["id", "flag", "title"], keys)
    mails = []
    for r in read(EN / MAILS):
        title = fr.get(f"{int(r['id']):04d}")
        if title:
            mails.append({"id": r["id"], "subject": re.sub(r"\{0d 02\}.*", lambda m: "{0d 02}" + title[0], r["subject"]),
                          "sender": sender(r["sender"])})
    write(FR / MAILS, ["id", "subject", "sender"], mails)
    print(f"{len(rows)} pages, {len(keys)} mots-clés ; restent {len(left)} : {' '.join(left[:20])}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:])
