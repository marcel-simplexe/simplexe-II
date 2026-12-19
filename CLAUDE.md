# Consignes pour Claude Code

Ce dépôt est Simplexe II, un logiciel de Marcel Simplexe. Ce fichier est public : il ne contient et ne doit
jamais contenir aucune information personnelle. Lire aussi `LISEZMOI.md`, qui décrit le fonctionnement complet.

## Principe à ne jamais rompre

GitHub calcule, le navigateur restitue. La tâche horaire (`.github/workflows/heure.yml`) calcule une histoire
unique, commune à tous les visiteurs, et la publie dans `flot/`. La page (`index.html`) ne fait que la restituer :
elle ne simule rien, ne calcule aucun premier, ne refait rien de l'histoire, ne dépend ni de la visite ni de
l'appareil, et ne recueille rien sur ses visiteurs (pas de stockage, pas de cookie, pas de mesure d'audience).
« Le navigateur restitue une histoire qu'il ne contribue pas à écrire. »

## Ce qu'il ne faut jamais faire sans demande explicite du créateur de logiciels

- Changer une règle du logiciel : les constantes et la logique de `outils/moteur.py` (horloge ×25, décalage de
  48 heures, origine, part de la machine 1/3, fenêtre de 24 notes, temps d'écoute, bascule, retour par zéro,
  plafond de notes), de `outils/premiers.py`, de `outils/collecter.py`, ni le procédé pictural et musical de la
  page (bras fossiles, brume, mise en place, interaction). En cas de doute, demander avant d'écrire.
- Toucher à la pièce I (`pieces/sources/I-doctrine.tex`, `pieces/simplexe-ii-I-doctrine.pdf`) : elle est écrite
  par le créateur de logiciels, sans IA ; ne rien corriger, même une coquille (la signaler dans la réponse).
- Recomposer ou modifier une édition parue du journal (`pieces/editions/`, `pieces/sources/III-journal.tex`) :
  les éditions sont composées chaque nuit par `outils/journal.py`, jamais à la main.
- Modifier l'aperçu (`apercu/`).
- Écrire dans les traces qui font preuve : `donnees/`, `flot/`, `justificatifs/` et la branche `archive`, que
  seules les tâches de GitHub écrivent, ni dans `essais/`, qui consigne les essais passés de l'aperçu.

## Git

- Travailler sur une branche de session et proposer une demande de fusion. Ne jamais envoyer directement sur
  `main` : la page publiée est servie depuis `main`, et le créateur relit avant de fusionner.
- Ne jamais réécrire l'historique (pas de `rebase` de commits déjà envoyés, pas de `reset` sur une branche
  publiée, pas d'`amend` d'un commit envoyé), ne jamais forcer un envoi (`push --force`), ne jamais supprimer de
  branche, ne jamais toucher à la branche `archive`.
- `main` reçoit chaque heure les dépôts de la tâche horaire (données, flot, justificatifs) : partir de la
  dernière version de `main`. Les modifications de code n'entrent pas en conflit avec ces dépôts.
- Ne jamais réintroduire de compactage ni d'archivage automatique de l'historique : la conservation à long
  terme est décidée à la main, une fois par an, par le créateur.

## Identité et confidentialité

- Le créateur n'est désigné que par son pseudonyme, Marcel Simplexe. Ne jamais écrire, demander ni deviner
  un nom civil, une adresse électronique personnelle ou une information de compte.
- Ne jamais inscrire de lien ni d'identifiant de session ou de conversation, nulle part (fichiers, commentaires,
  commits, demandes de fusion, documents). `.claude/settings.json` (`attribution.sessionUrl: false`) l'empêche
  dans les commits et les demandes de fusion : ne pas le retirer.
- Garder les mentions ordinaires d'attribution à Claude (Anthropic), dont `Co-Authored-By`, et la transparence de
  la note de fabrication sur le recours à l'IA.
- Les tâches de GitHub déposent sous le nom « Marcel Simplexe » avec l'adresse sans réponse du robot de GitHub
  (`41898282+github-actions[bot]@users.noreply.github.com`) : ne pas changer ces lignes.
- Avant d'envoyer, relire les métadonnées : `git log --format='%an <%ae> / %cn <%ce>%n%B' origin/main..HEAD`.
- Les justificatifs des bascules ne retiennent que des caractéristiques techniques : ne jamais y ajouter de
  variable d'environnement entière, de secret ni de donnée sur les visiteurs.

## Vocabulaire

Partout (code, commentaires, LISEZMOI, pièces, messages de commit) : « le créateur de logiciels », puis « le
créateur » ; ce qu'il produit, ce sont des « logiciels ». Jamais « auteur », « artiste », « œuvre ». Tout est en
français.

## Versions

- Chaque programme porte une constante `VERSION = "x.y.z"` et une ligne d'historique en commentaire, sans date.
  L'incrémenter à chaque modification, même d'une ligne.
- Reporter toute nouvelle version dans la section « Versions » de la pièce II (tableau du logiciel pour la page,
  tableau des programmes pour le reste). Aucune version ne porte de date ; seules les éditions du journal sont
  datées, et elles le sont par `journal.py`.

## Modifier la page (`index.html`)

La page est un fichier unique dont la politique de sécurité (CSP) contient l'empreinte de chaque bloc de script
et de style. Après toute modification d'un script ou du style, même d'un caractère :

```
python3 outils/page/build_csp.py index.html --incrementer   # nouvelle version et empreintes recalculées
rm -f index.html.bak
python3 outils/page/verif_regles.py index.html --precedent <copie de la version précédente>
```

Sans ce recalcul, le navigateur refuse les scripts et la page ne fonctionne plus. Écarts connus et déclarés :
SEC-08 (la page lit les fichiers du dépôt, `connect-src 'self'`), UI-01 (tableau nocturne), et UI-02 (la version
n'est affichée ni à l'écran ni dans l'onglet, par choix du créateur ; GitHub Pages exige le nom `index.html`). La page
ne montre que l'image, le nom presque effacé et « doc » : ne pas y ajouter de texte, de panneau ni de bouton sans
demande du créateur de logiciels. Rester sans bibliothèque, sans ressource externe, sans `innerHTML`,
sans attribut `style=` ni `on…=`, sans stockage navigateur. Garder à jour le guide de lecture en tête du fichier.

## Essais

Toujours sur une copie du dépôt (par exemple `cp -r . /tmp/essai`), jamais dans le dépôt lui-même. Les options
d'essai du moteur (`--part`, données décalées) ne servent que dans ces copies. Aucun événement fictif ne doit
jamais entrer dans les traces de production. Dire clairement ce qui a été essayé et ce qui ne l'a pas été ; ne
jamais présenter comme vérifié ce qui est seulement déduit du code.

## Documentation

Après une modification, mettre en cohérence : `LISEZMOI.md`, la pièce II (`pieces/sources/II-technique.tex`),
la note de fabrication (`pieces/sources/note-de-fabrication.tex`) si le partage du travail change, les
commentaires du code. La pièce II décrit ce que le code fait, sans juger ; un défaut constaté y est décrit
sobrement. Les pièces ne sont pas signées : aucun nom en page de titre, champ Author du PDF vide.

Recompiler une pièce et refaire le paquet téléchargé par la page (XeLaTeX nécessaire, la police est dans
`pieces/sources/fonts/`) :

```
cd outils && python3 -c "
import journal, shutil; from pathlib import Path
p = journal.compiler(Path('../pieces/sources'), ['II-technique'])
shutil.copy(p['II-technique'], '../pieces/simplexe-ii-II-technique.pdf')
journal.paquet(Path('../pieces'))"
```

Si XeLaTeX n'est pas disponible, modifier les sources seulement et le dire : le PDF de la pièce II sera à
recompiler.
