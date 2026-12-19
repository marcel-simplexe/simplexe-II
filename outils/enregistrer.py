#!/usr/bin/env python3
"""enregistrer.py : l'enregistreur horaire de Simplexe II (Marcel Simplexe).

Lancé chaque heure par GitHub Actions (tâche « heure »), après la collecte (collecter.py) et le moteur (moteur.py),
comme l'enregistreur de Simplexe I. Il écrit dans l'archive (branche « archive » du dépôt) une ligne par heure jouée
achevée, tirée du bilan que le moteur a écrit dans le fichier de cette heure (flot/AAAA-MM-JJ/HH.json, publié sur
main) : l'archive ne contient donc que ce que la page a pu jouer, et peut toujours être refaite à partir du flot publié
tant que celui-ci est gardé (huit jours). Les journaux d'Actions s'effacent au bout de 90 jours : ces lignes sont la
trace durable de l'exécution, lue par le journal (journal.py).

Une ligne (archive/AAAA/AAAA-MM-JJ.jsonl, à la racine de la branche « archive ») porte : heure (début de l'heure jouée,
UTC), notes, sauts, consecutifs, modifs, chiffres_max, signe, calcul_s, ecoute_s, part_machine, bascule (null, ou la
première bascule de l'heure : chiffres, temps en secondes depuis l'origine, angle), bascules (toutes, chacune avec son
justificatif, recopié tel quel de justificatifs/AAAA-MM-JJ/HH.json : les 24 couples calcul et écoute de la fenêtre, leurs
sommes, la part de la machine, le seuil, le rapport, les versions et l'environnement d'exécution ; justificatifs_absents
vaut vrai si ce fichier manque), traversee et traversees, kp_max, vent_max, donnees (l'heure de données lue), tenue (calcul plafonné : la note a tenu), calcule
(instant du calcul), en_retard (vrai si l'heure a été calculée après son début : la page a gardé le dernier état commun
jusqu'à sa publication), version (la page servie au moment de l'enregistrement), declenchement, erreur s'il y a lieu.

Une ligne écrite n'est jamais réécrite (ajout seulement) ; une heure jouée pas encore achevée n'est pas enregistrée.

Usage : python3 enregistrer.py DOSSIER_ARCHIVE --depot DOSSIER_DU_DEPOT [--maintenant ISO]
"""
import argparse, json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Version de ce programme. Historique : 1.0.0, première version ; 1.1.0, le justificatif de chaque bascule est recopié.
VERSION = "1.1.0"
HEURE = timedelta(hours=1)
CHAMPS = ["notes", "sauts", "consecutifs", "modifs", "chiffres_max", "signe", "calcul_s", "ecoute_s", "part_machine",
          "kp_max", "vent_max", "donnees", "tenue", "calcule", "declenchement"]


def lire_heure_iso(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)


def version_page(depot):
    m = re.search(r'const VERSION_APP = "(\d+\.\d+\.\d+)"', (Path(depot) / "index.html").read_text(encoding="utf-8"))
    return m.group(1) if m else "?"


def main():
    ap = argparse.ArgumentParser(description="Ajoute à l'archive de Simplexe II les heures jouées achevées.")
    ap.add_argument("archive"); ap.add_argument("--depot", required=True)
    ap.add_argument("--maintenant", help="instant présent (ISO, UTC), pour les essais")
    a = ap.parse_args()
    archive, depot = Path(a.archive), Path(a.depot)
    maintenant = lire_heure_iso(a.maintenant) if a.maintenant else datetime.now(timezone.utc)
    version = version_page(depot)
    flot = depot / "flot"
    fichiers = sorted(f for d in flot.iterdir() if d.is_dir() for f in d.glob("*.json")) if flot.exists() else []
    ajoutees = 0
    for f in fichiers:
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
            P = lire_heure_iso(j["heure"] + ":00:00Z"); b = j["bilan"]
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"{f} illisible ({e}) : non enregistré"); continue
        if P + HEURE > maintenant:                           # l'heure n'est pas encore jouée jusqu'au bout
            break
        fa = archive / P.strftime("%Y") / P.strftime("%Y-%m-%d.jsonl")
        deja = fa.read_text(encoding="utf-8") if fa.exists() else ""
        cle = P.strftime("%Y-%m-%dT%H:%M:%SZ")
        if f'"heure":"{cle}"' in deja:
            continue
        ligne = {"heure": cle, **{k: b.get(k) for k in CHAMPS}}
        bascules = j.get("bascules") or []
        ligne["bascule"] = bascules[0] if bascules else None
        if bascules:
            # le justificatif de chaque bascule, associé par son instant (temps depuis l'origine), recopié sans changement
            fj = depot / "justificatifs" / P.strftime("%Y-%m-%d") / P.strftime("%H.json")
            try:
                J = {x["temps"]: x for x in json.loads(fj.read_text(encoding="utf-8"))["bascules"]}
            except (OSError, ValueError, KeyError, TypeError):
                J = {}
            bascules = [{**b, "justificatif": J.get(b.get("temps"))} for b in bascules]
            if any(b["justificatif"] is None for b in bascules):
                ligne["justificatifs_absents"] = True
        ligne["bascules"] = bascules
        ligne["traversee"] = bool(j.get("traversees"))
        ligne["traversees"] = j.get("traversees") or []
        ligne["en_retard"] = bool(b.get("calcule")) and lire_heure_iso(b["calcule"]) > P
        ligne["version"] = version
        if b.get("erreur"):
            ligne["erreur"] = b["erreur"]
        ligne["enregistreur"] = f"enregistrer.py {VERSION}"
        fa.parent.mkdir(parents=True, exist_ok=True)
        with fa.open("a", encoding="utf-8") as o:
            o.write(json.dumps(ligne, ensure_ascii=False, separators=(",", ":")) + "\n")
        ajoutees += 1
    print(f"{ajoutees} heure(s) jouée(s) ajoutée(s) à l'archive")


if __name__ == "__main__":
    main()
