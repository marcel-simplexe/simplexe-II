# Simplexe II · Marcel Simplexe

Simplexe II est un logiciel. Un flot d'entiers monte de nombre premier en nombre premier. Chaque premier devient une
note de vielle et se pose dans un triangle tracé au procédé simplexe, déformé par la gravitation d'un solide de Platon.
Les modifications de Wikipédia en français font sauter le flot, le vent solaire et l'indice Kp règlent le tempo, le
mode et le chien de la vielle. L'horloge du logiciel avance de 25 heures par heure réelle. Quand la machine qui le
calcule peine durablement à suivre la musique, le flot bascule dans les négatifs et remonte vers zéro.

## Qui calcule, qui restitue

L'histoire de Simplexe II est unique, commune à tous les visiteurs et indépendante de son observation. Elle est écrite
sur GitHub, comme celle de Simplexe I ; la page ne fait que la restituer.

- **La collecte** (`outils/collecter.py`, celle de Simplexe I) dépose chaque heure dans `donnees/` le fichier de l'heure
  UTC achevée : le vent mesuré en L1 (NOAA), daté de son arrivée sur Terre, le Kp, les modifications d'articles de
  fr.wikipedia. Elle rattrape jusqu'à 72 heures manquées. Seule la collecte appelle des services extérieurs.
- **Le moteur** (`outils/moteur.py`) fait monter le flot sur la machine de GitHub, avec ces données, et mesure le temps
  réel de chaque calcul de premier. C'est lui qui décide des sauts, de la rétroaction, des bascules et des retours par
  zéro. Il écrit dans `flot/` les notes de chaque heure jouée, l'histoire (`flot/histoire.json` : échantillons, toutes
  les bascules avec leur taille et leur angle, tous les retours) et son état de reprise (`flot/moteur.json`, dont la
  fenêtre des 24 dernières notes). Une heure calculée et publiée n'est jamais recalculée.
- **Le justificatif de chaque bascule** (`justificatifs/AAAA-MM-JJ/HH.json`) est saisi par le moteur au moment de la
  décision, avant que la fenêtre soit vidée et hors du temps mesuré : les 24 couples (calcul, écoute) en secondes, sans
  arrondi, leurs sommes, la part de la machine, le seuil, le rapport, les versions du moteur, de `premiers.py`, de
  Python, de gmpy2 et de GMP, l'architecture, le système, le processeur, le nombre de processeurs accessibles, le commit
  exécuté et le lancement de GitHub Actions. Rien de personnel ni de secret. N'importe qui peut refaire la comparaison à
  partir de ces seules valeurs. La page ne lit pas ce dossier.
- **L'enregistreur** (`outils/enregistrer.py`) ajoute à la branche `archive` une ligne par heure jouée achevée, tirée du
  flot publié, avec le justificatif complet de chaque bascule de l'heure. C'est la trace durable lue par le journal.
- **La page** (`index.html`) lit `donnees/` et `flot/` dans le dépôt, rien d'autre, et joue les notes à leur instant.
  Elle ne calcule aucun premier ; ce qu'elle montre et fait entendre ne dépend que de l'instant et des fichiers du dépôt,
  ni de la durée de la visite, ni de l'appareil, ni du son. Elle ne recueille rien sur ses visiteurs. Elle ne pose une
  note que si l'histoire lue (bascules, retours) couvre son instant : si `flot/histoire.json` est absent, non conforme,
  d'une autre origine ou s'arrête avant le présent, elle reste au repos ou s'en tient au dernier état certain, garde
  en mémoire la dernière histoire valide, la redemande chaque minute et reprend d'elle-même. Elle ne montre que l'image,
  le nom presque effacé et « doc » ; un toucher sur l'image (ou la barre d'espace) donne ou retire le son. Aucun texte
  d'état ne s'affiche, et l'onglet porte le seul nom « Simplexe II ».

## Quarante-huit heures de retard

Comme Simplexe I, la page joue le ciel et l'encyclopédie avec quarante-huit heures de retard : à 14 h 07, le vent et
les modifications de 14 h 07 avant-hier. L'heure jouée P lit donc les données de P − 48 h, et le moteur la calcule dès
qu'elles sont là, environ 47 heures avant qu'elle soit jouée. Cette marge absorbe les retards des tâches de GitHub, de la
collecte, du calcul et de la publication. Si une heure manque, la page prend la même heure du jour le plus récent
présent (la règle de Simplexe I) ; si, exceptionnellement, une heure jouée n'est pas publiée à temps, la dernière note
tient, sans aucune dérive de remplacement, jusqu'à sa publication ; l'archive consigne l'incident (`en_retard`).

## La part de la machine

La machine de GitHub ne consacre au flot qu'un tiers de son temps (`PART_MACHINE = 1/3` dans `moteur.py`). Sur les 24
dernières notes, quand le calcul cumulé dépasse le tiers de la durée cumulée des notes, le flot bascule dans les
négatifs ; il remonte alors vers zéro d'un chiffre par heure et repart d'un million. D'après l'essai du seuil, la
bascule est attendue vers 1 100 chiffres, pour un cycle d'environ trois mois. Une heure jouée ne coûte jamais plus de
25 minutes de calcul (`BUDGET_HEURE_S`) ; au-delà, la note tient jusqu'à la fin de l'heure.

## L'origine

La date `ORIGINE`, en tête du premier bloc de script de `index.html`, est le moment où le flot part ; le moteur la lit
au même endroit :

```
const ORIGINE = Date.parse("2026-12-21T11:00:00Z");   // midi à Paris, le lundi 21 décembre 2026
```

Avant, la page attend : le triangle au repos sous la brume des mille tirages qui respire, la vielle sur ses seuls
bourdons. À l'origine, le flot part d'un million, puis grandit d'un chiffre par heure. Une page ouverte plus tard
reconstitue l'état présent en quatre à cinq secondes, à partir de l'histoire écrite par GitHub. Le moteur refuse de
changer d'origine une fois le flot parti.

## Mise en place (une fois, depuis le site de GitHub)

1. Créer un dépôt **public** (GitHub Pages gratuit) et y déposer tout ce dossier, à la racine, sur la branche `main`,
   y compris les dossiers cachés `.github/` et `.claude/` et le fichier `.gitignore`.
2. *Settings → Pages* : source « Deploy from a branch », branche `main`, dossier `/ (root)`.
3. *Settings → Actions → General → Workflow permissions* : « Read and write permissions ».
4. *Actions → Heure → Run workflow* : dépose dans `donnees/` les heures des trois derniers jours que les services
   publics couvrent encore, calcule les premières heures jouées (celles dont les données sont là). La branche `archive` n'est créée
   qu'au premier passage qui suit la fin d'une heure jouée : le 21 décembre 2026 vers 13 h 07 à Paris pour la première.
   Les lancements suivants sont automatiques, à hh:07.
5. Ouvrir la page (`https://marcel-simplexe.github.io/simplexe-ii/` si le dépôt porte ce nom) : avant l'origine, elle
   attend ; si elle reste « au repos », c'est que `flot/` n'est pas encore publié (Pages met quelques minutes).

## Ce qui se passe ensuite, sans intervention

- **Chaque heure**, la tâche « Heure » collecte, fait tourner le moteur (une heure jouée n'est commencée que si elle
  peut finir avant 100 minutes : près de la bascule, où une heure jouée coûte une vingtaine de minutes, un lancement en
  fait au moins trois, de quoi rattraper au moins deux heures par heure après une interruption), publie `donnees/` et `flot/` sur `main`, ce qui republie la page, puis ajoute à la
  branche `archive` les heures jouées achevées. Les fichiers de plus de huit jours sont retirés de la page ; ils restent
  dans l'historique du dépôt. Une seule tâche « Heure » tourne à la fois ; la suivante attend.
- **Chaque nuit**, vers 1 h 17 à Paris, la tâche « journal » ouvre la branche `archive`, rédige une nouvelle édition
  de la pièce III si les traces ou le compositeur ont changé, met à jour la note de fabrication et refait le paquet.
  Une édition parue n'est jamais recomposée.
- Les deux tâches réactivent les planifications, que GitHub désactive dans un dépôt public après 60 jours sans
  activité.

## Examen annuel (manuel)

L'historique git de `main` croît d'environ 0,5 Go par an (données, flot, justificatifs, pièces) ; rien ne le compacte
automatiquement. Une fois par an, le créateur de logiciels examine la taille du dépôt (le nombre `"size"`, en kilo-octets,
de `https://api.github.com/repos/marcel-simplexe/simplexe-ii` ; GitHub recommande de rester sous 1 Go) et ses conditions de conservation, et décide s'il y a lieu d'exporter l'historique, de l'archiver
ailleurs ou de le compacter. Aucune de ces opérations n'est automatique ; aucune ne touche à la branche `archive`, qui
reste alimentée chaque heure.

| Chemin | Rôle |
|---|---|
| `index.html` | La page du logiciel (version 1.0.2) : restitution seule, un seul fichier. |
| `donnees/` | Le ciel et Wikipédia, heure par heure (collecte de Simplexe I), huit jours gardés ; `index.json` les liste. |
| `flot/` | Les notes de chaque heure jouée, huit jours gardés ; `histoire.json`, `index.json`, `moteur.json`. |
| `justificatifs/` | Le justificatif de chaque bascule, par heure, huit jours gardés (recopié dans la branche `archive`). |
| branche `archive` | Une ligne par heure jouée achevée (`AAAA/AAAA-MM-JJ.jsonl`), justificatifs des bascules compris, jamais réécrite. |
| `outils/collecter.py` | La collecte horaire (celle de Simplexe I). |
| `outils/moteur.py` | Le flot calculé sur GitHub : montée, mesure du calcul, rétroaction, bascules. |
| `outils/premiers.py` | La recherche du premier suivant (crible, puis test BPSW de GMP). |
| `outils/enregistrer.py` | L'archive des heures jouées. |
| `outils/journal.py` | Rédige les éditions de la pièce III, met à jour la note de fabrication, refait le paquet. |
| `outils/mesurer.py` | L'essai du seuil : coût de chaque entier franchi sur la machine de GitHub. |
| `outils/fabriquer-brume.py` | La brume des mille tirages, refaite à partir des mille épreuves du procédé simplexe. |
| `apercu/` | L'aperçu de conception (0.17.0) : ciel simulé, premiers calculés par l'appareil, rythmes et origine fictive. Il n'est pas le logiciel ; ses liens vers les pièces ne mènent nulle part depuis ce dossier. |
| `essais/` | Les essais de l'aperçu dans un navigateur, consignés en JSON. |
| `pieces/` | Les pièces écrites (PDF), leurs sources LaTeX et le paquet `simplexe-ii-pieces-ecrites.zip`, que télécharge le mot « doc » de la page ; `pieces/editions/` garde les éditions de la pièce III. |
| `.github/workflows/` | `heure.yml` (chaque heure), `journal.yml` (chaque nuit), `essai-seuil.yml` (à la main). |
| `outils/page/` | `build_csp.py` (empreintes de la politique de sécurité et version de la page, à relancer après toute modification d'un script ou du style) et `verif_regles.py` (contrôle des règles de sécurité). |
| `CLAUDE.md` | Consignes pour les sessions de Claude Code qui modifieraient le dépôt. |
| `.claude/settings.json` | Réglage de Claude Code pour ce dépôt : aucun lien de session n'est ajouté aux commits ni aux demandes de fusion. |

## Lancer l'essai du seuil

Onglet **Actions** → **essai-seuil** → **Run workflow** → **Run**. Au bout d'une demi-heure environ, le tableau des
mesures et des seuils estimés apparaît sur la page de la tâche, et `mesures.json` est joint sous **Artifacts**.
L'essai n'écrit rien dans le dépôt.

## Les pièces écrites

- I. Doctrine et conception : écrite par le créateur de logiciels, sans IA, commune à l'ensemble des simplexes.
- II. Caractéristiques techniques.
- III. Journal d'exécution (éditions datées, rédigées par `outils/journal.py`). Sa section « Événements » est le
  registre complet de ce que les traces permettent de dater, selon un catalogue fixe écrit en tête du programme.
- Note de fabrication.

Les pièces ne sont pas signées : aucun nom en page de titre ni dans les métadonnées des PDF.

## Vérifier

- *Actions* : « Heure » tourne chaque heure ; ses lancements restent sous 120 minutes.
- Après chaque bascule : la ligne de l'heure, dans la branche `archive`, porte le justificatif (`bascules[…].justificatif`).
- `flot/index.json` va jusqu'à environ 47 heures au-delà de l'instant présent : c'est la marge.
- La branche `archive` grossit d'un fichier par jour ; un champ `en_retard` vrai ou `tenue` vraie signale un incident.
- La page, ouverte au même moment sur deux appareils différents, montre la même note, les mêmes bascules et fait
  entendre le même événement. Si, après l'origine, elle reste au repos, c'est que `flot/histoire.json` n'est pas
  lisible ou ne couvre pas le présent : regarder la dernière tâche « Heure ».

## Confidentialité des sessions de conception

Pour modifier le dépôt avec Claude Code, en ligne ou sur un ordinateur, `CLAUDE.md` lui donne les règles du
dépôt : travail sur une branche et demande de fusion relue avant d'entrer dans `main`, aucune réécriture de
l'historique, aucune règle du logiciel changée sans demande, essais sur copie. Le dépôt porte aussi `.claude/settings.json`, qui empêche Claude Code d'ajouter un lien vers ses sessions dans les commits
et les demandes de fusion. Le dépôt ne contient aucun lien de session, aucun identifiant de conversation, aucun nom
civil ni aucune adresse personnelle ; seul le pseudonyme Marcel Simplexe y désigne le créateur. Les mentions ordinaires
d'attribution à Claude (Anthropic) demeurent, et la note de fabrication dit le recours à l'IA. Les tâches de GitHub
déposent sous le nom « Marcel Simplexe », avec l'adresse sans réponse du robot de GitHub.

Dans une session de Claude Code en ligne, les commits sont faits sous l'identité de Claude et signés par Anthropic ;
la demande de fusion et la fusion passent par le compte GitHub du dépôt. Garder cochées, dans *Settings → Emails*
du compte, « Keep my email addresses private » et « Block command line pushes that expose my email ». Avant une
fusion, relire l'auteur et le message des commits proposés.

Les premiers trouvés sont des « premiers probables » (test BPSW de GMP) : aucun contre-exemple n'est connu.
