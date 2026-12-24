# Xenosaga : mods de traduction pour Project Zohar

## Objectif

Produire des mods qui affichent la trilogie Xenosaga en français dans [Project Zohar](https://github.com/OpokXeno/project-zohar), le portage PC natif des trois jeux PS2. Un mod par épisode (`x1`, `x2`, `x3`). Pour l'Episode II, un mod **par langue du disque européen**, pas seulement le français.

On ne patche **pas** les ISO : Zohar convertit le disque NTSC-U de l'utilisateur, puis applique par-dessus un mod (dossier ou `.zpk`) contenant des CSV.

Langue de travail : français.

## Données d'entrée

Fournies par l'utilisateur :

| Jeu | Cible | Source des traductions | Mods |
| --- | --- | --- | --- |
| x1 | ISO NTSC-U | patch xdelta français | `x1-fr` |
| x2 | ISO NTSC-U (2 disques) | ISO européenne officielle (2 disques) | `x2-<langue>`, un par langue présente sur le disque |
| x3 | ISO NTSC-U (2 disques) | patch xdelta français | `x3-fr` |

## État

- [x] ISO NTSC-U, patchs xdelta et ISO européenne reçus
- [x] Zohar 0.4.2 installé dans `bin/` (22/12/2026 ; `zmod check` à 0 erreur pour les sept `.zpk`, x1, x2 et x3 vus en jeu en 1440p avec les polices HD), dépôt cloné dans `vendor/`, arborescence créée
- [x] Tous les disques convertis (NTSC-U, européens, ISO patchées)
- [x] Textes anglais des trois jeux extraits
- [x] Patchs xdelta appliqués ; textes français de x1 extraits
- [x] Langues du disque européen de x2 : `en`, `fr`, `de`
- [x] x2-fr et x2-de 0.1 : construits (textes et images), vus en jeu (scène, vidéo, menus, combat, titre)
- [x] x1-fr 0.1 : construit, vu en jeu (terrain et cinématique)
- [x] x1-fr : ce que Noug a laissé en anglais traduit par nous (combat, menus, mini-jeux, terminal, ~900 répliques), vu en jeu
- [x] Archives produites (`tools/archives.py`, 18/12/2026 : `mods/<mod>.zpk`, et `dist/<mod>-<version>.zip` pour les quatre, avec lisez-moi et captures) : x1-fr 0.3, x2-fr 0.3, x2-de 0.3 (22/12/2026 : contrôle des données de fin de l'Episode I, vide sur le disque européen ; 24/12/2026 : aides des combats repliées pour la fenêtre NTSC-U), x3-fr 0.3 (x1 et x3 demandent Zohar 0.4.0). `zmod check` : 0 erreur partout. Chacune chargée en jeu. Non diffusées : accords de Noug et tutoriels de x1 (fichiers du jeu) à régler avant
- [ ] x1-fr : faire relire nos traductions
- [x] Glossaire appliqué (règles de l'utilisateur, 18/12/2026) : x2 l'emporte sur Noug, les noms que Noug a laissés en anglais dans x3 sont traduits, tous les textes suivent (Noug compris). x3 : combat et menu des éthers vus en jeu
- [x] x3 : `BOOST` redessiné en `TURBO` (planches `window0-2`, deux versions), « R1 Turbo » ajouté (`njBtlText:0:41`), vus en jeu ; x1 vu en jeu après harmonisation (combat, menu)
- [x] Polices HD pour x1 (1.2), x2 (1.0) et x3 (1.1) (`x*-polices-hd`), vues en jeu et archivées ; 1.1 (22/12/2026) : contournements de la 0.4.1 retirés, Zohar 0.4.2 demandé
- [ ] Glossaire : termes de dialogue (`statut` divergent, catégorie `dialogue`) à trancher à la main
- [x] x1 : menu de l'écran titre (Nouvelle partie, Continuer) redessiné, vu en jeu
- [x] x1 : logo « Boost » du combat redessiné en « Turbo », commandes ITEM/MOVE/GUARD en OBJET/BOUGER/GARDE, bandeau `L1◀CHANGER` / `TURBO▶R1`, messages `CRIT`, `INV`, `RATE` et `HI-CRITIQUE` (`x1_images.py`), vus en jeu sauf `INV` (il faut un état qui change les dégâts en soins, sans action de debug pour le poser)
- [x] x1 : sous-titres incrustés de Noug extraits en texte horodaté (37 vidéos, 1 269 répliques relues sur l'image), fichiers `.cap` produits ; proposition à Zohar rédigée (`work/proposition-zohar-sous-titres-x1.md`)
- [x] x1-fr : les 37 `.cap` ajoutés au mod par `x1_construit.py` (dans `files/data/movie/mpeg2/`), vus en jeu (`1022`), avec le bandeau sombre de Zohar (`caption_background`) qui estompe l'anglais incrusté. 84 répliques trop larges recoupées (contrôle de la 0.4). `x1-fr-complement` supprimé : ses tutoriels de combat sont passés dans x1-fr, ses vidéos (3 Go) abandonnées
- [x] x3-fr 0.1 : textes de Noug importés (scripts, sous-titres, menus, tables de combat), vu en jeu (dialogue, menu) ; sous-titres de vidéo vus en jeu (`s000600`, lieu `7015`)
- [x] x3-fr : ce que Noug a laissé en anglais traduit par nous (menus, narrations, bonus, puzzle, base de données) ; puzzle et catégories de la base vus en jeu
- [x] x3-fr : index alphabétique de la base reclassé en français, fiches de la base vues en jeu
- [x] x3-fr : images redessinées (noms de lieux, menu titre, libellés de fenêtres et de combat) ; titre, nom de lieu, `ATTAQUANT` et `COMMANDE` vus en jeu ; « FIN DE PARTIE » (écran `GAME OVER`) vu en jeu
- [ ] x3-fr : voir en jeu les menus et les narrations (il faut une sauvegarde avancée), les sous-zones, « Appuyez sur ● », `ATTENTION!`, `BLOQUÉ`, `INFO ENNEMI`

Mettre à jour cette liste et la section « À vérifier » au fil du projet.

## Arborescence

```text
iso/ntsc/               ISO NTSC-U d'origine (hors git, lecture seule)
iso/pal/                ISO européennes de x2 (hors git, lecture seule)
patches/                xdelta fournis (hors git)
iso/fr/                 ISO x1 et x3 patchées, générées par nous (hors git)
vendor/project-zohar/   clone du dépôt, pour la doc et le code (hors git)
bin/                    release Windows de Zohar : zohar, zconv, zmod (hors git)
work/en/<jeu>/          données utilisateur Zohar du disque NTSC-U (hors git)
work/fr/<jeu>/          idem pour les ISO patchées ; work/pal/x2/ pour l'européenne (hors git)
extract/en/<jeu>/       sortie de `zmod extract` (hors git)
extract/<langue>/<jeu>/ textes traduits extraits (hors git)
traductions/<mod>/      source éditable des mods, accents en clair : c'est ici qu'on corrige
tools/                  nos scripts Python ; tools/polices/ : Jost (police libre)
mods/<jeu>-<langue>/    les mods (et <jeu>-polices-hd), générés depuis traductions/ : ne pas éditer ; mods/<mod>.zpk : leurs archives
dist/                   .zip à diffuser : .zpk, notre lisez-moi (traductions/lisez-moi/), celui de Noug (x1, x3), captures (traductions/captures/<mod>/)
```

## Règles

- Ne jamais modifier les ISO, ni committer d'ISO, de `.zpk` de jeu ou de fichier extrait.
- Un mod ne contient que nos changements : lignes CSV modifiées, glyphes, images redessinées. Jamais un fichier du jeu entier si une forme éditable existe.
- Créditer les auteurs des patchs xdelta (x1, x3) dans `mod.toml`. Avant toute diffusion d'un mod qui reprend leurs textes ou ceux du disque européen, demander à l'utilisateur.
- Dans les CSV : ne modifier que la colonne `text`, jamais `id`.
- Toujours passer `zmod check` avant d'annoncer qu'un mod est prêt, puis le voir en jeu.

## Jeux

| Id | Épisode | Disques pris en charge (NTSC-U) |
| --- | --- | --- |
| `x1` | Episode I | SLUS-20469 |
| `x2` | Episode II | SLUS-20892, SLUS-21133 |
| `x3` | Episode III | SLUS-21389, SLUS-21417 |

Les disques japonais sont aussi jouables. Les disques européens (Episode II : SLES-82034/82035) sont reconnus et convertis, mais le jeu ne démarre pas dessus : ils ne servent ici que de source de texte.

## Flux de travail

Commandes à lancer depuis la racine ; exemple pour `x1`.

```sh
# 1. Identifier puis convertir (pour x2/x3 : les deux disques dans le même dossier)
bin/zconv identify iso/ntsc/x1.iso
bin/zconv convert iso/ntsc/x1.iso work/en/x1/data/x1

# 2. Extraire textes et tables
bin/zmod extract --game x1 --data-dir work/en/x1 extract/en/x1 "text/**" "data/scene/*.evt" \
  data/yamamoto/batdat.bin "data/endou/**" "data/karakama/*.dat" "data/umn/**"

# 3. Remplir la colonne `text`, puis générer le mod et le vérifier
bin/zmod diff  --game x1 --data-dir work/en/x1 extract/en/x1 mods/x1-fr --id x1-fr --name "Xenosaga Episode I - Français"
bin/zmod check --game x1 --data-dir work/en/x1 mods/x1-fr

# 4. Tester, puis empaqueter
bin/zohar --game x1 --data-dir work/en/x1 --mod mods/x1-fr
bin/zmod pack --game x1 mods/x1-fr
```

Motifs d'extraction de `x2` : `"text/**" "cf/en/*.sbl" "model/map/en/*.sbl" "movie/en/*.txt" "yosikawa/*.txd"` pour le texte, `yamamoto/batdat.us "matumoto/*.dat" "cf/*.ene" cf/sc1610.sb` pour les tables.
`x3` est pris en charge par `zmod`, même si le guide de modding ne parle que de x1 et x2. Fichiers sous un dossier `us` : `cf/us`, `bat/us` (dont `batdat.bin`), `mnu/us`, `mnu/pse/us`, `evt/us`, `mov/us`, `mg1/us`, plus `text/**`.

`zmod extract` conserve les tables déjà présentes : il n'écrase pas les traductions en cours.

### x1 et x3 : appliquer le xdelta

```sh
xdelta3 -d -s iso/ntsc/x1.iso patches/x1-fr.xdelta iso/fr/x1-fr.iso
```

- `bin/xdelta3.exe` : version officielle 3.1.0. Les trois patchs de Noug s'appliquent sans erreur aux ISO fournies.
- Un xdelta exige exactement l'ISO source utilisée par ses auteurs. Si la somme de contrôle ne correspond pas, chercher le bon dump ; ne pas contourner avec `-n`.
- L'ISO patchée reste une version NTSC-U : `zconv` devrait l'accepter comme variante non testée, et `zmod` l'extraire aux mêmes chemins et `id` que l'anglais.
- Comparer l'ISO patchée à l'originale, fichier par fichier, montre ce que les traducteurs ont changé : textes, police, images, exécutable.

### x1 : construire le mod

```sh
python tools/x1_importe.py      # une seule fois ; refuse d'écraser traductions/x1-fr
python tools/x1_construit.py    # traductions/x1-fr -> mods/x1-fr, puis zmod check
python tools/compare_textes.py extract/en/x1 extract/fr/x1
```

Ce que Noug a laissé en anglais, traduit par nous (sources dans `tools/x1_trad/`, à relancer avant `x1_construit.py`) :

```sh
python tools/x1_reste.py [motif]       # ce qui reste en anglais
python tools/x1_complete.py [table]    # x1_trad/<table>.txt -> text/<table>.csv (menus, battle, mini-jeux...)
python tools/x1_scenes.py [reste]      # x1_trad/scenes.txt -> text/scenes/ ; reprend aussi les répliques identiques de Noug
python tools/x1_pages.py [montre A B]  # x1_trad/pages*.txt -> terminal (pages, mots-clés, courriels)
python tools/x1_tables.py              # plug-ins, adresses de segments, lieux de sauvegarde, objets 65-70
python tools/x1_largeur.py <iso>       # une fois : largeurs des glyphes de font1, pour le repli exact
python tools/x1_images.py [montre]     # logo Boost -> Turbo, commandes du combat (traductions/x1-fr/textures)
python tools/x1_soustitres.py cap      # tools/x1_trad/sous-titres/*.txt -> work/x1-cap/*.cap
```

- Images : sources extraites par `bin/zmod extract --game x1 --data-dir work/en/x1 extract/en/x1img "data/yamamoto/**"`. Le logo est dans `data/yamamoto/stat/stat.xtx`, planche 8 bits vue par 7 palettes à 4 adresses de base : la mémoire va par pages de 128x64 pixels (8 par rangée), et une base plus grande de `0x20` montre les mêmes pixels une page plus tôt (`vers_vue`). Lettres en Segoe Script Bold, dégradé rouge-blanc, trait bleu-blanc redessiné. Commandes (`stat/manu.xtx`, une vue) : OBJET, BOUGER (« Déplacer » ne tient pas), GARDE, composées avec les lettres de l'image (B d'après R, J d'après U) ; ETHER, A.G.W.S. et W-ACT restent, comme dans nos textes. Bandeau du bas : `CHANGER` et `TURBO` recomposés avec les bandes de 8 colonnes de ses propres lettres (U d'après O, R d'après B et A ; celui de « R1 » est plus gras). Messages de dégâts (`x1_dmgMsgUVTbl` de `menu.c` : cases fixes de 43 et 31 px) : CRTC → CRIT, REV (dégâts inversés en soins, `calcRevHit`) → INV, MISS → RATE (pas de place pour l'accent) ; ST et DEF restent. Police binaire : lettres d'un indice, contour d'un pixel ; A et N dessinés. `HI-CRITICAL` (indicateur de critiques à zéro, `menuCritObjDraw`) → `HI-CRITIQUE` : Q, U, E recomposés par bandes de colonnes de H et C ; seules les vues 00 et 01 le montrent. `POINT ×` reste.
- Écran titre (`data/yajima/title_obj.xtx/00.png`, extrait par `zmod extract ... "data/yajima/**"`) : « New Game » et « Continue » redessinés en Arial gras (« Nouvelle partie », « Continuer »), vus en jeu (sans `scene=`, vers l'image 750). « Options » est dessiné par Zohar (`title_options_label.inc`), hors de portée d'un mod, et se dit pareil en français.
- Voir `RATE` et `HI-CRITIQUE` : `battle=30.0,pilot=1,level=40` (raté vers l'image 246, `HI-CRITIQUE` après le critique de l'image 1101, vers 1150) ; `--report` note chaque coup (`hit` : octet bas 0 = raté, `0x100` = critique). Tutoriel de combat : `battle=1.3,map=36` (lot 3 de `think001`). Noug n'y a traduit que les dernières pages (« Maintenant, les ennemis vont attaquer… », types d'ennemis) : le reste de `think001` est en anglais.
- Voir les commandes : `battle=68.0` **sans** `--no-input` (il fige la manette, même pour `--debug-action`), `pad:south` à l'image 300 (la touche `X` ne fait rien), puis `pad:dpdown` pour descendre.

- Polices sans accents : commandes et noms du combat, titres en petites capitales des fenêtres, écran de sauvegarde. Pas de `« »` dans font1 : guillemets droits.
- Jeu de cartes : son affichage change `#` en `'`, ce qui casse le codage `#xx` des accents. `x1_construit.py` y écrit les accents en codes EUC (`{d0 e9}`...).
- `%` suivi d'une espace compte comme conversion printf : écrire « 10 pour cent » dans les textes du programme.
- Courriels : mise en page à chasse fixe (un signe japonais = 2 colonnes, 43 au plus). Le DSL de `x1_pages.py` (cadres `[[n` ... `]]`, `$TREE`, signatures `$SIG1-4`, `$AT` pour retomber à la hauteur d'une image) est décrit dans le script. L'objet est aussi dans `mails.csv`, préfixe `Subject: ` gardé.
- Base de données : repli au pixel près (479 px) grâce à `x1_largeur.py`. Le jeu suppose que la liste suit les numéros de page : `x1_pages.py` classe les mots-clés en français, donne à chacun le numéro de sa place (avec son drapeau de déblocage), et écrit `files/data/umn/db_fileno.txt` (barre d'index sans Q ni X).

- **Les deux polices n'ont pas le même ordre de glyphes**, contrairement à ce que dit la doc de Zohar. `font0` (cinématiques, tables `SCE*`) échange é/è, ó/ò, ú/ù, í/ì par rapport à `font1` (terrain `ST*`, menus), et y dessine É È Ê Ë sans accent. `x1_construit.py` compense : dans `traductions/`, écrire les vraies lettres.
- Noug code un accent `dd XX`, glyphe `XX + 5` (`tools/x1_texte.py`).
- Son patch traduit les scènes, les objets d'événement, le guide du terminal et environ 115 textes de menu dans l'exécutable (sans accents, tronqués ; repris au propre à la main dans `text/menus.csv`). Les overlays sont intacts : `battle.csv`, `title-and-terminal.csv`, jeu de cartes, casino et jeu A.G.W.S. sont en anglais, comme les courriels et pages du terminal.
- 37 vidéos ont des sous-titres incrustés par Noug. On ne reprend pas ses vidéos (3 Go) : leurs sous-titres sont dans x1-fr sous forme de `.cap` (ci-dessous). Ses tutoriels de combat (`think*.bin`, membres de `cf*.a`) sont des fichiers du jeu : `tools/x1_tutoriels.py` (lancé par `x1_construit.py`) les reprend de `work/fr/x1` dans `traductions/x1-fr/files/`, hors git. x1-fr en contient donc, à signaler avant toute diffusion.
- Sous-titres des vidéos en texte : `tools/x1_trad/sous-titres/<film>.txt` (lignes `début fin texte`, en images à 30 par seconde, `\` pour un retour à la ligne). Zohar sait déjà afficher `data/movie/mpeg2/<film>.cap` à côté du `.pss` (`x1_GameMpeg2Play`, `game_movie.c` : `m:s:i texte`, une entrée sans texte efface, accents en `#xx` comme dans `translations.md`, mais dessinés avec font0 : `cap` applique l'échange é/è, í/ì, ó/ò, ú/ù, corrigé le 22/12/2026), absent du disque NTSC-U ; `zmod check` l'accepte et le contrôle depuis la 0.4.0. Chaîne de `tools/x1_soustitres.py` :
  - `detecte` compare les vidéos de Noug (`FR` du script : l'ancien `mods/x1-fr-complement`, supprimé ; à ressortir de `iso/fr/x1-fr.iso` pour relancer la détection) aux anglaises (`extract/en/x1vid`, par `zmod extract ... "data/movie/mpeg2/<film>.pss"`, 3 Go, PyAV) : lettres blanches absentes de l'original dans la bande 300-420, découpées quand le recouvrement de deux images tombe sous 0,5 ; `work/x1-st/<film>/` (masques, vues en couleur, `horaires.json`).
  - `ocr` passe l'OCR de Windows (`tools/ocr.ps1`, fr-FR) sur les masques et les vues ; `ecrit` garde la meilleure lecture (pyspellchecker) dans les `.txt` sans les écraser.
  - `corrige` applique `corrections.txt` (`film début | texte`, `-` supprime), relu à l'œil sur les images : à relancer seulement après `ecrit` (il écrase les retouches faites depuis : coquilles, glossaire). `planche <film>` montre images et textes ; `cap` écrit les `.cap` (ASCII, CRLF ; `°` devient `o`, `’` `'`, `« »` `"` ; retour à la ligne `\n` : le jeu saute le signe qui suit `\`).
  - En jeu : `files/data/movie/mpeg2/<film>.cap` dans un mod suffit. `x1_construit.py` les écrit dans `mods/x1-fr`. Une ligne doit faire moins de 510 px (jusqu'à trois lignes, vu en jeu) ; `zmod check` ne signale que la première trop large de chaque fichier : corriger et relancer.
  - Bandeau sombre : `caption_background = true` dans `mod.toml` (85 %, ou un entier de 1 à 100), dessiné par Zohar derrière la réplique, centrée dessus. Il remplace nos codes de police (`BANDEAU`, retiré). Un id de mod n'accepte que `a-z 0-9 - _ .`. Voir une vidéo : `--game-arg scene=cf2130 --debug-action "@ready x1.movie name=1022"` (à `cf0210`, une fenêtre ouverte bloque l'action).
- Guide `01:13` : reste en anglais, `zmod` refuse son icône de bouton `{1e}{00}`.
- Voir le terminal : `--game-arg terminal=1` (ou `terminal=database`), menu : `scene=cf2130` puis `V` à l'image 600 (à 400, rien ne s'ouvre), combat : `battle=68.0`. Ne pas lancer plusieurs `zohar` sur le même dossier de données (cache de mods partagé : le mod n'est alors pas appliqué).
- Voir une scène : `bin/zohar --game x1 --pack work/en/x1/data/x1/main.zpk --data-dir <dossier vide> --hidden --step --no-input --frames 5000 --game-arg scene=ev1010 --mod mods/x1-fr --capture <dossier>/c%05d.png --capture-every 125` (`cf0210` : terrain).

### Polices HD (x1, x2, x3)

```sh
bin/zmod extract --game x1 --data-dir work/en/x1 extract/en/x1font "data/font*.tex"
bin/zmod extract --game x2 --data-dir work/en/x2 extract/en/x2font "font*.us"
bin/zmod extract --game x3 --data-dir work/en/x3 extract/en/x3font "mnu/us/font*.bin"
python tools/x1_polices_hd.py [montre]   # x1-polices-hd
python tools/polices_hd.py [montre]      # x2-polices-hd et x3-polices-hd ; tools/polices/Jost.ttf (Google Fonts, OFL, licence à côté)
```

- Mods à part, 1.0, vus en jeu en 1440p, avec et sans les mods de langue. Seules les polices : les images redessinées ne sont pas agrandies (choix de l'utilisateur). Lisez-moi en anglais et en français (`README.txt`).
- Chaque glyphe est redessiné en ×4 dans les colonnes encrées de l'original, seules dessinées par le jeu, sur la même ligne de base, étiré de 12 % au plus. Pixels presque transparents supprimés : le jeu les dessine opaques.
- x1 : 256 glyphes proportionnels de la planche 3 (rangée `p >> 5` à y = 672 + 24 r, r = 0, 1, -1 ... -6). Police Jost, comme x2 et x3 (1.2, 22/12/2026 ; jusqu'à la 1.1 : Arial gras et Bahnschrift, polices de Windows) : font0 en 700 (ses É Ê Ë È reçoivent l'accent), font1 en 400, J tassé sur la ligne de base. Le crochet du j de Jost est plus court que celui du jeu : un blanc avant le j (« Ob jets »). Lettres blanches seules : ombre et contour dessinés par Zohar, derrière les lettres depuis la 0.4.2 (la 1.0 les peignait dans la planche, la 0.4.1 dessinant l'ombre des dialogues par-dessus). `font_margin = 2` : les lettres occupent aussi les colonnes de l'ombre de l'original.
- x2 et x3 : même planche 00, police Jost ; indices décrits dans `polices_hd.py`. Les cases d'accents de nos mods x2 (`text/glyphs`, même ordre que `LETTERS`) y sont dessinées : **si `LETTERS` change, relancer `polices_hd.py`**.
- x3 : planche de 640 x 768 (×4) comme `zmod extract` ; depuis la 0.4.2 le jeu ajoute lui-même le pixel de marge de chaque case (la 0.4.1 voulait 704 x 832, la 1.0 l'ajoutait). Un refus du jeu ne se voit que dans son journal (`is refused`).
- Résolution interne pour les voir : `--resolution 1440p`.

### x3 : construire le mod

```sh
python tools/x3_importe.py [--force]   # textes de Noug -> traductions/x3-fr ; --force écrase tout
python tools/x3_complete.py [fichier]  # tools/x3_trad/*.txt -> traductions/x3-fr (ce que Noug a laissé en anglais)
python tools/x3_mondes.py              # noms des mondes du puzzle -> files/mg1/com/Stage/World.Dat
python tools/x3_base.py [dump]         # tools/x3_trad/base-*.txt -> DBC.csv et DBC2.csv ; dump : work/x3-base.txt (anglais à traduire)
python tools/x3_index.py              # DBC2.csv -> files/mnu/us/DBC2.bin, index reclassé en français (après glossaire_applique.py)
python tools/x3_images.py [montre]     # images redessinées -> traductions/x3-fr/textures ; montre : work/x3-images.png
python tools/x3_construit.py           # traductions/x3-fr -> mods/x3-fr, puis zmod check
python tools/iso_fichiers.py <iso> <dossier> <motif>...   # copie brute de fichiers du disque
```

- L'exécutable est identique à l'original : les textes du programme restent en anglais. Base de données (`DBC`, `DBC2`), narrations, puzzle, `njDataText`, `MVtext` ne sont pas traduits non plus, ni la plupart des noms de techniques et d'ennemis.
- Noug n'a touché ni à la police, ni aux images, ni aux vidéos (ses `.sfd`, `.chr`, `.jpg` ne diffèrent que par le dernier octet de remplissage). Ses accents sont des octets cp1252, que la police d'origine dessine.
- Scripts `.sb` : le bloc de textes agrandi décale les sections suivantes, `zmod` n'en extrait qu'une partie. `x3_importe.py` lit directement leur table de chaînes (mot à 0x10) : l'id `<lieu>:<n>` est le numéro de la chaîne. Symboles (Σ, chiffres pleine chasse) : paires EUC `a1`-`a3`, `a6`, `ad`.
- `bat/us/batdat.bin` : l'offset de la section 10 vaut `0x10001948` au lieu de `0x11948`, et la taille du fichier (mot à 4) n'est pas à jour. Corrigé sur une copie, extraite par un mod temporaire (`zmod extract --with-mods`). Dans ces tables, `zmod` refuse `é` : les accents restent en `{e9}`.
- `mnu/us/njDBcommon.bin` : taille de l'en-tête non mise à jour, lu directement aussi.
- Images (`x3_images.py`, Pillow et numpy) : sources extraites par `bin/zmod extract --game x3 --data-dir work/en/x3 extract/en/x3img "ef/**" "mnu/**" "mg1/**"`, et copies brutes `work/brut/x3-en/` (`ef/*/us`, `mnu/us`). Le script fabrique les lettres à partir des images anglaises (cœurs d'encre), complète les manquantes avec MS Gothic ou des polices Windows, et réécrit toutes les vues d'une même base (plusieurs palettes sur les mêmes pixels).
  - Noms de lieux : titres à empattements (`ef/esd/us/ce*.esd`, membres des `ef/map`) et sous-zones en gothique (256x64, avec la phrase « Appuyez sur ● pour entrer dans la zone. » en vue 04). Noms de Noug (`menutext.csv`) ; ceux identiques en français ne sont pas touchés.
  - Planches 8 bits (`mnu/us/titleobj.xtx`, `window0-2.xtx`, `cfdef.esp`) : l'indice de chaque pixel se retrouve d'après ses couleurs dans toutes les vues. Menu titre : NOUVEAU JEU (« NOUVELLE PARTIE » ne tient pas), CONTINUER, DONNÉES, DISQUE 1/2. Fenêtres : ATTAQUANT, RÉSERVE, INFO ENNEMI, COMMANDE ; `cfdef` : ATTENTION!, BLOQUÉ.
  - Noms des membres de `ef/map` : `efXXXX.esp#n`, comme `zmod extract`. Avant la 0.4.0, le jeu voulait `efXXXX.esp@<décalage>` : contournement retiré.
  - `BOOST` devient `TURBO` (vocabulaire de x2) : version blanche espacée du combat et version rouge encadrée.
  - Fin de partie : `mnu/us/gameov1.jpg`, JPEG plein écran sans forme éditable, réécrit entier dans `files/` (`fin_de_partie`) : ligne anglaise effacée par interpolation verticale, « FIN DE PARTIE » en Times gras espacé à ombre portée, mêmes tables de quantification que l'original.
  - Restent en anglais : `DATABASE UPDATE` (effet `ef/esd/ce100/ce100_047.esd` : une image de `cfdef.esp` par lettre, D A T B S E U P, réutilisée à chaque occurrence ; changer le texte demanderait de décoder l'effet, écarté par l'utilisateur), `PLAYER`/`ENEMY`, `ACT`, `STOCK` (x2 dit aussi Stock), `LOCATION`, les illustrations de la base (`jpg/us`, logos et titres) et les captures des tutoriels, les logos.
- `x3_complete.py`, `x3_mondes.py` et `x3_base.py` sont à relancer après `x3_importe.py --force`. Format de `x3_trad/*.txt` décrit dans le script : `@ table` (motif accepté), `#id = texte` (prioritaire sur Noug), `Anglais = Français` (lignes non traduites seulement) ; `@ tables` : dictionnaire de phrases et règles `~regex` pour les descriptions des tables de données.
- Les entrées de menu bordées d'espaces sont recentrées seules sur la largeur de l'original.
- Puzzle : sprites limités en largeur (« PRESS » : 5 lettres, d'où « APPUI ») ; dans les sprites à chiffres (`...WORLD 0-00`), garder la longueur et la place des chiffres. Noms des mondes : cases de 32 octets de `World.Dat`, sans forme éditable.
- Base de données : `x3_base.py` replie seul les textes (`\n` force un retour, `\n\n` un paragraphe) et signale « trop large ». Les largeurs viennent de `font1.bin` (`tools/x3_largeur.py`) ; la chasse de l'espace est inconnue, d'où deux limites (espace de 21 ou de 8 px) prises sur l'anglais : titres d'entrée sur une ligne (343/304 px), titres de catégorie (150/130), résumés sur 7 lignes (249/202), textes (683/543). Les balises `<mot>` ne font que surligner : leur texte se traduit librement. Une même entrée est écrite dans `DBC` et `DBC2` d'après son anglais.
- `DBC2` (ordre alphabétique) : `x3_index.py` reclasse les fiches sous la lettre de leur nom français, sans tenir compte des accents ni de la ponctuation ; les noms commençant par un chiffre vont dans « Chiffres ». Histoire et Tutoriel restent à la fin. Il lit l'original dans `work/brut/x3-en/mnu/us/DBC2.bin` (`iso_fichiers.py`, disque 1). Le fichier produit remplace `DBC2.csv` dans le mod, ce que fait `x3_construit.py`. Format : un bloc par lettre, fiches de 50 mots séparées par 8 octets `0x90` (la dernière n'en a pas), puis les textes. Le mot 1 est le numéro de fiche (déblocage, liens) : une fiche peut changer de bloc.
- Titres de catégorie : les mêmes que les en-têtes de fiche de Noug (`njDBcommon`), sauf « Rumeurs » (« Bulletin municipal » ne tient pas).
- Vocabulaire : celui de x2 d'abord (glossaire), puis celui de Noug (`T.C. 4667`, Ariadne, Omega, Code Arbiter, Adresse/Fichier fragmentaire, rupture, PV/PE/LR). Turbo pour Boost. Noms d'éthers, statuts, compétences, objets et armures : `tools/x3_trad/noms.txt` (Médic P/M/G, Medkit P/M/G, Réduction Force..., Brume, Entrave, Verrou, Malédiction) ; les armes gardent leurs noms de modèle.
- Vidéo sous-titrée : `scene=7015` (`s000600`, sous-titres dès l'image 600) ; les lieux `7000`-`7085` lancent chacun une vidéo (nom dans leur `.sb`). La visionneuse de développement (`test=2`) plante.
- Écran de fin de partie : `scene=1820 battle=17` (sans `pilot=1`, qui reste bloqué sur le choix de la cible), `--debug-action "@900 x3.battle_lose"`, puis Rond (`pad:east`, appui et relâche) toutes les 60 images pour valider la commande : l'écran vient vers l'image 1300.
- Écran titre : sans `scene=`, vers l'image 750. Combat : `scene=1820 battle=17` (les autres lieux n'ont pas de carte de combat ou pas la même ; `x3.battle` le dit).
- Voir un dialogue : `scene=1010`, flèche haut tenue (première barrière, explications de Shion). Puzzle : `minigame=1`, Entrée à l'image 900 puis `X`. Base de données : `scene=1010` avec `--debug-action "@300 x3.story value=508"` (sans avancement, l'index est vide), `V` à l'image 500, six fois Bas, `X` (puis Bas et `X` pour l'ordre alphabétique).

### x2 : ISO européenne, un mod par langue

```sh
python tools/x2_extrait.py           # textes NTSC-U et européens (en, fr, de) vers extract/
python tools/x2_importe.py --force   # vers traductions/x2-fr et x2-de ; écrase les CSV
python tools/x2_images.py            # images portant du texte, vers traductions/x2-*/files/
python tools/x2_construit.py         # traductions/x2-* -> mods/x2-*, puis zmod check
```

- `x2_importe.py` réécrit les CSV : corriger une ligne isolée dans `tools/x2_retouches.json`, un texte du programme dans `tools/x2_programme.json` (traduits par nous, absents du disque).
- Appariement par l'anglais européen (environ 230 lignes diffèrent de la version NTSC-U), et par l'horaire pour les sous-titres.
- **Accents** : l'encodeur de Zohar 0.3.0 les écrit dans la rangée `a5`, que le jeu ne lit pas ; en octet simple, les routines de menu avalent la lettre suivante. `x2_construit.py` les place sur `a4 a6` et suivants, dessinés par `text/glyphs/font0.txt` et `font1.txt` (même ordre que `LETTERS`). Dans `traductions/`, écrire les vraies lettres.
- La police NTSC-U dessine `À` à la place de `à` : corrigé par le même glyphe.
- Les titres et libellés en capitales sont dessinés par des bandes d'images sans accents (`tools/x2_bandes.py`) : le script retire les accents de ces lignes.
- Tableaux de taille fixe : `zmod check` accepte de les remplir jusqu'au dernier octet, mais le zéro final manque alors. `x2_construit.py` signale les textes trop longs d'un octet.
- Les images de `<dossier>/<langue>/` du disque européen remplacent telles quelles celles de `<dossier>/` ; les résumés illustrés vont dans `yajima/synopsis/`.
- Fenêtres d'aide des premiers combats (`text/battles/E2_KML03.csv` et `E2_KML04.csv`, contexte `library entry`, anglais coupé par `\n`) : le jeu ne les replie pas, et les coupures européennes débordent de la fenêtre NTSC-U (issue 26 de Zohar). `x2_construit.py` replie les paragraphes trop larges à 443 unités (`AIDE_LARGEUR`, la plus longue ligne anglaise) avec `tools/x2_largeur.py` : même calcul que `xgl_font.c` (ASCII via `x2_asciiEucTable`, bornes de `font1.us` lues dans `work/x2-font1-largeurs.bin` par `x2_largeur.py extrait`, espace 5, icône `&NN` 31, calés sur une capture en jeu). Fin de ligne suivie d'une espace = coupure souple ; une ligne qui commence par `$`, `&` ou `*`, ou qui a des colonnes alignées, garde sa place. Les lignes de liste à icône trop longues sont reformulées dans `x2_retouches.json`. Aperçu avant/après : `python tools/x2_apercu_aide.py` (police du jeu, limite en rouge). Tutoriel non déclenché en automatique (combat scénarisé du lieu `1030`, le personnage ne bouge pas avec `axis:`) : à voir en jeu.
- Restent en anglais : `HP`, `EP`, `Next Lv` des fiches (images, aussi sur le disque européen), 14 sous-titres européens sans emplacement.
- Les mods de langue modifient les mêmes lignes : n'en activer qu'un à la fois.
- Voir un menu : `scene=2170`, touche `V` (ou `pad:north`) à l'image 300, puis `X` valide et `Z` annule (`--debug-action "@300 input.event source=key:V"`, puis la même à 306 avec `down=0`). À l'image 550, la touche n'ouvre plus rien. Le joueur a la main dès l'image 66 : `--game-arg end=1 --report r.json` le dit pour n'importe quel lieu (`end.reason` = `control`). Combat : `scene=6313`, `battle=6309,pilot=1`. Vidéo : `--debug-action "@600 x2.movie name=s030500"`.

### Fusionner les textes traduits

Extraire la version traduite à part, puis **fusionner par `id`** dans les tables anglaises : `original` = anglais, `text` = traduction.

- Ne pas lancer `zmod diff` directement sur l'extraction française : il garde les lignes où `text` diffère de `original`, et les deux y sont déjà traduits. Le mod serait vide.
- Contrôler l'alignement des `id` (nombre de lignes, balises, `%d`/`%s`, échantillon lu) avant de fusionner : rien ne garantit que les deux versions numérotent pareil.
- **Textes du programme** (`menus.csv`, et pour x1 `battle.csv`, `title-and-terminal.csv`, mini-jeux ; `title.csv` pour x2 ; `puzzle.csv` pour x3) : ils viennent des tables anglaises de Zohar, pas du disque. Extraits d'une version française, ils restent en anglais. La traduction est à chercher dans l'exécutable du disque (`SLxx_xxx.xx`) et ses overlays, en comparant avec l'exécutable NTSC-U d'origine.
- Une traduction amateur a pu redessiner la police et détourner des codes de caractères : des caractères absurdes dans l'extraction indiquent une table de correspondance à établir.

### Archives

```sh
python tools/archives.py [mod...]   # mods/<mod>.zpk et dist/<mod>-<version>.zip
python tools/releases.py [--essai|--publie|--brouillon] [--remplace] [mod...]   # une Release GitHub par mod
```

- Un `.zpk` ne garde que les dossiers d'un mod (`textures`, `text`, `files`...) : `zmod pack` écarte un lisez-moi, à la racine comme dans un sous-dossier, et `zmod check` le refuse. Les lisez-moi vont donc dans le `.zip` : `LISEZ-MOI.txt` (le nôtre, `traductions/lisez-moi/<mod>.txt`) (`LIESMICH.txt` pour x2-de, rédigé en allemand) et, pour x1 et x3, celui de Noug, copié de `patches/` sans changement (souhait de l'utilisateur, par respect). Captures d'écran prises avec le `.zpk` : `traductions/captures/<mod>/*.png`, rangées dans `captures/` du `.zip`.
- Crédits dans `mod.toml` (`author`, 127 octets au plus) : x1 : Noug, programmation Bahabulle et RyleFury (d'après son lisez-moi) ; x3 : Noug. Changer `version` à chaque diffusion.
- Releases (`releases.py`) : une par mod, mise à jour à chaque version pour que les liens donnés sur les forums ne changent pas (souhait de l'utilisateur) : étiquette `<mod>` sans version, déplacée sur le dernier commit, archive jointe sous le nom fixe `<mod>.zip` (`releases/tag/<mod>`, `releases/download/<mod>/<mod>.zip`). Titre `name` + version, notes = lisez-moi mis en Markdown, aucune marquée « Latest ». Une nouvelle Release reste en brouillon sauf `--publie` ; `--brouillon` en retire une du public. Une archive est renvoyée si sa taille change (`--remplace` : toujours). Jeton : `GITHUB_TOKEN` (fine-grained, Contents en écriture) : celui de Git ne marche pas, GitHub Desktop garde le sien. Le commit courant doit être poussé. GitHub efface l'étiquette d'un brouillon mis à jour sans `tag_name` (le script la renvoie toujours), et repasse en brouillon, avec retard, une Release dont l'étiquette a été supprimée, même recréée aussitôt : le script déplace l'étiquette (`PATCH git/refs/tags/<mod>`, `force`), sans jamais la supprimer. Vérifier ensuite les liens sans jeton (`curl`).
- Publiées le 22/12/2026 (choix de l'utilisateur) : x2-fr 0.2, x2-de 0.2 et les trois polices HD ; x1-fr et x3-fr en brouillon tant que Noug n'a pas répondu. La visibilité suit celle du dépôt, encore privé ce jour-là.

### Coquilles

```sh
python tools/coquilles.py [x1|x2|x3]       # mots suspects -> work/coquilles.txt (pip install pyspellchecker)
python tools/coquilles_corrige.py [--essai] # tools/coquilles_liste.txt -> traductions/ et tools/x*_trad/
```

- `coquilles.py` signale les mots rares, hors dictionnaire et absents de l'anglais, proches d'un mot connu : beaucoup de faux positifs (argot, noms, abréviations), à trier à la main.
- La liste corrige des mots entiers par jeu. À relancer après toute réimportation (`x1_importe`, `x2_importe --force`, `x3_importe --force` et compléments), puis `x3_index.py` pour x3, avant les `*_construit.py`.
- Non corrigé, par choix : capitales sans accent (systématique dans x2), graphies de 1990 (apparait, protègerai, évènement), polices sans accents de x1 (combat, sauvegarde).

## Format des textes

CSV UTF-8, virgule, RFC 4180 (CRLF), en-tête `id,context,original,text`. Lire et écrire avec le module `csv` de Python (`encoding="utf-8-sig"` en lecture, `newline=""`), jamais par découpage de lignes : des cellules contiennent des retours à la ligne.

Les noms et descriptions d'objets, techniques, etc. ne sont pas tous dans `text/` :

| Jeu | Textes situés dans `tables/` |
| --- | --- |
| x1 | Courriels et pages du terminal, lieux de sauvegarde, adresses de segments, objets d'événement (les noms d'objets, techniques et ennemis sont dans `text/battle.csv` et `text/menus.csv`) |
| x2 | Noms et descriptions : objets, accessoires, éthers, compétences, techniques, ennemis, messages de combat |
| x3 | Noms et aides : unités, commandes, objets, équipement, statuts |

Les colonnes entre crochets (`[name]`) sont informatives et ignorées.

### À conserver tels quels

- `{0c 80 80 80}`, `{01}`, `{0d 02}`... : codes de police. `{{` et `}}` : vraies accolades. `{jis}` en tête.
- `%d`, `%s` : mêmes éléments, même ordre.
- x1 : `/[label(Nom)]`, `/[waitkey(64)]`, `/[clear()]`, `/[close()]`, `/[color(...)]`.
- x2 : `[Nom]` en tête (locuteur), `$zoom13;`, `$col7AF9FB;`, `\n` littéral dans les cinématiques et sous-titres.
- x3 : `[Nom]`, `\n`, `<f>`, `<wN>`, `<lN>`, `<colBBGGRR>`, `<L1>`...

### Pièges

- x1 et x2 replient seuls les dialogues. x3 non : couper avec `\n`, et si le nombre de lignes change, ajuster `<lN>`.
- x3 : un mot-clé `<kMot>` dans une bulle doit rester identique à sa ligne `extalk.KeyWait` du même lieu. Les textes du puzzle dessinés en sprites n'acceptent ni accents ni minuscules distinctes. Un indice de niveau garde un `N` initial si et seulement si l'original en a un. Traduire `DBC.csv` **et** `DBC2.csv` de la même façon.
- Certains textes de menu ont une taille fixe ; `zmod check` donne la limite.
- x1 : dans `tables/terminal/mails.csv`, garder les préfixes `Subject: ` et `Sender: `, dont le jeu retire les premiers octets.

### Caractères

Les lettres accentuées passent dans les trois jeux. x1 a aussi `œ` et `Œ`. x2 a `œ`, `« »`, `’` et `…`. x3 aussi (vu en jeu), avec les capitales accentuées, mais pas d'espace insécable. Une lettre absente s'ajoute par un glyphe dans `text/glyphs/*.txt` (x1 : emplacements libres `ae` à `bf`, écrits `{#b0}`), sauf dans la police des commandes de combat de x1.

Pour les autres langues de x2, contrôler leurs signes propres (`¿`, `¡`, `ß`...) avec `zmod check`.

Typographie : `zmod check` accepte ou refuse un caractère, il ne juge pas le rendu. Vérifier en jeu les espaces insécables avant `: ; ! ?`.

## Conventions de traduction

Glossaire `traductions/glossaire.csv`, commun aux trois épisodes et prioritaire sur les choix locaux. Colonnes : `anglais`, `catégorie`, `x1`, `x2`, `x3` (traductions trouvées, avec leur nombre quand il y en a plusieurs), `retenu`, `statut` (`commun`, `divergent`, `variantes`), `note`.

```sh
python tools/glossaire.py            # relit traductions/ et extract/en/ ; garde les choix faits à la main
python tools/glossaire_applique.py   # remplit retenu, applique aux mods x1 et x3 et à nos sources
```

Ordre complet après une réimportation : `x*_importe`, `x*_complete` (et pour x1 `x1_scenes`, `x1_tables`), `coquilles_corrige`, `glossaire_applique`, puis `x3_base` et `x1_pages` (ils replient les textes), de nouveau `glossaire_applique`, puis `x3_index`, `x3_images`, `x1_images` et les `*_construit`.

- Sources : noms des tables (appariés par `id` avec `extract/en/<jeu>/tables`), textes courts des menus, locuteurs `[Nom]`, termes en capitales des dialogues. Liste des écarts : `work/glossaire-divergences.txt`.
- Les termes de dialogue sont appariés par statistique : leur traduction proposée est à vérifier, pas à reprendre telle quelle.
- Règles décidées par l'utilisateur : la traduction de x2 l'emporte ; à défaut, la traduction française la plus fréquente. S'appliquent aux noms (objets, techniques, éthers, ennemis, statuts, lieux, personnages, titres de la base), pas aux libellés d'interface (menus, options), dont la forme dépend de la place.
- `glossaire_applique.py` remplace les noms entiers (appariés par l'anglais) et, dans tous les textes, les anciennes formes ; une ancienne forme d'un seul mot n'est remplacée que si ce n'est pas un mot français. Les variantes d'un même épisode (article, numéro) ne sont harmonisées que dans les noms, pas dans les phrases.
- Exceptions (`EXCEPTIONS` du script) : Maillot de bain (x2 : Tenue de plongée), Soldat U-TIC A/B (x2 : U-TIC Soldat), Récupération pour Refresh (comme Refresh L/H de x2), Garde pour Guard (x2 : Parade, mais Garde partout ailleurs), Coup de pied puissant. Un choix fait à la main dans le CSV : `retenu` rempli et `note` qui commence par « choix ».
- x1 : les noms des sections « sans accents » de `tools/x1_trad/battle.txt` (commandes, ennemis, états) perdent leurs accents.

## Environnement

Windows 11, Python 3.11. Ni Node, ni gcc, ni `gh`. Utiliser la release Windows de Zohar plutôt que de compiler.

## Documentation de référence

Dans `vendor/project-zohar/docs/` (ou sur GitHub) :

- Modding : `modding/README.md`, `modding/text.md`, `modding/tables.md`, `modding/zmod.md`, `modding/troubleshooting.md`
- Détail du format : `base/text-forms.md`, `base/mods.md`
- Par jeu : `x1/translations.md`, `x1/data-tables.md`, `x2/text.md`, `x2/tables.md`, `x3/text.md`, `x3/tables.md`
- Exemple complet : `tests/data/x1_translation_sample/` (dépôt, hors `docs/`)

Ce fichier a été rédigé d'après la version 0.3.0 (commit `24faf3f`, 17/12/2026), revu pour la 0.3.1 (18/12/2026 : rendu, menus cliquables, export glTF, option `font_shadow` de `mod.toml` pour couper l'ombre et le contour des polices ; rien sur les accents de x2 ni sur les noms `@` de x3), puis pour la 0.4.1 (21/12/2026, commit `edad942e` : `.cap` contrôlés, `caption_background`, `font_margin`, noms `#n` de x3, menu de triche F1), et pour la 0.4.2 (22/12/2026, commit `b9614546` : ombre des polices HD de x1 derrière les lettres, marges des cases de la police de x3 ajoutées par le jeu). Le projet évolue vite : en cas d'écart, la doc du dépôt fait foi.

## À vérifier

Vérifié en pratique : les flux de x1, x2 et l'import de x3.

- Images contenant du texte anglais à redessiner dans x1 ; dans x3, ce qui reste (voir « Images »).
