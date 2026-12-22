"""Petites tables de x1 laissées en anglais par Noug : plug-ins, adresses de segments, lieux de
sauvegarde, derniers objets d'événement. Les traductions sont ci-dessous ; les fichiers de
traductions/x1-fr/tables/ correspondants sont réécrits (event-items.csv est complété).

Usage : python tools/x1_tables.py
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN, FR = ROOT / "extract/en/x1/tables", ROOT / "traductions/x1-fr/tables"

PLUGINS = [
    ("Plug-in Courriel", "Client donnant accès aux fonctions de courriel.\nFabriqué par Vector Com., Inc."),
    ("Plug-in Base de données", "Client donnant accès aux bases de données.\nFabriqué par Omega Byte Store, Inc."),
    ("Sprinkle", "Client de calcul multi-array.\nFabriqué par Magnelli Systems, Inc."),
    ("EVS (Simulateur Environn.)", "Client du Simulateur Environnemental.\nFabriqué par Vector Industries, Inc."),
    ("Clé de décodage", "Plug-in de décodage des messages.\nFabriqué par Vector Com., Inc."),
    ("Renfort Clé de décodage", "Module renforçant la Clé de décodage.\nFabriqué par Vector N.S.S., Inc."),
]

DESCRIPTIONS = """Pièce de rebut qui a l'air utile.
Pièce de rebut évoquant un dragon.
Pièce de rebut, sans doute d'un ensemble.
+10 % de chances d'objet rare
Double Technique □○○, △○○ possible
Empêche les "Coups critiques"
Pièce de rebut aux multiples usages.
Pièce de rebut, sans doute d'un ensemble.
Pièce de rebut aux multiples usages.
Boost +1 au début du combat
Dégâts de type I réduits de 20 %
"Confusion" contre types B et G
Taux de contre +10 %
Vitesse +25 %
Consommation d'EP 1/2
Attaque physique +50 %
Arme légendaire, la meilleure de toutes
Dégâts de type L réduits de 20 %
Attaque aérienne. À invoquer au combat.
Attaque à la lame. À invoquer au combat.
Pièce d'assemblage. Non invocable.
Char ultra-lourd. À invoquer au combat.
Robot géant indestructible. À invoquer.""".split("\n")

ITEMS = """Tête de Robot
Corps de Robot
Jambe dr. Robot
Anneau de voleur
Double Buster
Plaque trauma
Bras dr. Robot
Jambe g. Robot
Bras g. Robot
Pack Boost
Manteau・Glace
Sceptre marteau W
Cœur de samouraï
Bottes de vitesse
Anneau d'ange
Stimulant DX
BLOOD9
Manteau・Foudre
Seraphim Bird
Throni Blade
Kelbim Dragon
Dominion Tank
Erde Kaiser""".split("\n")

PLACES = """Fondation|Toit de l'hôtel
Colonie|Sous-sol de la casse
Fondation|Blanchisserie, RdC
Pleroma|Chemin du sanctuaire 2F
Encephalon|Sortie du métro du parc
Proto Merkabah|Salle de contrôle
Woglinde|Face au Sgt Swaine
Elsa|Couloir B2F
Vaisseau-Cathédrale|Laboratoire 3F
Simulateur de KOS-MOS|Dans le bâtiment 1F
Cuirassé de l'U-TIC|Salle des soldats
Chanson de Nephilim|Deuxième tour 3F
Vaisseau-Cathédrale|Réserve du magasin 1F
Elsa|Pont de la catapulte
Encephalon|Guichet du métro
Woglinde|Couloir des transmissions
Proto Merkabah|Laboratoire 43F
Woglinde|Couloir de Shion""".split("\n")

# Écran de sauvegarde : petites capitales sans accents.
AREAS = {"Nephilim": "Nephilim", "Dock Colony": "Colonie", "U-TIC BS": "U-TIC", "Episode 1": "Episode 1"}
SAVES = {
    "Lab": "Labo", "ShionRm.": "Ch. Shion", "CrewQtr": "Equipage", "ComCtr": "Commandes", "Simulator": "Simulateur",
    "U.M.N. port": "Port U.M.N.", "Lab #1": "Labo 1", "Dock": "Dock", "Cell": "Cellule", "CmdCtr": "Commandes",
    "Port": "Port", "Core": "Noyau", "Mall": "Galerie", "Tower": "Tour", "Casino": "Casino", "Hangar": "Hangar",
    "Tower 2": "Tour 2", "Miltia City": "Miltia", "Church": "Eglise", "Miltia Park": "Parc Miltia", "Forest": "Foret",
    "Elevator": "Ascenseur", "Control Rm.": "Controle", "Shop": "Magasin", "Escape": "Evasion", "Rescue": "Secours",
    "Respite": "Repit", "End": "Fin", "Subway": "Metro",
}

EVENT_ITEMS = {str(n): ("Clé de Forage", "Clé donnant accès aux lots rares.") for n in range(65, 70)}
EVENT_ITEMS["70"] = ("Equip Item", "Données factices.")


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, fields, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)


def main():
    write(FR / "terminal/plugins.csv", ["id", "name", "description"],
          [{"id": i, "name": n, "description": d} for i, (n, d) in enumerate(PLUGINS)])

    texts = {f"{group}:{i}": t.replace("|", "\n")
             for group, lines in (("description", DESCRIPTIONS), ("item", ITEMS), ("place", PLACES))
             for i, t in enumerate(lines, 1)}
    missing = {r["id"] for r in read(EN / "menus/segment-texts.csv")} ^ texts.keys()
    if missing:
        sys.exit(f"segments : {missing}")
    write(FR / "menus/segment-texts.csv", ["id", "text"], [{"id": i, "text": t} for i, t in texts.items()])

    write(FR / "menus/save-places.csv", ["id", "area", "place"],
          [{"id": r["id"], "area": AREAS.get(r["area"], r["area"]), "place": SAVES[r["place"]]}
           for r in read(EN / "menus/save-places.csv") if r["place"]])

    path = FR / "field/event-items.csv"
    rows = {r["id"]: r for r in read(path)}
    for i, (name, description) in EVENT_ITEMS.items():
        rows[i] = {"id": i, "name": name, "description": description}
    write(path, ["id", "name", "description"], sorted(rows.values(), key=lambda r: int(r["id"])))


if __name__ == "__main__":
    main()
