#!/usr/bin/env python3
"""journal.py : la pièce III de Simplexe II (Marcel Simplexe), édition par édition.

Lancé chaque nuit par GitHub Actions (.github/workflows/journal.yml), ou à la main :
    python3 outils/journal.py [--depot CHEMIN] [--date AAAA-MM-JJ] [--forcer] [--sans-compilation]

Sources. Les journaux d'Actions s'effacent au bout de 90 jours : seules les traces écrites dans le dépôt font preuve.
  - essais/*.json : les essais de la page dans un navigateur ;
  - archive/AAAA/AAAA-MM-JJ.jsonl : la branche « archive » du dépôt, que la tâche du journal ouvre dans archive/ ; une
    ligne par heure jouée achevée, écrite par outils/enregistrer.py à partir du bilan que le moteur (outils/moteur.py)
    a publié dans le flot. Champs lus : heure (ISO 8601 en UTC, obligatoire), notes, sauts, consecutifs, modifs,
    chiffres_max, signe (1 ou -1), calcul_s, ecoute_s, bascule (null, ou un objet portant chiffres), bascules (toutes celles
    de l'heure, chacune avec son justificatif : les 24 couples calcul et écoute, leurs sommes, la part, le seuil, le
    rapport, les versions et l'environnement), traversee (vrai ou faux) et traversees (toutes) ; et, pour que les événements voulus soient enregistrés plutôt que reconstitués : kp_max et vent_max (le ciel
    de l'heure), version (la version de la page servie), declenchement (« horaire » ou « manuel »), erreur (texte : heure
    de données remplacée ou illisible), en_retard (l'heure a été calculée après son début), tenue (le calcul a atteint
    son plafond), calcule (instant du calcul).
    Une ligne illisible est comptée et signalée dans le journal, jamais corrigée.
  - pieces/editions/registre.json : les éditions déjà parues ;
  - index.html : la date de l'origine (constante ORIGINE).

Le catalogue des événements. La section « Événements » de la pièce III est un registre complet, non une sélection : le
programme y inscrit, par les règles fixes qui suivent, dans l'ordre chronologique, chaque événement que les sources
permettent de dater, marqué établi (lu dans un fichier) ou déduit (inféré du code), avec son fichier de preuve.
  E1  l'origine écrite dans le code : le départ du flot (début d'exécution, déduit) ;
  E2  la première et la dernière heure de l'archive (début et fin de la période enregistrée) ;
  E3  chaque bascule dans les négatifs (changement de phase), à son instant, avec sa taille et, depuis son justificatif,
      le calcul et le tiers de l'écoute cumulés sur la fenêtre et leur rapport (les 24 mesures restent dans l'archive) ;
  E4  chaque retour par zéro (changement de phase), à son instant ;
  E5  chaque millier de chiffres atteint pour la première fois (seuil franchi) ;
  E6  chaque heure sans modification de Wikipédia (déclencheur absent : le flot n'a pu sauter) ; chaque heure d'orage
      géomagnétique (kp_max au moins 5), avec son effet (bascule dans l'heure) ou son absence d'effet ;
  E7  chaque rupture signalée (heure de données remplacée ou illisible) ; chaque heure jouée calculée après son début
      (incident : la page a gardé le dernier état commun jusqu'à la publication) ; chaque heure dont le calcul a atteint
      son plafond (la dernière note a tenu) ;
  E8  chaque lacune : heures manquantes entre deux heures enregistrées, ligne illisible, fichier d'essai illisible ;
  E9  les extrêmes de la période : la plus grande taille atteinte et le plus fort rapport du calcul à l'écoute ;
  E10 chaque intervention humaine : essai de la page (lancé à la main), lancement manuel de la tâche horaire, changement
      de la version de la page servie, correction d'une édition parue (inscrite au registre des éditions) ;
  E11 chaque édition du journal, celle-ci comprise.
Le catalogue se règle avec le créateur de logiciels ; une fois fixé, il s'applique sans exception.

Ce que fait le programme, dans l'ordre :
  1. il lit les sources et calcule tous les chiffres (aucun n'est compté à la main) ;
  2. il compare l'empreinte des sources et sa propre version à celles de la dernière édition : si rien n'a changé,
     il n'écrit pas de nouvelle édition (sauf --forcer) et se contente de refaire le paquet ;
  3. il choisit l'échelle de la chronologie selon la durée de vie : jour par jour jusqu'à 62 jours ; mois par mois,
     précédé d'une ligne par année, jusqu'à cinq ans ; par année au-delà ;
  4. il écrit pieces/sources/III-journal.tex : sources et méthode, vue d'ensemble, chronologie, événements (le
     registre complet ci-dessus), limites ; chaque affirmation est marquée établi ou déduit, avec un lien vers son
     fichier de preuve ;
  5. il inscrit l'édition dans pieces/editions/registre.json (numéro, date, période couverte, empreintes) ; une
     édition parue n'est jamais recomposée : s'il en existe déjà une du jour, elle demeure (sauf --forcer, qui la
     remplace et le note au registre) ; une édition ne réécrit jamais les faits d'une autre : les sources ne font
     que s'allonger ;
  6. il réécrit, dans pieces/sources/note-de-fabrication.tex, le bloc des éditions : leurs dates ne figurent que là
     et dans la section « Événements » de la pièce III ;
  7. il compile la pièce III et la note (XeLaTeX, deux passes, dans un dossier de travail), refuse tout résultat qui
     porte une erreur, puis met à jour les PDF et garde l'édition dans pieces/editions/ ;
  8. il refait le paquet pieces/simplexe-ii-pieces-ecrites.zip, celui que télécharge le mot « doc » de la page
     (dates fixes : un même contenu donne le même fichier).

Le journal décrit ; il n'interprète pas. Il désigne la personne qui conçoit comme le créateur de logiciels, et ce
qu'elle produit comme un logiciel.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Version de ce programme. Historique : 1.0.0, première version ; 1.1.0, la section « Événements » devient le
# registre complet des événements, selon le catalogue ci-dessus, dates des éditions et de leurs corrections comprises ;
# pièces non signées ; 1.2.0, une édition parue n'est jamais recomposée, comme dans Simplexe I ; 1.3.0, l'archive est lue
# dans sa branche (liens de preuve vers elle) ; E7 consigne aussi les heures calculées en retard et le calcul plafonné ;
# 1.4.0, chaque bascule et chaque retour d'une heure, à son instant, avec le résumé du justificatif de la bascule.
VERSION = "1.4.0"
NOM = "simplexe-ii"
DEPOT_GITHUB = "https://github.com/marcel-simplexe/simplexe-ii/blob/main/"
DEPOT_ARCHIVE = "https://github.com/marcel-simplexe/simplexe-ii/blob/archive/"   # la branche « archive », ouverte dans archive/
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
DEBUT_BLOC, FIN_BLOC = "% DEBUT EDITIONS (bloc écrit par outils/journal.py)", "% FIN EDITIONS"


# ------------------------------------------------------------------ mise en forme
def nb(x):
    """Entier à la française, espace fine insécable entre les milliers (LaTeX)."""
    return f"{int(x):,}".replace(",", "\\,")


def dec(x, chiffres=2):
    return f"{x:.{chiffres}f}".rstrip("0").rstrip(".").replace(".", "{,}") if isinstance(x, float) else str(x)


def jour_fr(d):
    premier = "\\ier{}" if d.day == 1 else ""
    return f"{d.day}{premier} {MOIS[d.month - 1]} {d.year}"


def mois_fr(annee, mois):
    return f"{MOIS[mois - 1]} {annee}"


def tex(texte):
    """Échappe un texte venu d'un fichier pour LaTeX."""
    rempl = {"\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "$": "\\$", "&": "\\&", "#": "\\#", "^": "\\^{}", "_": "\\_", "%": "\\%", "~": "\\~{}"}
    return "".join(rempl.get(c, c) for c in str(texte))


def lire_heure(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)


# ------------------------------------------------------------------ sources
def charger_essais(depot):
    essais = []
    for f in sorted((depot / "essais").glob("*.json")):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
            essais.append({"fichier": f"essais/{f.name}", "fin": lire_heure(j["date_utc"]), "j": j})
        except (OSError, ValueError, KeyError) as e:
            essais.append({"fichier": f"essais/{f.name}", "fin": None, "erreur": str(e)[:80]})
    return sorted([e for e in essais if e["fin"]], key=lambda e: e["fin"]), [e for e in essais if not e["fin"]]


def charger_archive(depot):
    heures, anomalies = [], []
    for f in sorted((depot / "archive").glob("*/*.jsonl")):
        for i, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not ligne.strip():
                continue
            try:
                h = json.loads(ligne)
                h["_t"] = lire_heure(h["heure"]); h["_f"] = f"archive/{f.parent.name}/{f.name}"
                heures.append(h)
            except (ValueError, KeyError, TypeError):
                anomalies.append(f"archive/{f.parent.name}/{f.name}, ligne {i}")
    heures.sort(key=lambda h: h["_t"])
    return heures, anomalies


def empreinte_sources(depot):
    h = hashlib.sha256()
    for f in sorted(list((depot / "essais").glob("*.json")) + list((depot / "archive").glob("*/*.jsonl"))):
        h.update(f.relative_to(depot).as_posix().encode()); h.update(f.read_bytes())
    return h.hexdigest()


# ------------------------------------------------------------------ rédaction
def periode(essais, heures):
    instants = [e["fin"] for e in essais] + [h["_t"] for h in heures]
    if not instants:
        return "aucune trace d'exécution"
    a, b = min(instants), max(instants)
    suffixe = " (heures de fin d'essai)" if not heures else ""
    if a.date() == b.date():
        return f"le {jour_fr(a)}, de {a:%H:%M} à {b:%H:%M}~UTC{suffixe}"
    return f"du {jour_fr(a)} à {a:%H:%M} au {jour_fr(b)} à {b:%H:%M}~UTC{suffixe}"


def sig(x, n=4):
    """Un nombre à n chiffres significatifs, à la française (puissance de dix en LaTeX pour les très petits ou grands)."""
    m, _, e = f"{float(x):.{n}g}".partition("e")
    m = m.replace(".", "{,}")
    return f"${m}\\times10^{{{int(e)}}}$" if e else m


def bascules_de(h):
    """Toutes les bascules d'une heure (les lignes anciennes n'en portent que la première)."""
    b = h.get("bascules")
    return [x for x in b if isinstance(x, dict)] if isinstance(b, list) and b else ([h["bascule"]] if isinstance(h.get("bascule"), dict) else [])


def retours_de(h):
    """Tous les retours par zéro d'une heure."""
    r = h.get("traversees")
    return [x for x in r if isinstance(x, dict)] if isinstance(r, list) and r else ([{}] if h.get("traversee") else [])


def somme(hs, cle):
    return sum(h.get(cle) or 0 for h in hs)


def chronologie_archive(heures):
    """Lignes du tableau, à l'échelle de la durée de vie."""
    duree = (heures[-1]["_t"] - heures[0]["_t"]).days
    def ligne(nom, hs):
        signe = hs[-1].get("signe")
        cote = "positif" if signe == 1 else "négatif" if signe == -1 else "—"
        bas = sum(len(bascules_de(h)) for h in hs)
        return f"{nom} & {nb(len(hs))} & {nb(somme(hs, 'notes'))} & {nb(somme(hs, 'sauts'))} & {nb(max((h.get('chiffres_max') or 0) for h in hs))} & {bas} & {cote} \\\\"
    groupes = {}
    if duree <= 62:
        echelle = "jour par jour"
        for h in heures:
            groupes.setdefault(h["_t"].date(), []).append(h)
        return echelle, [ligne(jour_fr(k), v) for k, v in groupes.items()]
    annees = {}
    for h in heures:
        annees.setdefault(h["_t"].year, []).append(h)
    if duree <= 5 * 366:
        echelle = "mois par mois, précédé d'une ligne par année"
        lignes = [ligne(f"\\emph{{{a}}}", v) for a, v in annees.items()]
        for h in heures:
            groupes.setdefault((h["_t"].year, h["_t"].month), []).append(h)
        lignes.append("\\midrule")
        lignes += [ligne(mois_fr(*k), v) for k, v in groupes.items()]
        return echelle, lignes
    return "année par année", [ligne(str(a), v) for a, v in annees.items()]


def lire_origine(depot):
    """La date de l'origine, lue dans la constante ORIGINE de index.html (None si absente)."""
    try:
        m = re.search(r'const ORIGINE = Date\.parse\("([^"]+)"\)', (depot / "index.html").read_text(encoding="utf-8"))
        return lire_heure(m.group(1)) if m else None
    except OSError:
        return None


def quand(t, jour_seul=False):
    return jour_fr(t) if jour_seul else f"{jour_fr(t)}, {t:%H:%M}"


def preuve(f):
    if f.startswith("archive/"):          # l'archive vit dans sa propre branche
        return f"\\href{{{DEPOT_ARCHIVE}{f[len('archive/'):]}}}{{\\fichier{{{f.split('/')[-1]}}}}}"
    return f"\\preuve{{{f}}}{{\\fichier{{{f.split('/')[-1]}}}}}"


def registre_evenements(essais, rejetes, heures, anomalies, registre, origine):
    """Le registre complet, selon le catalogue E1 à E11 : liste de (clé de tri, date affichée, texte, preuve)."""
    ev = []
    def ajoute(t, texte, f, jour_seul=False, rang=0):
        cle = (t + timedelta(hours=23, minutes=59) if jour_seul else t, rang)
        ev.append((cle, quand(t, jour_seul), texte, preuve(f) if f else "—"))
    # E1 l'origine
    if origine:
        ajoute(origine, "Origine fixée par le code~: le flot part d'un million~; une page ouverte avant cet instant attend\\deduit.", "index.html")
    # E2 à E9, l'archive
    if heures:
        h0, h1 = heures[0], heures[-1]
        ajoute(h0["_t"], "Première heure jouée enregistrée\\etabli.", h0["_f"])
        millier = 0
        for a, h in zip([None] + heures, heures):
            t, f = h["_t"], h["_f"]
            if a is not None and h["_t"] - a["_t"] > timedelta(hours=1, minutes=5):
                manque = int(round((h["_t"] - a["_t"]).total_seconds() / 3600)) - 1
                ajoute(a["_t"] + timedelta(hours=1), f"Lacune~: {manque}~heure(s) manquent à l'archive, jusqu'au {quand(h['_t'])}\\etabli.", a["_f"], rang=1)
            b = bascules_de(h)
            for x in b:
                tb = origine + timedelta(seconds=x["temps"]) if origine and isinstance(x.get("temps"), (int, float)) else t
                J = x.get("justificatif")
                if isinstance(J, dict) and all(isinstance(J.get(k), (int, float)) for k in ("somme_calcul", "seuil", "rapport")):
                    pourquoi = (f"~: sur les {J.get('taille_fenetre', 24)}~dernières notes, {sig(J['somme_calcul'])}~s de calcul contre un seuil de "
                                f"{sig(J['seuil'])}~s, part de la machine dans l'écoute cumulée (rapport {sig(J['rapport'])})~; les mesures, "
                                "le seuil, les versions et l'environnement d'exécution sont dans la ligne de l'heure")
                else:
                    pourquoi = "~; justificatif absent de l'archive"
                ajoute(tb, f"Bascule dans les négatifs à {nb(x.get('chiffres', 0))}~chiffres{pourquoi}\\etabli.", f)
            for x in retours_de(h):
                tr = origine + timedelta(seconds=x["temps"]) if origine and isinstance(x.get("temps"), (int, float)) else t
                ajoute(tr, "Retour par zéro~: le flot reprend du côté positif\\etabli.", f)
            ch = h.get("chiffres_max") or 0
            while ch >= (millier + 1) * 1000:
                millier += 1
                ajoute(t, f"Seuil franchi~: les nombres atteignent {nb(millier * 1000)}~chiffres pour la première fois\\etabli.", f)
            if h.get("modifs") == 0:
                ajoute(t, "Aucune modification de Wikipédia dans l'heure~: le flot n'a suivi que des premiers consécutifs\\etabli.", f)
            if (h.get("kp_max") or 0) >= 5:
                effet = "le flot a basculé dans l'heure" if b else "sans bascule dans l'heure"
                ajoute(t, f"Orage géomagnétique (Kp {dec(float(h['kp_max']), 1)})~: {effet}\\etabli.", f)
            if h.get("erreur"):
                ajoute(t, f"Rupture~: «~{tex(str(h['erreur'])[:120])}~»\\etabli.", f)
            if h.get("en_retard"):
                ajoute(t, "Incident~: l'heure jouée a été calculée après son début~; la page a gardé le dernier état commun jusqu'à sa publication\\etabli.", f)
            if h.get("tenue"):
                ajoute(t, "Calcul plafonné~: la machine a atteint sa limite de calcul pour l'heure, la dernière note a tenu jusqu'à la fin de l'heure\\etabli.", f)
            if h.get("declenchement") == "manuel":
                ajoute(t, "Intervention humaine~: la tâche horaire a été lancée à la main\\etabli.", f)
            if a is not None and h.get("version") and a.get("version") and h["version"] != a["version"]:
                ajoute(t, f"Intervention humaine~: la page servie passe de la version {tex(a['version'])} à {tex(h['version'])}\\etabli.", f)
        hm = max(heures, key=lambda h: h.get("chiffres_max") or 0)
        ajoute(hm["_t"], f"Extrême de la période~: la plus grande taille, {nb(hm.get('chiffres_max') or 0)}~chiffres\\etabli.", hm["_f"], rang=2)
        avec = [h for h in heures if h.get("ecoute_s")]
        if avec:
            hr = max(avec, key=lambda h: (h.get("calcul_s") or 0) / h["ecoute_s"])
            ajoute(hr["_t"], f"Extrême de la période~: le plus fort rapport du calcul à l'écoute, {dec(100 * (hr.get('calcul_s') or 0) / hr['ecoute_s'])}~\\%\\etabli.", hr["_f"], rang=2)
        ajoute(h1["_t"], "Dernière heure jouée enregistrée, fin de la période\\etabli.", h1["_f"], rang=3)
        for x in anomalies:
            ev.append(((datetime.max.replace(tzinfo=timezone.utc), 0), "—", f"Lacune~: ligne illisible, non comptée ({tex(x)})\\etabli.", preuve(x.split(",")[0])))
    # E10 les essais de la page, lancés à la main
    for e in essais:
        j, f = e["j"], e["fichier"]
        v = re.sub(r".*_(\d+\.\d+\.\d+)\.html$", r"\1", j.get("fichier", "?"))
        E = j.get("essais", [])
        texte = f"Intervention humaine, un essai se lançant à la main\\deduit~: fin d'un essai de la page, version {tex(v)}, dans {tex(j.get('navigateur', '?'))}\\etabli"
        if E and "duree_s" in E[0]:
            texte += f"~; mise en place en {dec(E[0]['duree_s'])}~s, sur des nombres de {E[0].get('chiffres')}~chiffres\\etabli"
        bas = [(x["essai"], b) for x in E for b in x.get("bascules", [])]
        texte += (f"~; bascule à {bas[0][1]['chiffres']}~chiffres pendant l'essai «~{tex(bas[0][0])}~»\\etabli" if bas else "~; pas de bascule\\etabli")
        n = len(j.get("erreurs", []))
        texte += "~; aucune erreur dans la console\\etabli." if n == 0 else f"~; {n}~erreur(s) dans la console\\etabli."
        ajoute(e["fin"], texte, f)
    for r in rejetes:
        ev.append(((datetime.max.replace(tzinfo=timezone.utc), 1), "—", "Lacune~: fichier d'essai illisible, non lu\\etabli.", preuve(r["fichier"])))
    # E11 les éditions du journal, celle-ci comprise
    for x in registre:
        d = datetime.fromisoformat(x["date"]).replace(tzinfo=timezone.utc)
        qui = "cette édition, " if x is registre[-1] else ""
        for c in x.get("corrections", []):
            dc = datetime.fromisoformat(c["date"]).replace(tzinfo=timezone.utc)
            ajoute(dc, f"Intervention humaine~: correction de l'édition n\\textsuperscript{{o}}~{x['edition']}, {tex(c['objet'])}\\etabli.", "pieces/editions/registre.json", jour_seul=True, rang=4)
        ajoute(d, f"Édition du journal~: {qui}n\\textsuperscript{{o}}~{x['edition']}, couvrant {x['periode']}{', en remplacement d’une édition du même jour' if x.get('remplace') else ''}\\etabli.", "pieces/editions/registre.json", jour_seul=True, rang=5)
    ev.sort(key=lambda x: x[0])
    return ev


def rediger(essais, rejetes, heures, anomalies, registre, origine):
    nav = sorted({e["j"].get("navigateur", "?") for e in essais})
    o = [r"""\documentclass{simplexe-piece}
\oeuvre{Simplexe II}{}
\piece{III}{Journal d'exécution}
\depotpreuves{""" + DEPOT_GITHUB + r"""}
\begin{document}
\pagedetitre
\setlength{\emergencystretch}{3em}

\section{Sources et méthode}

Cette édition est rédigée par le programme \fichier{outils/journal.py}, à partir des seules traces d'exécution présentes dans le dépôt~: les fichiers du dossier \fichier{essais/}, écrits à la fin de chaque essai de la page dans un navigateur, ceux du dossier \fichier{archive/} (la branche «~archive~» du dépôt), une ligne par heure jouée, écrits par l'enregistreur à partir du flot calculé sur GitHub, et le registre des éditions\etabli. Chaque affirmation est marquée \emph{établi} quand elle se lit dans ces fichiers, \emph{déduit} quand elle s'infère du code. Les chiffres sont calculés par le programme. Les heures sont en UTC. Les journaux de GitHub Actions s'effaçant au bout de 90~jours, ils ne sont pas utilisés. Le logiciel n'a pas de vie antérieure archivée~: les aperçus nommés «~Flot des premiers~» n'ont laissé aucune trace d'exécution dans le dépôt\etabli.

La section «~Événements~» est un registre complet, non une sélection. Le programme y inscrit, dans l'ordre chronologique et par des règles fixes, chaque événement que les sources permettent de dater~: l'origine écrite dans le code~; la première et la dernière heure de l'archive~; chaque bascule dans les négatifs et chaque retour par zéro~; chaque millier de chiffres atteint pour la première fois~; chaque heure sans modification de Wikipédia, et chaque heure d'orage géomagnétique (Kp d'au moins~5) avec son effet ou son absence d'effet~; chaque rupture signalée (heure de données remplacée ou illisible), chaque heure jouée calculée après son début et chaque heure dont le calcul a atteint son plafond~; chaque lacune (heures manquantes, ligne ou fichier illisible)~; les extrêmes de la période (la plus grande taille, le plus fort rapport du calcul à l'écoute)~; chaque intervention humaine (essai de la page, lancement manuel de la tâche horaire, changement de la version servie, correction d'une édition)~; chaque édition du journal, celle-ci comprise.
"""]
    # vue d'ensemble
    o.append("\\section{Vue d'ensemble}\n")
    if heures:
        a, b = heures[0]["_t"], heures[-1]["_t"]
        ecoulees = int((b - a).total_seconds() // 3600) + 1
        bas = sum(len(bascules_de(h)) for h in heures); trav = sum(len(retours_de(h)) for h in heures)
        dernier = heures[-1].get("signe")
        o.append(f"Du {jour_fr(a)} au {jour_fr(b)}, l'archive compte {nb(len(heures))}~heures enregistrées sur {nb(ecoulees)}~heures écoulées\\etabli. "
                 f"Le flot y a produit {nb(somme(heures, 'notes'))}~notes, dont {nb(somme(heures, 'consecutifs'))}~premiers consécutifs, et fait {nb(somme(heures, 'sauts'))}~sauts, pour {nb(somme(heures, 'modifs'))}~modifications de Wikipédia\\etabli. "
                 f"Les nombres ont atteint {nb(max((h.get('chiffres_max') or 0) for h in heures))}~chiffres\\etabli. "
                 f"Le flot a basculé {bas}~fois et traversé zéro {trav}~fois\\etabli~; à la dernière heure enregistrée, il était du côté {'positif' if dernier == 1 else 'négatif' if dernier == -1 else 'inconnu'}\\etabli.\n")
        cal = somme(heures, "calcul_s"); ec = somme(heures, "ecoute_s")
        if ec:
            o.append(f"\nSur toute l'archive, le temps de calcul cumulé représente {dec(100 * cal / ec)}~\\% de la durée d'écoute cumulée\\etabli.\n")
    else:
        o.append("Le dossier \\fichier{archive/} est vide ou absent~: aucune heure jouée n'est enregistrée dans le dépôt\\etabli. Les seules traces sont les essais de la page, avec ses données simulées et son origine fictive placée dix jours avant l'ouverture\\etabli.\n")
    if essais:
        o.append(f"\n{len(essais)}~essai(s) de la page sont consignés, dans {tex(', '.join(nav))}\\etabli. "
                 f"Le flot y a basculé {sum(1 for e in essais if any(x.get('bascules') for x in e['j'].get('essais', [])))}~fois sur {len(essais)}\\etabli.\n")
    # chronologie
    o.append("\\section{Chronologie}\n")
    if heures:
        echelle, lignes = chronologie_archive(heures)
        o.append(f"La chronologie suit l'archive {echelle}\\etabli.\n\n\\begin{{small}}\n\\begin{{longtable}}{{L{{2.6cm}}C{{1.2cm}}C{{1.5cm}}C{{1.4cm}}C{{1.5cm}}C{{1.2cm}}L{{1.3cm}}}}\n\\toprule\n"
                 "Période & Heures & Notes & Sauts & Chiffres max. & Bascules & Côté en fin \\\\\n\\midrule\\endhead\n" + "\n".join(lignes) + "\n\\bottomrule\n\\end{longtable}\n\\end{small}\n")
    if essais:
        o.append(("\nLes essais de la page~:\n" if heures else "") + "\n\\begin{small}\n\\begin{longtable}{L{2.4cm}L{1.1cm}L{5.7cm}L{3cm}}\n\\toprule\nFin & Version & Relevé & Preuve \\\\\n\\midrule\\endhead\n")
        for e in essais:
            j = e["j"]; E = j.get("essais", [])
            v = re.sub(r".*_(\d+\.\d+\.\d+)\.html$", r"\1", j.get("fichier", "?"))
            bas = [b for x in E for b in x.get("bascules", [])]
            rel = (f"mise en place en {dec(E[0]['duree_s'])}~s, {E[0].get('chiffres')}~chiffres~; " if E and "duree_s" in E[0] else "") + \
                  (f"bascule à {bas[0]['chiffres']}~chiffres" if bas else "sans bascule")
            o.append(f"{jour_fr(e['fin'])}, {e['fin']:%H:%M} & {tex(v)} & {rel} & \\preuve{{{e['fichier']}}}{{\\fichier{{{e['fichier'].split('/')[-1]}}}}} \\\\\n")
        o.append("\\bottomrule\n\\end{longtable}\n\\end{small}\n")
    if not heures and not essais:
        o.append("Aucune trace d'exécution n'est présente dans le dépôt\\etabli.\n")
    # événements : le registre complet
    ev = registre_evenements(essais, rejetes, heures, anomalies, registre, origine)
    anciennes = [x["edition"] for x in registre if x.get("journal") in ("—", "1.0.0")]
    o.append("\\section{Événements}\n\n")
    if anciennes:
        o.append(f"Correction de méthode~: {'les éditions ' + ', '.join(map(str, anciennes[:-1])) + ' et ' + str(anciennes[-1]) if len(anciennes) > 1 else ('l’édition ' + str(anciennes[0]))} ne donnaient, sous le titre «~Événements remarquables~», qu'une sélection d'événements~; à partir de l'édition {max(anciennes) + 1}, la section est le registre complet\\etabli. Les faits de ces éditions ne sont pas réécrits.\n\n")
    o.append(f"Le registre compte {len(ev)}~événements\\etabli.\n\n\\begin{{small}}\n\\begin{{longtable}}{{L{{2.5cm}}L{{8.6cm}}L{{2.6cm}}}}\n\\toprule\nDate (UTC) & Événement & Preuve \\\\\n\\midrule\\endhead\n"
             + "\n".join(f"{d} & {t} & {pr} \\\\" for _, d, t, pr in ev) + "\n\\bottomrule\n\\end{longtable}\n\\end{small}\n")
    if essais:
        o.append("\nLes bascules relevées pendant les essais sont celles de l'appareil d'essai, non de la machine de GitHub\\deduit.\n")
    # limites
    lim = []
    if not heures:
        lim.append("Aucune heure jouée n'est enregistrée~; le Wikipédia et le ciel des essais sont simulés\\deduit.")
    if essais:
        lim.append(f"Les essais ont été faits dans {tex(', '.join(nav))} seulement\\etabli.")
        lim.append("Le son n'est pas consigné dans les fichiers d'essai\\etabli.")
        lim.append("Un fichier d'essai ne porte que l'heure de sa fin~: les étapes d'un essai sont datées de cette heure\\etabli.")
    lim.append("Les fichiers ne gardent que des relevés~: ce qui s'est passé entre deux relevés n'est pas écrit\\deduit.")
    lim.append("Les éditions du journal sont datées du jour, sans heure\\etabli.")
    if heures:
        lim.append("L'archive résume chaque heure~; le détail des notes n'y figure pas\\deduit.")
    o.append("\\section{Limites}\n\n\\begin{itemize}\n" + "\n".join("\\item " + x for x in lim) + "\n\\end{itemize}\n\n\\end{document}\n")
    return "".join(o)


# ------------------------------------------------------------------ registre, note, compilation, paquet
def bloc_editions(registre):
    lignes = [DEBUT_BLOC,
              "La pièce~III paraît en éditions datées. Chaque nuit, si les traces d'exécution du dépôt ou le programme ont changé, le programme \\fichier{outils/journal.py} en rédige une nouvelle, met à jour ce tableau et refait le paquet téléchargé par le mot «~doc~» de la page~; chaque édition prolonge la précédente sans en réécrire les faits. Les dates des éditions figurent ici et dans la section «~Événements~» de la pièce~III.",
              "", "\\begin{small}", "\\begin{longtable}{C{1.3cm}L{3cm}L{8.1cm}}", "\\toprule", "Édition & Date & Période couverte \\\\", "\\midrule\\endhead"]
    for e in registre:
        d = datetime.fromisoformat(e["date"]).date()
        note = " (remplace une édition du même jour)" if e.get("remplace") else ""
        for c in e.get("corrections", []):
            note += f" (recomposée sans signature le {jour_fr(datetime.fromisoformat(c['date']).date())})" if "sans signature" in c["objet"] else f" (corrigée le {jour_fr(datetime.fromisoformat(c['date']).date())})"
        lignes.append(f"{e['edition']} & {jour_fr(d)} & {e['periode']}{note} \\\\")
    lignes += ["\\bottomrule", "\\end{longtable}", "\\end{small}", FIN_BLOC]
    return "\n".join(lignes)


def compiler(sources, noms):
    """Compile dans un dossier de travail ; rend {nom: chemin du PDF}, ou lève une erreur si le journal de LaTeX en porte."""
    if not shutil.which("xelatex"):
        raise RuntimeError("XeLaTeX introuvable")
    travail = Path(tempfile.mkdtemp(prefix="journal-"))
    for f in sources.iterdir():
        (shutil.copytree if f.is_dir() else shutil.copy)(f, travail / f.name)
    sortie = {}
    for nom in noms:
        for _ in range(2):
            subprocess.run(["xelatex", "-interaction=nonstopmode", f"{nom}.tex"], cwd=travail, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        log = (travail / f"{nom}.log").read_text(encoding="utf-8", errors="replace")
        if re.search(r"^!", log, re.M) or not (travail / f"{nom}.pdf").exists():
            raise RuntimeError(f"erreur de compilation dans {nom}.tex : " + (re.search(r"^!.*$", log, re.M) or [""])[0])
        sortie[nom] = travail / f"{nom}.pdf"
    return sortie


def paquet(pieces):
    """Le paquet téléchargé par « doc » : les pièces présentes, dans l'ordre, à dates fixes."""
    noms = [f"{NOM}-I-doctrine.pdf", f"{NOM}-II-technique.pdf", f"{NOM}-III-journal.pdf", f"{NOM}-note-de-fabrication.pdf"]
    cible = pieces / f"{NOM}-pieces-ecrites.zip"
    with zipfile.ZipFile(cible, "w", zipfile.ZIP_DEFLATED) as z:
        for n in noms:
            if (pieces / n).exists():
                info = zipfile.ZipInfo(n, date_time=(2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, (pieces / n).read_bytes())
    return cible


def main():
    ap = argparse.ArgumentParser(description="Rédige une édition de la pièce III de Simplexe II.")
    ap.add_argument("--depot", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--date", help="date de l'édition (AAAA-MM-JJ, UTC) ; par défaut aujourd'hui")
    ap.add_argument("--forcer", action="store_true", help="écrire une édition même si rien n'a changé")
    ap.add_argument("--sans-compilation", action="store_true", help="écrire les sources sans compiler")
    a = ap.parse_args()
    depot = Path(a.depot).resolve(); pieces = depot / "pieces"; sources = pieces / "sources"; editions = pieces / "editions"
    editions.mkdir(parents=True, exist_ok=True)
    date = a.date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    essais, rejetes = charger_essais(depot)
    heures, anomalies = charger_archive(depot)
    emp = empreinte_sources(depot)
    fr = editions / "registre.json"
    registre = json.loads(fr.read_text(encoding="utf-8")) if fr.exists() else []
    dernier = registre[-1] if registre else None
    if dernier and dernier["date"] == date and not a.forcer:
        print(f"l'édition du {date} existe déjà (n° {dernier['edition']}) : elle demeure")
    elif dernier and dernier.get("sources") == emp and dernier.get("journal") == VERSION and not a.forcer:
        print(f"rien de nouveau depuis l'édition {dernier['edition']} : pas de nouvelle édition")
    else:
        remplace = bool(dernier and dernier["date"] == date)
        if remplace:
            registre.pop()
        entree = {"edition": (registre[-1]["edition"] + 1) if registre else 0, "date": date, "periode": periode(essais, heures),
                  "sources": emp, "journal": VERSION, "essais": len(essais), "heures": len(heures)}
        if remplace:
            entree["remplace"] = True
        registre.append(entree)
        (sources / "III-journal.tex").write_text(rediger(essais, rejetes, heures, anomalies, registre, lire_origine(depot)), encoding="utf-8")
        note = (sources / "note-de-fabrication.tex").read_text(encoding="utf-8")
        if DEBUT_BLOC not in note:
            raise SystemExit("repères du bloc des éditions absents de note-de-fabrication.tex")
        note = note[:note.index(DEBUT_BLOC)] + bloc_editions(registre) + note[note.index(FIN_BLOC) + len(FIN_BLOC):]
        (sources / "note-de-fabrication.tex").write_text(note, encoding="utf-8")
        if not a.sans_compilation:
            pdf = compiler(sources, ["III-journal", "note-de-fabrication"])
            shutil.copy(pdf["III-journal"], pieces / f"{NOM}-III-journal.pdf")
            shutil.copy(pdf["note-de-fabrication"], pieces / f"{NOM}-note-de-fabrication.pdf")
            ed = editions / f"{NOM}-III-journal-edition-{entree['edition']:03d}.pdf"
            shutil.copy(pdf["III-journal"], ed)
            entree["pdf"] = ed.name; entree["sha256_pdf"] = hashlib.sha256(ed.read_bytes()).hexdigest()
        fr.write_text(json.dumps(registre, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"édition {entree['edition']} du {date} : {entree['periode']}")
    z = paquet(pieces)
    print(f"paquet : {z.relative_to(depot)} ({z.stat().st_size} octets)")


if __name__ == "__main__":
    main()
