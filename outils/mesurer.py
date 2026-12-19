"""mesurer.py : l'essai du seuil de Simplexe II, sur la machine même qui calculera le logiciel.

Pour plusieurs tailles de nombres, il mesure ce que coûte au moteur chaque entier franchi : crible de fenêtres
entières, puis test BPSW de tous les survivants, exactement le travail du flot quand il monte. Le temps passé
à chaque taille est borné, quelle que soit la machine.

Il ajuste ensuite une loi de puissance (coût = a x chiffres^b) et en déduit, pour trois tempos, la taille à
laquelle la machine calculerait plus lentement qu'elle ne joue : le seuil de la rétroaction. L'horloge du logiciel
avance de HORLOGE heures par heure réelle : le temps réel d'écoute d'un entier est le tempo divisé par HORLOGE.

Usage : python3 mesurer.py [--tailles 1000,2000,...] [--secondes 240] [--sortie mesures.json]
Le résumé est écrit aussi dans $GITHUB_STEP_SUMMARY quand il existe (page de la tâche sur GitHub).
"""
import argparse
import json
import math
import os
import platform
import random
import time

import gmpy2

from premiers import FENETRE, crible

# Version de ce programme. Historique : 1.0.0, première version ; 1.1.0, tempos de 0,02 à 0,2 seconde du logiciel par entier.
VERSION = "1.1.0"
HORLOGE = 25                                                         # heures du logiciel par heure réelle

TEMPOS = {"vent fort": 0.02, "tempo moyen": 0.1, "vent faible": 0.2}   # secondes du logiciel par entier


def processeur():
    try:
        for ligne in open("/proc/cpuinfo", encoding="utf-8"):
            if ligne.startswith("model name"):
                return ligne.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "inconnu"


def cout_par_entier(chiffres, secondes, alea):
    """Secondes de calcul par entier franchi, à cette taille (fenêtres entières, temps borné)."""
    entiers, ecoule, debut = 0, 0.0, time.perf_counter()
    while time.perf_counter() - debut < secondes or entiers == 0:
        lo = alea.randrange(10 ** (chiffres - 1), 10 ** chiffres)
        t = time.perf_counter()
        libre = crible(lo, FENETRE)
        for k in range(FENETRE):
            if libre[k]:
                gmpy2.is_bpsw_prp(gmpy2.mpz(lo + k))
        ecoule += time.perf_counter() - t
        entiers += FENETRE
    return ecoule / entiers, entiers


def ajuster(points):
    """Moindres carrés sur log(coût) = log(a) + b log(chiffres)."""
    xs = [math.log(c) for c, _ in points]
    ys = [math.log(v) for _, v in points]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return math.exp(my - b * mx), b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tailles", default="500,1000,2000,3000,4000,6000,8000")
    ap.add_argument("--secondes", type=float, default=240)
    ap.add_argument("--sortie", default="mesures.json")
    arg = ap.parse_args()
    alea = random.Random(1858)
    tailles = [int(x) for x in arg.tailles.split(",")]
    points = []
    for c in tailles:
        cout, n = cout_par_entier(c, arg.secondes, alea)
        points.append((c, cout))
        print(f"{c:>6} chiffres : {cout * 1000:8.2f} ms par entier ({n} entiers)", flush=True)
    a, b = ajuster(points)
    seuils = {nom: round((s / HORLOGE / a) ** (1 / b)) for nom, s in TEMPOS.items()}
    res = {"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "processeur": processeur(),
           "python": platform.python_version(), "gmp": gmpy2.mp_version(), "fenetre": FENETRE,
           "mesures": [{"chiffres": c, "secondes_par_entier": v} for c, v in points],
           "loi": {"a": a, "b": b}, "horloge": HORLOGE, "version": VERSION, "seuils_chiffres": seuils}
    with open(arg.sortie, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lignes = [f"## Essai du seuil — {res['processeur']}", "",
              "| Chiffres | ms par entier franchi |", "|---:|---:|"]
    lignes += [f"| {c} | {v * 1000:.2f} |" for c, v in points]
    lignes += ["", f"Loi ajustée : coût ≈ {a:.3g} × chiffres^{b:.2f} secondes par entier.", "",
               "| Tempo | Écoute réelle par entier | Seuil estimé (chiffres) |", "|---|---:|---:|"]
    lignes += [f"| {nom} | {1000 * TEMPOS[nom] / HORLOGE:.1f} ms | {seuils[nom]:,} |".replace(",", " ") for nom in TEMPOS]
    texte = "\n".join(lignes) + "\n"
    print(texte)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(texte)


if __name__ == "__main__":
    main()
