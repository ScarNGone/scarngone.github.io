# Mettre à jour l'agenda Clave Salsa

L'app lit `clave-salsa/data/events.json` et `meta.json`. GitHub Pages publie la branche `master` : tout ce qui y arrive est en ligne.

## Déroulé du lundi

1. Partir de `master` à jour. Si `meta.json` porte déjà la date du jour, quelqu'un est passé : ne pas refaire le travail.
2. `python3 outils/clave-salsa/agenda.py avance` retire les dates passées et avance les soirées régulières.
3. Lire les sources ci-dessous. Commencer par les listes, puis ouvrir les fiches des nouveautés.
4. Écrire un lot JSON hors du dépôt (`ajouts`, `modifs`, `retraits`), puis `agenda.py fusionne LOT.json`.
5. `agenda.py controle` : zéro erreur, et chaque ligne « À vérifier » examinée.
6. Ouvrir l'app en local et regarder l'agenda, la carte et une fiche dans les deux régions.
7. Commit : `Mise à jour de l'agenda : N événements au JJ/MM/AAAA`.

## Sources

- AIRDancia, par ville : `https://airdancia.com/sociales/VILLE/` avec lyon, grenoble, annecy, valence, chambery, saint-etienne, clermont-ferrand, bourg-en-bresse, privas, aurillac, moulins, genevois, paris, ile-de-france.
- La Liste Salsa d'Olivier, par département : `https://salsa.faurax.fr/index.php/dpt/NN` avec 01, 07, 26, 38, 42, 63, 69, 73, 74, 75, 77, 78, 91, 92, 93, 94, 95.
- Salsavida : `https://www.salsavida.com/fr/guides/france/VILLE/`.
- Sites des lieux : L'Annex (`/event-list`), Cabana Café (`/agenda/`), Le Lydo (`/evenements/`), Salsa Grenoble, RACA Danse, Balajo, Café Oz, Salsa Paris Night.

L'outil de lecture de pages est limité à 100 pages par heure et AIRDancia à quelques pages à la fois. Il peut rendre une copie ancienne : regarder la date de la copie.

## Règles

- Ne rien inventer. Un prix, une heure ou un lieu absent reste vide ou « Non communiqué ».
- `confidence: "moyenne"` affiche « À confirmer » : source ancienne, contradictoire ou incomplète.
- Une source qui répète une soirée chaque semaine ne prouve pas qu'elle a lieu un jour férié. Pour ces jours, exclure la date avec `exdates` sauf annonce propre à cette date. Exclure aussi la date quand un événement spécial la remplace.
- Une régulière absente d'une source n'est pas supprimée pour autant : la retirer seulement si une source ou Cyril dit qu'elle s'arrête.
- Ne pas toucher aux champs cités dans `locked_fields`.
- Ne pas remettre les mercredis du Barãgones : plus de soirées, vérifié sur place en novembre 2026.
- Écarter les cours réguliers, les autres danses et les soirées complètes.
- Descriptions d'une ou deux phrases, écrites avec nos mots.
- `weekday` : 0 = dimanche. `nth` : rang dans le mois, -1 = dernier.
