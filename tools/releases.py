"""Une Release GitHub par mod, avec son archive dist/<mod>-<version>.zip et son lisez-moi comme notes.

Usage :
  python tools/releases.py --essai [mod...]      ce qui serait fait, sans rien envoyer
  python tools/releases.py [mod...]              crée ou met à jour des brouillons (invisibles du public)
  python tools/releases.py --publie [mod...]     les rend publiques
  --remplace : remplace une archive déjà jointe sous le même nom (sinon elle est laissée)

Par défaut : les sept mods de tools/archives.py. Lancer archives.py avant, et pousser le commit
(GitHub Desktop) : la Release est attachée au commit courant, qui doit être sur GitHub.

Étiquette : <mod>-v<version> (x1-fr-v0.3), titre : name et version de mods/<mod>/mod.toml.
Notes : traductions/lisez-moi/<mod>.txt, mis en Markdown (titres en capitales -> ###, lignes recollées).
Dépôt : remote origin. Jeton : variable GITHUB_TOKEN, sinon celui que Git garde pour github.com
(git credential fill, le gestionnaire installé avec Git ; il ouvre une connexion s'il n'en a pas).
Relançable : une Release qui existe déjà est mise à jour, pas dupliquée.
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
    essai, publie, remplace = "--essai" in args, "--publie" in args, "--remplace" in args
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
    if essai:
        for mod in mods:
            v = version(mod)
            print(f"{mod}-v{v} : « {nom_du_mod(mod)} {v} », dist/{mod}-{v}.zip, commit {commit[:7]}, "
                  f"{'publique' if publie else 'brouillon'}")
        print("\n--- notes de", mods[0], "---\n" + notes(mods[0]))
        return

    gh = GitHub(proprio, nom, jeton())
    if gh.appel("GET", f"/commits/{commit}") is None:
        sys.exit(f"le commit {commit[:7]} n'est pas sur GitHub ({proprio}/{nom}) : le pousser d'abord")
    toutes = gh.releases()

    for mod in mods:
        v = version(mod)
        etiquette, archive = f"{mod}-v{v}", ROOT / "dist" / f"{mod}-{v}.zip"
        # un brouillon mis à jour sans tag_name perd son étiquette (untagged-...) : la renvoyer
        # toujours, et reconnaître aussi un brouillon à son titre
        champs = {"tag_name": etiquette, "name": f"{nom_du_mod(mod)} {v}", "body": notes(mod), "draft": not publie}
        release = next((r for r in toutes if r["tag_name"] == etiquette), None) or \
            next((r for r in toutes if r["draft"] and r["name"] == champs["name"]), None)
        if release:
            if release["draft"] is False and not publie:
                champs["draft"] = False  # ne jamais repasser une Release publique en brouillon
            if release["draft"]:
                champs["target_commitish"] = commit  # un brouillon suit le dernier commit poussé
            release = gh.appel("PATCH", f"/releases/{release['id']}", champs)
            etat = "mise à jour"
        else:
            release = gh.appel("POST", "/releases", {"tag_name": etiquette, "target_commitish": commit, **champs})
            etat = "créée"

        jointe = next((a for a in release["assets"] if a["name"] == archive.name), None)
        if jointe and remplace:
            gh.appel("DELETE", f"/releases/assets/{jointe['id']}")
            jointe = None
        if jointe:
            envoi = "archive déjà jointe"
        else:
            url = release["upload_url"].split("{")[0] + "?name=" + urllib.parse.quote(archive.name)
            gh.appel("POST", url, corps=archive.read_bytes(), type_corps="application/zip")
            envoi = f"archive envoyée ({archive.stat().st_size // 1024} Ko)"
        print(f"{etiquette} : {etat}, {'brouillon' if release['draft'] else 'publique'}, {envoi}\n  {release['html_url']}")


if __name__ == "__main__":
    main()
