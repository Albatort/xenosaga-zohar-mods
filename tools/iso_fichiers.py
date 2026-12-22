"""Copie des fichiers du jeu tels qu'ils sont sur un disque (ISO lu, jamais modifié).

Usage : python tools/iso_fichiers.py <iso> <dossier> <motif>...
        python tools/iso_fichiers.py iso/fr/x3-fr-disc1.iso work/brut/x3-fr "cf/us/*.sb" "bat/us/*"

Les jeux rangent leurs fichiers dans des archives X?.00, .01, .02... : `zconv list` donne pour chacun
le groupe, le secteur (compté depuis le début du groupe, archive d'index .N0 comprise) et la taille.
"""
import fnmatch
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def toc(f):
    f.seek(16 * 2048)
    d = f.read(2048)
    f.seek(struct.unpack_from("<I", d, 158)[0] * 2048)
    root, o, out = f.read(struct.unpack_from("<I", d, 166)[0]), 0, {}
    while o < len(root):
        if not root[o]:
            o = (o // 2048 + 1) * 2048
            continue
        name = root[o + 33:o + 33 + root[o + 32]].decode("latin1").split(";")[0]
        out[name] = struct.unpack_from("<I", root, o + 2)[0], struct.unpack_from("<I", root, o + 10)[0]
        o += root[o]
    return out


def main(iso, folder, *patterns):
    listing = subprocess.run([ROOT / "bin/zconv.exe", "list", iso], capture_output=True, text=True, check=True).stdout
    wanted = []
    for line in listing.splitlines():
        part = line.split(None, 5)
        if len(part) == 6 and re.fullmatch(r"\d\d", part[0]):
            name = part[5].replace("\\", "/")
            if any(fnmatch.fnmatch(name, p) for p in patterns):
                wanted.append((part[0], int(part[1]), int(part[2]), name))
    with open(iso, "rb") as f:
        t = toc(f)
        for group, sector, size, name in wanted:
            parts = sorted((k, v) for k, v in t.items() if re.search(rf"\.{group[0]}\d$", k))
            at = sector * 2048
            data = bytearray()
            for _, (lba, length) in parts:
                if at >= length:
                    at -= length
                    continue
                f.seek(lba * 2048 + at)
                data += f.read(min(size - len(data), length - at))
                at = 0
                if len(data) == size:
                    break
            out = Path(folder) / name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    print(f"{len(wanted)} fichiers -> {folder}")


if __name__ == "__main__":
    main(*sys.argv[1:])
