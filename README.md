# Xenosaga en français pour Project Zohar

Des mods qui affichent la trilogie Xenosaga en français dans [Project Zohar](https://github.com/OpokXeno/project-zohar), le portage PC natif des jeux PS2. Ils s'ajoutent par-dessus la version américaine du jeu, sans modifier les disques.

Ce dépôt contient les scripts et les sources éditables des mods, mais aucun fichier du jeu. Pour jouer, prenez les archives publiées. Pour reconstruire les mods, il vous faut vos propres disques (voir plus bas).

## Les mods

| Mod | Contenu |
| --- | --- |
| `x1-fr` | Episode I : la traduction de Noug (patch v1.30), complétée (combat, menus, mini-jeux, terminal), images du combat et du titre redessinées, sous-titres des vidéos |
| `x2-fr`, `x2-de` | Episode II : les textes et images de la version européenne officielle, en français ou en allemand, plus environ 160 textes d'interface absents du disque |
| `x3-fr` | Episode III : la traduction de Noug (patch v1.00), complétée (menus, narrations, base de données, puzzle), images redessinées |
| `x1-polices-hd`, `x2-polices-hd`, `x3-polices-hd` | Polices 4 fois plus nettes, pour toutes les langues en alphabet latin |

Ce que nous avons traduit nous-mêmes l'a été avec l'aide d'une IA. Les corrections sont bienvenues.

Il faut Zohar 0.4.0 ou plus récent.

## Télécharger

Chaque mod a une page de téléchargement, mise à jour à chaque version : ces liens ne changent pas.

| Mod | Page | Archive |
| --- | --- | --- |
| `x2-fr` | [x2-fr](https://github.com/Albatort/xenosaga-zohar-mods/releases/tag/x2-fr) | [x2-fr.zip](https://github.com/Albatort/xenosaga-zohar-mods/releases/download/x2-fr/x2-fr.zip) |
| `x2-de` | [x2-de](https://github.com/Albatort/xenosaga-zohar-mods/releases/tag/x2-de) | [x2-de.zip](https://github.com/Albatort/xenosaga-zohar-mods/releases/download/x2-de/x2-de.zip) |
| `x1-polices-hd` | [x1-polices-hd](https://github.com/Albatort/xenosaga-zohar-mods/releases/tag/x1-polices-hd) | [x1-polices-hd.zip](https://github.com/Albatort/xenosaga-zohar-mods/releases/download/x1-polices-hd/x1-polices-hd.zip) |
| `x2-polices-hd` | [x2-polices-hd](https://github.com/Albatort/xenosaga-zohar-mods/releases/tag/x2-polices-hd) | [x2-polices-hd.zip](https://github.com/Albatort/xenosaga-zohar-mods/releases/download/x2-polices-hd/x2-polices-hd.zip) |
| `x3-polices-hd` | [x3-polices-hd](https://github.com/Albatort/xenosaga-zohar-mods/releases/tag/x3-polices-hd) | [x3-polices-hd.zip](https://github.com/Albatort/xenosaga-zohar-mods/releases/download/x3-polices-hd/x3-polices-hd.zip) |

`x1-fr` et `x3-fr` ne sont pas encore diffusés : ils attendent l'accord de Noug.

Chaque archive contient le mod (`.zpk`), son lisez-moi et des captures. Dans le lanceur de Zohar, ouvrez l'écran Mods du jeu, cliquez sur « Add a mod » et choisissez le `.zpk`.

## Reconstruire les mods

### Ce qu'il faut fournir

Rien de tout cela n'est dans le dépôt.

- **Zohar** : la [version Windows](https://github.com/OpokXeno/project-zohar/releases), décompressée dans `bin/`, avec [xdelta3](https://github.com/jmacd/xdelta-gpl/releases) 3.1.0 (`bin/xdelta3.exe`).
- **Les disques américains** dans `iso/ntsc/` : SLUS-20469 (I), SLUS-20892 et SLUS-21133 (II), SLUS-21389 et SLUS-21417 (III). Les noms sont libres, sauf pour le disque 1 d'Episode III, que `x3_importe.py` lit directement : `Xenosaga Episode III - Also sprach Zarathustra (USA) (Disc 1).iso`.
- **Les disques européens d'Episode II** dans `iso/pal/` (SLES-82034 et SLES-82035), pour `x2-fr` et `x2-de`.
- **Les patchs de Noug** dans `patches/` : `XenosagaUS-FR-patch-v1.30-Noug.xdelta` pour I, et les deux `Xenosaga3DVD*US-FR-patch-v1.00-Noug.xdelta` pour III, avec leurs lisez-moi.
- **Python 3.11** et ses modules : `pip install pillow numpy pyspellchecker av`. PyAV (`av`) ne sert qu'à relire les sous-titres incrustés dans les vidéos d'Episode I.
- **Le dépôt de Zohar**, cloné dans `vendor/project-zohar/` : sa documentation et son code servent de référence.

Un xdelta ne s'applique qu'au dump exact utilisé par son auteur. S'il refuse votre disque, cherchez le bon dump plutôt que de forcer.

### Les étapes

Toutes les commandes se lancent depuis la racine du dépôt.

```sh
# 1. Appliquer les patchs de Noug (I et III)
bin/xdelta3 -d -s "iso/ntsc/Xenosaga Episode I - Der Wille zur Macht (USA).iso" \
    "patches/XenosagaUS-FR-patch-v1.30-Noug.xdelta" iso/fr/x1-fr.iso
#    idem pour les deux disques d'Episode III : iso/fr/x3-fr-disc1.iso et x3-fr-disc2.iso

# 2. Convertir les disques pour Zohar (les deux disques d'un jeu dans le même dossier)
bin/zconv convert "iso/ntsc/<disque>.iso" work/en/x1/data/x1
#    work/en/<jeu> : américains ; work/fr/x1 et work/fr/x3 : patchés ; work/pal/x2 : européens

# 3. Extraire les textes et les images d'origine
#    les commandes exactes de chaque jeu sont dans CLAUDE.md (« Flux de travail »)

# 4. Construire et vérifier les mods
python tools/x1_construit.py
python tools/x2_construit.py
python tools/x3_construit.py
python tools/x1_polices_hd.py
python tools/polices_hd.py

# 5. Produire les archives : mods/<mod>.zpk et dist/<mod>-<version>.zip
python tools/archives.py

# 6. Publier une Release GitHub par mod (commit poussé d'abord)
python tools/releases.py --essai       # ce qui serait fait
python tools/releases.py               # met à jour (une nouvelle Release reste en brouillon)
python tools/releases.py --publie      # Releases publiques
python tools/releases.py --brouillon   # repassées en brouillon
```

Chaque script de construction lance `zmod check` à la fin. Seul `x3-polices-hd` doit afficher une erreur : la taille de sa planche est celle que le jeu demande, pas celle que `zmod` attend.

### Le détail

[CLAUDE.md](CLAUDE.md) est le carnet de bord du projet, en français. Il décrit chaque script, l'ordre complet à suivre après une réimportation, les formats des jeux, les pièges rencontrés et la façon de vérifier chaque écran en jeu.

## Organisation du dépôt

```text
tools/         les scripts Python ; tools/x1_trad/, tools/x3_trad/ : nos traductions ; tools/polices/ : police Jost
traductions/   les sources éditables des mods (CSV, images redessinées), les lisez-moi et les captures
CLAUDE.md      le carnet de bord du projet
```

Ces dossiers sont créés par les étapes ci-dessus et ne sont pas suivis par git : `iso/`, `patches/`, `bin/`, `vendor/`, `work/`, `extract/`, `mods/` et `dist/`.

## Crédits

- **Episode I** : traduction de Noug (patch v1.30), programmation de Bahabulle et RyleFury.
- **Episode III** : traduction de Noug (patch v1.00).
- **Episode II** : traduction officielle européenne (Namco, Monolith Soft).
- **Project Zohar** : OpokXeno et ses contributeurs.
- **Polices HD** :
  - x2 et x3 : dessinées d'après [Jost](https://github.com/indestructible-type/Jost), sous licence SIL Open Font License (`tools/polices/OFL.txt`) ;
  - x1 : dessinées d'après Arial et Bahnschrift.

Xenosaga est une marque de Bandai Namco Entertainment. Ce projet n'est ni affilié à Bandai Namco ni à Monolith Soft, ni approuvé par eux.
