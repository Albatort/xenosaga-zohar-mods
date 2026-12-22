"""Texte de l'Episode I : forme des tables de zmod <-> octets du jeu, et codage des accents de Noug.

Noug écrit un accent en deux octets, dd XX : le glyphe proportionnel XX + 5.
Les deux polices n'ont pas le même ordre de glyphes : font0 (cinématiques, SCE*) inverse
é/è, ó/ò, ú/ù... par rapport à font1 (terrain, menus), que zmod suit partout.
"""
FONT1 = "ÆÀÂÄÁÅÃÇÉÊËÈÍÎÏÌÐÑŒÓÔÖÒÕØÚÛÜÙÝŸ\0æàâäáåãçéêëèﬁﬂíîïìñœóôöòõøúûüùýÿ"
# font0 : aigu et grave échangés ; É Ê Ë È y sont dessinés sans accent
SWAP = str.maketrans("éèíìóòúùÍÌÓÒÚÙ", "èéìíòóùúÌÍÒÓÙÚ")
OPERANDS = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 3, 0xC: 3, 0xD: 1, 0xE: 5, 0xF: 3, 0x10: 5, 0x11: 6,
            0x12: 2, 0x13: 2, 0x17: 7, 0x18: 1, 0x19: 1, 0x1B: 1}


def to_bytes(text):
    out, i = bytearray(), 0
    while i < len(text):
        c = text[i]
        if text[i:i + 2] in ("{{", "}}"):
            out += c.encode(); i += 2; continue
        if c == "{":
            end = text.index("}", i)
            tag = text[i + 1:end]
            out += tag.encode() if tag[0] == "#" else bytes.fromhex(tag)
            i = end + 1; continue
        if c == "#":
            out += b"##"
        elif c in FONT1 and c != "\0":
            out += b"#%02x" % FONT1.index(c)
        elif c == "—":
            out += b"#86"
        else:
            out += c.encode("euc_jp")
        i += 1
    return bytes(out)


def from_bytes(data, font0=False):
    """Octets -> texte lisible (les vraies lettres), dans la forme des tables."""
    out, i = [], 0
    name = lambda g: FONT1[g].translate(SWAP) if font0 else FONT1[g]
    while i < len(data):
        b = data[i]
        if b == 0xDD and i + 1 < len(data) and data[i + 1] + 5 < len(FONT1):
            out.append(name(data[i + 1] + 5)); i += 2
        elif b == 0x23:
            if data[i + 1:i + 2] == b"#":
                out.append("#"); i += 2; continue
            try:
                g = int(data[i + 1:i + 3], 16)
            except ValueError:
                out.append("{23}"); i += 1; continue
            out.append(name(g) if g < len(FONT1) and g != 31 else "—" if g == 0x86 else "{#%02x}" % g); i += 3
        elif b in (9, 10):
            out.append(chr(b)); i += 1
        elif b < 0x20:
            n = 1 + (OPERANDS.get(b, 0) if b != 0x15 else 1 + data[i + 1])
            out.append("{" + data[i:i + n].hex(" ") + "}"); i += n
        elif b < 0x80:
            out.append({123: "{{", 125: "}}"}.get(b, chr(b))); i += 1
        else:
            try:
                out.append(data[i:i + 2].decode("euc_jp")); i += 2
            except UnicodeDecodeError:
                out.append("{%02x}" % b); i += 1
    return "".join(out)


def is_font0(table):
    return table.rsplit("/", 1)[-1].startswith("SCE")
