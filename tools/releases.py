"""Une Release GitHub par mod, mise à jour à chaque version : ses liens ne changent jamais.

Usage :
  python tools/releases.py --essai [mod...]       ce qui serait fait, sans rien envoyer
  python tools/releases.py [mod...]               met à jour (nouvelle Release : en brouillon)
  python tools/releases.py --publie [mod...]      les rend publiques
  python tools/releases.py --brouillon [mod...]   les repasse en brouillon (invisibles du public)
  --remplace : renvoie l'archive même si sa taille n'a pas changé

Par défaut : les sept mods de tools/archives.py. Lancer archives.py avant, et pousser le commit
(GitHub Desktop) : l'étiquette est posée sur le commit courant, qui doit être sur GitHub.

Étiquette : <mod>, sans version, déplacée sur le dernier commit à chaque passage. Archive jointe :
dist/<mod>-<version>.zip sous le nom fixe <mod>.zip. Liens stables, à donner sur les forums :
  https://github.com/<dépôt>/releases/tag/<mod>                    page de la Release
  https://github.com/<dépôt>/releases/download/<mod>/<mod>.zip     téléchargement direct
Titre : name et version de mods/<mod>/mod.toml. Notes : traductions/lisez-moi/<mod>.txt mis en
Markdown (titres en capitales -> ###, lignes recollées). Aucune n'est marquée « Latest ».
Dépôt : remote origin. Jeton : variable GITHUB_TOKEN (fine-grained, Contents : Read and write),
sinon celui que Git garde pour github.com (git credential fill).
"""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from archives import MODS, ROOT, version  # noqa: E402

API = "https://api.github.com"


def git(*args, entree=None):
    return subprocess.run(["git", "-C", ROOT, *args], input=entree, capture_output=True, text=True,
                          check=True).stdout.strip()


def depot():
    url = git("remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?$", url)
    if not m:
        sys.exit(f"remote origin n'est pas un dépôt GitHub : {url}")
    return m.group(1), m.group(2)


def jeton():
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"]
    sortie = git("credential", "fill", entree="protocol=https\nhost=github.com\n\n")
    for ligne in sortie.splitlines():
        if ligne.startswith("password="):
            return ligne[len("password="):]
    sys.exit("pas de jeton : définir GITHUB_TOKEN ou se connecter à GitHub avec Git")


class GitHub:
    def __init__(self, proprio, nom, cle):
        self.base = f"{API}/repos/{proprio}/{nom}"
        self.cle = cle

    def appel(self, methode, url, donnees=None, corps=None, type_corps="application/json"):
        if donnees is not None:
            corps = json.dumps(donnees).encode("utf-8")
        requete = urllib.request.Request(url if url.startswith("https:") else self.base + url, data=corps,
                                         method=methode)
        requete.add_header("Authorization", f"Bearer {self.cle}")
        requete.add_header("Accept", "application/vnd.github+json")
        requete.add_header("X-GitHub-Api-Version", "2022-11-28")
        requete.add_header("User-Agent", "releases.py")
        if corps is not None:
            requete.add_header("Content-Type", type_corps)
        try:
            with urllib.request.urlopen(requete, timeout=600) as reponse:
                texte = reponse.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            sys.exit(f"{methode} {url} : {e.code} {e.read().decode('utf-8', 'replace')}")
        return json.loads(texte) if texte else {}

    def releases(self):
        toutes, page = [], 1
        while True:
            lot = self.appel("GET", f"/releases?per_page=100&page={page}")
            toutes += lot
            if len(lot) < 100:
                return toutes
            page += 1


def notes(mod):
    """Lisez-moi texte -> Markdown : sans sa première ligne (le titre de la Release), titres en
    capitales en ###, lignes d'un même paragraphe ou d'un même point de liste recollées."""
    lignes = (ROOT / "traductions/lisez-moi" / f"{mod}.txt").read_text(encoding="utf-8").splitlines()[1:]
    blocs, courant = [], []
    for ligne in lignes + [""]:
        ligne = ligne.rstrip()
        if not ligne:
            if courant:
                blocs.append(courant)
            courant = []
        else:
            courant.append(ligne)
    sortie = []
    for bloc in blocs:
        if len(bloc) == 1 and bloc[0].isupper():
            sortie.append(f"### {bloc[0].capitalize()}")
            continue
        points = []
        for ligne in bloc:
            if ligne.startswith("- ") or not points:
                points.append(ligne.strip())
            else:
                points[-1] += " " + ligne.strip()
        sortie.append("\n".join(points))
    return "\n\n".join(sortie) + "\n"


def nom_du_mod(mod):
    texte = (ROOT / "mods" / mod / "mod.toml").read_text(encoding="utf-8")
    return re.search(r'^name = "(.*)"$', texte, re.M).group(1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    essai, publie, brouillon, remplace = ("--essai" in args, "--publie" in args, "--brouillon" in args,
                                          "--remplace" in args)
    if publie and brouillon:
        sys.exit("--publie ou --brouillon, pas les deux")
    mods = [a for a in args if not a.startswith("--")] or MODS
    for mod in mods:
        if mod not in MODS:
            sys.exit(f"mod inconnu : {mod}")
        if not (ROOT / "dist" / f"{mod}-{version(mod)}.zip").exists():
            sys.exit(f"dist/{mod}-{version(mod)}.zip manque : lancer python tools/archives.py {mod}")

    proprio, nom = depot()
    commit = git("rev-parse", "HEAD")
    if git("status", "--porcelain"):
        print("attention : des changements ne sont pas commités ; la Release porte sur le dernier commit")
    etat_voulu = "publique" if publie else "brouillon" if brouillon else "état inchangé (brouillon si nouvelle)"
    if essai:
        for mod in mods:
            v = version(mod)
            print(f"{mod} : « {nom_du_mod(mod)} {v} », dist/{mod}-{v}.zip -> {mod}.zip, commit {commit[:7]}, "
                  f"{etat_voulu}")
        print("\n--- notes de", mods[0], "---\n" + notes(mods[0]))
        return

    gh = GitHub(proprio, nom, jeton())
    if gh.appel("GET", f"/commits/{commit}") is None:
        sys.exit(f"le commit {commit[:7]} n'est pas sur GitHub ({proprio}/{nom}) : le pousser d'abord")
    toutes = gh.releases()

    for mod in mods:
        v = version(mod)
        titre, archive = f"{nom_du_mod(mod)} {v}", ROOT / "dist" / f"{mod}-{v}.zip"
        nom_joint = f"{mod}.zip"
        # la Release du mod : étiquette <mod>, ou l'ancien schéma <mod>-v<version>, ou un brouillon
        # qui a perdu son étiquette (untagged-...) reconnu à son titre
        release = next((r for r in toutes if r["tag_name"] == mod), None) or \
            next((r for r in toutes if r["tag_name"].startswith(f"{mod}-v")), None) or \
            next((r for r in toutes if r["draft"] and r["name"].startswith(nom_du_mod(mod) + " ")), None)
        etait_brouillon = release["draft"] if release else True
        draft = True if brouillon else False if publie else etait_brouillon
        ancienne = release["tag_name"] if release else None

        # l'étiquette suit le dernier commit : déplacée, jamais supprimée (GitHub repasse en brouillon, avec
        # retard, une Release dont l'étiquette a disparu, même recréée entre-temps)
        ref = gh.appel("GET", f"/git/ref/tags/{mod}")
        if ref and ref["object"]["sha"] != commit:
            gh.appel("PATCH", f"/git/refs/tags/{mod}", {"sha": commit, "force": True})
        # un brouillon mis à jour sans tag_name perd son étiquette : toujours la renvoyer
        champs = {"tag_name": mod, "target_commitish": commit, "name": titre, "body": notes(mod),
                  "draft": draft, "make_latest": "false"}
        if release:
            release = gh.appel("PATCH", f"/releases/{release['id']}", champs)
            etat = "mise à jour"
        else:
            release = gh.appel("POST", "/releases", champs)
            etat = "créée"
        if ancienne and ancienne != mod and not ancienne.startswith("untagged-") and \
                gh.appel("GET", f"/git/ref/tags/{ancienne}"):
            gh.appel("DELETE", f"/git/refs/tags/{ancienne}")

        # une seule archive, au nom fixe <mod>.zip : remplacée si elle a changé
        envoi = "archive déjà jointe"
        for a in release["assets"]:
            if a["name"] != nom_joint or remplace or a["size"] != archive.stat().st_size:
                gh.appel("DELETE", f"/releases/assets/{a['id']}")
        if not any(a["name"] == nom_joint and not remplace and a["size"] == archive.stat().st_size
                   for a in release["assets"]):
            url = release["upload_url"].split("{")[0] + "?name=" + urllib.parse.quote(nom_joint)
            gh.appel("POST", url, corps=archive.read_bytes(), type_corps="application/zip")
            envoi = f"archive envoyée ({archive.stat().st_size // 1024} Ko)"
        print(f"{mod} {v} : {etat}, {'brouillon' if release['draft'] else 'publique'}, {envoi}")
        if not release["draft"]:
            print(f"  https://github.com/{proprio}/{nom}/releases/tag/{mod}\n"
                  f"  https://github.com/{proprio}/{nom}/releases/download/{mod}/{nom_joint}")


if __name__ == "__main__":
    main()
