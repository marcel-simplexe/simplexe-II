#!/usr/bin/env python3
"""moteur.py : le flot de Simplexe II (Marcel Simplexe), calculé sur GitHub, heure par heure.

Lancé chaque heure après la collecte (collecter.py), par la tâche « heure » de GitHub Actions. Il fait tourner le flot
sur la machine de GitHub, avec les données réelles déposées dans donnees/, et écrit ce que la page jouera : tous les
visiteurs voient donc le même flot. La page joue chaque heure avec quarante-huit heures de retard sur ses données,
comme Simplexe I : l'heure jouée P lit l'heure de données P − 48 h. Le moteur calcule donc chaque heure jouée dès que
son heure de données est collectée, soit environ quarante-sept heures à l'avance.

Le flot (les mêmes règles que la page) :
- côté positif, la taille des nombres vaut 10^e, e = 6 + heures réelles écoulées depuis le dernier départ (un chiffre
  par heure) ; côté négatif, e décroît d'un chiffre par heure depuis la taille de la bascule, jusqu'à 6, où le flot
  repart côté positif (retour par zéro) ;
- chaque modification de Wikipédia arrivée depuis le calcul précédent fait sauter le flot : il repart d'un nombre de
  la taille du moment, tiré du numéro de la modification (rcid) ; sinon il suit les premiers consécutifs ;
- chaque premier est cherché par premiers.monter (crible, puis test BPSW de GMP), et le temps de calcul est mesuré ;
- l'écoute d'un entier franchi dure 0,02 + 0,18 (780 − v) / 500 secondes du logiciel, v étant la vitesse du vent
  (bornée entre 280 et 780 km/s), soit 25 fois moins en temps réel ; une note dure la distance fois cette écoute ;
- la rétroaction : la machine de GitHub ne consacre au flot qu'une part PART_MACHINE de son temps (un tiers). Sur les
  24 dernières notes, si le calcul cumulé dépasse cette part de l'écoute cumulée, le flot bascule dans les négatifs.
  Une note dont le calcul (rapporté à cette part) dépasse l'écoute de la précédente fait tenir la précédente ;
- au-delà de BUDGET_HEURE_S secondes de calcul réel pour une heure, le calcul s'arrête : la dernière note tient
  jusqu'à la fin de l'heure.

Intégrité de l'histoire. Une heure jouée calculée est publiée sur main et n'est jamais recalculée : le moteur reprend
après la dernière heure de son état (flot/moteur.json), refuse d'écrire sur un fichier d'heure qui existe déjà, et
refuse de repartir de zéro si son état manque alors qu'une histoire est déjà publiée. Un changement d'origine n'est
admis qu'avant le départ (l'histoire de l'ancienne origine, qui n'a pas encore été jouée, est alors effacée). La
fenêtre de la rétroaction (24 dernières notes), la note en suspens et le dernier premier passent d'un lancement à
l'autre dans l'état : l'intervalle entre deux lancements n'entre ni dans les mesures ni dans la bascule, puisque seul
le temps de calcul de chaque premier est mesuré. Un lancement ne commence une heure jouée que s'il lui reste de quoi
la finir au plafond de calcul (BUDGET_HEURE_S) dans la durée permise (--minutes).

Sorties (branche main) :
- flot/AAAA-MM-JJ/HH.json : les notes de l'heure jouée (au plus NOTES_MAX, prises à pas régulier quand il y en a plus ;
  pour chacune : début, côté et nombre de chiffres, n modulo 3^13, distance, p modulo 21 et 4, angle sur la spirale,
  saut, vent, rapport du calcul à la part d'écoute, premiers et derniers chiffres du premier),
  l'état du flot à la fin de l'heure, les bascules et retours par zéro de l'heure ; flot/index.json liste les heures ;
  les heures de plus de huit jours sont retirées ;
- flot/histoire.json : de quoi refaire l'histoire à l'arrivée d'un visiteur : un échantillon par heure avec son instant
  (au plus 600, éclairci en gardant un sur deux, les notes de bascule toujours gardées), toutes les bascules (instant en
  secondes depuis l'origine, taille, angle de leur premier), tous les retours par zéro ;
- flot/moteur.json : l'état du moteur, pour reprendre (dernier premier, fenêtre de la rétroaction, note en suspens) ;
- justificatifs/AAAA-MM-JJ/HH.json, pour chaque heure où le flot bascule (la page ne le lit pas) : pour chaque bascule,
  de quoi vérifier la décision après coup, saisi avant la remise à zéro de la fenêtre et hors du temps mesuré : les 24
  couples (calcul, écoute) de la fenêtre, en secondes, sans arrondi, leurs sommes, la part de la machine, le seuil, le
  rapport, la taille de la fenêtre, les versions du moteur, de premiers.py, de Python, de gmpy2 et de GMP, l'architecture,
  le système, le processeur et le nombre de processeurs accessibles, le commit exécuté et le lancement de GitHub Actions.
  Rien de personnel ni de secret : aucune variable d'environnement n'est recopiée en entier. enregistrer.py les recopie
  dans la branche « archive » ;
- dans chaque fichier d'heure, le bilan de l'heure (notes, sauts, calcul, écoute, ciel, données lues, instant du
  calcul) : enregistrer.py en tire, une fois l'heure jouée, la ligne de l'archive (branche « archive »), lue par le
  journal (journal.py).

Usage : python3 moteur.py DOSSIER_DU_DEPOT [--maintenant ISO] [--origine ISO] [--part X] [--minutes N]
"""
import argparse, gmpy2, hashlib, json, math, os, platform, random, re, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from premiers import monter, VERSION as VERSION_PREMIERS   # noqa: E402

# Version de ce programme. Historique : 1.0.0, première version ; 1.1.0, l'archive passe sur sa branche (le bilan de
# chaque heure est écrit dans le flot, enregistrer.py en tire la ligne) ; refus de réécrire une heure calculée ou de
# repartir sans état ; une heure n'est commencée que si le plafond de calcul tient dans la durée du lancement ; 1.2.0, le
# justificatif de chaque bascule (fenêtre, sommes, seuil, rapport, versions, environnement), écrit à part.
VERSION = "1.2.0"
HORLOGE = 25                 # heures du logiciel par heure réelle
EXPOSANT_DEPART = 6          # le flot part d'un million
FENETRE_RETRO = 24           # notes de la rétroaction
PART_MACHINE = 1 / 3         # part du temps de la machine de GitHub consacrée au flot
BUDGET_HEURE_S = 1500        # calcul réel au plus par heure jouée (25 minutes)
NOTES_MAX = 900              # notes écrites au plus par heure jouée
RETARD = timedelta(hours=48)
HEURE = timedelta(hours=1)
GARDE_JOURS = 8
HISTOIRE_MAX = 600
CALME_VENT = 400.0           # vent tenu quand aucune mesure n'est connue (celui de Simplexe I)
M3 = 3 ** 13


# ------------------------------------------------------------------ outils
def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def cle(t):
    return t.strftime("%Y-%m-%dT%H")


def lire_heure_iso(s):
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)


def lire_origine(depot):
    m = re.search(r'const ORIGINE = Date\.parse\("([^"]+)"\)', (Path(depot) / "index.html").read_text(encoding="utf-8"))
    if not m:
        raise SystemExit("constante ORIGINE introuvable dans index.html")
    return lire_heure_iso(m.group(1))


def ecoute(v):
    """Secondes du logiciel par entier franchi, selon le vent (borné)."""
    v = min(780.0, max(280.0, v))
    return 0.02 + 0.18 * (780 - v) / 500


# La spirale des premiers : l'angle de p est p modulo 2π, π étant calculé en entiers par la formule de Machin, comme
# dans la page (mêmes divisions tronquées), avec 225 chiffres d'avance.
_PI = {"chiffres": 0, "valeur": 0}


def _arctan_inverse(x, S):
    somme, terme, k, signe, x2 = 0, S // x, 0, 1, x * x
    while terme:
        q = terme // (2 * k + 1)
        somme += q if signe > 0 else -q
        terme //= x2; k += 1; signe = -signe
    return somme


def angle_spirale(p):
    a = abs(p); voulu = len(str(a)) + 25
    if _PI["chiffres"] < voulu:
        D = voulu + 200; S = 10 ** (D + 10)
        _PI["valeur"] = (16 * _arctan_inverse(5, S) - 4 * _arctan_inverse(239, S)) // 10 ** 10; _PI["chiffres"] = D
    D = _PI["chiffres"]; r = (a * 10 ** D) % (2 * _PI["valeur"])
    theta = (r // 10 ** (D - 12)) / 1e12
    return (2 * math.pi - theta) % (2 * math.pi) if p < 0 else theta


def impulsion(e, graine):
    """Un nombre d'environ 10^e, tiré de la graine (le numéro de la modification)."""
    rnd = random.Random(graine)
    E = int(math.floor(e)); mant = 10 ** (e - E) * (1 + rnd.random())
    if E <= 14:
        return int(mant * 10 ** E)
    return int(mant * 1e14) * 10 ** (E - 14) + rnd.randrange(10 ** (E - 14))


def graine_modif(rcid):
    return int(hashlib.sha256(f"simplexe-ii|{rcid}".encode()).hexdigest()[:16], 16)


def bouts(x):
    s = str(abs(x))
    return [s, ""] if len(s) <= 24 else [s[:10], s[-10:]]


# ------------------------------------------------------------------ les données (format de Simplexe I)
def heures_presentes(depot):
    racine = Path(depot) / "donnees"
    return sorted(f"{d.name}T{f.stem}" for d in racine.iterdir() if d.is_dir() for f in d.glob("*.json")) if racine.exists() else []


def lire_donnees(depot, k):
    """Fichier d'heure de la collecte, vérifié champ par champ (données non fiables) ; None s'il manque."""
    f = Path(depot) / "donnees" / k[:10] / f"{k[11:]}.json"
    try:
        j = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(j, dict) or j.get("v") != 1:
        return None
    nb = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    dans = lambda x: nb(x) and 0 <= x < 3600
    vent = sorted((float(x[0]), float(x[1]), x[6] if len(x) > 6 and nb(x[6]) else None) for x in j.get("vent") or []
                  if isinstance(x, list) and len(x) > 1 and dans(x[0]) and nb(x[1]) and 100 <= x[1] <= 3000)
    kp = [float(x[1]) for x in j.get("kp") or [] if isinstance(x, list) and len(x) > 1 and dans(x[0]) and nb(x[1]) and 0 <= x[1] <= 9]
    modifs = sorted((float(x[0]), int(x[1])) for x in (j.get("modifs") or [])[:60000]
                    if isinstance(x, list) and len(x) > 1 and dans(x[0]) and isinstance(x[1], int))
    return {"vent": vent, "kp": kp, "modifs": modifs}


def donnees_pour(depot, P, presentes):
    """L'heure de données de l'heure jouée P : P − 48 h, ou, si elle manque, la même heure du jour le plus récent
    présent (la règle de la page de Simplexe I)."""
    voulue = cle(P - RETARD)
    if voulue in presentes:
        return voulue, lire_donnees(depot, voulue), None
    memes = [h for h in presentes if h[11:] == voulue[11:]]
    if memes:
        return memes[-1], lire_donnees(depot, memes[-1]), f"heure de données {voulue} absente, remplacée par {memes[-1]}"
    return None, {"vent": [], "kp": [], "modifs": []}, f"heure de données {voulue} absente, aucune heure de remplacement"


# ------------------------------------------------------------------ l'état
def etat_initial(origine):
    return {"v": 1, "moteur": VERSION, "origine": iso(origine), "derniere": None,
            "signe": 1, "h0": 0.0, "h1": 0.0, "eB": 0.0, "fenetre": [], "p": None,
            "t_calc": 0.0, "t_calc_prec": -1.0, "fin_note": 0.0, "suspens": None, "vent": None,
            "force_saut": True, "totaux": {"notes": 0, "sauts": 0, "consecutifs": 0}, "bascules": [], "traversees": []}


def exposant(E, h):
    if E["signe"] > 0:
        return EXPOSANT_DEPART + (h - E["h0"])
    return max(EXPOSANT_DEPART, E["eB"] - (h - E["h1"]))


# ------------------------------------------------------------------ une heure jouée
def environnement():
    """Ce que la machine dit d'elle-même sans aide extérieure, pour le justificatif des bascules. Chaque valeur
    indisponible vaut None : rien ici ne doit empêcher le moteur de tourner. Aucune variable d'environnement n'est recopiée
    en entier ; de GitHub Actions, seuls le dépôt, le commit, la tâche, le lancement et sa tentative sont retenus."""
    def essai(f):
        try:
            return f()
        except Exception:
            return None
    def processeur():
        for ligne in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if ligne.lower().startswith("model name"):
                return ligne.split(":", 1)[1].strip()[:120]
        return platform.processor() or None
    env = {"python": essai(platform.python_version), "implementation": essai(platform.python_implementation),
           "gmpy2": essai(gmpy2.version), "gmp": essai(gmpy2.mp_version), "systeme": essai(platform.system),
           "version_systeme": essai(platform.release), "architecture": essai(platform.machine), "processeur": essai(processeur),
           "processeurs_accessibles": essai(lambda: len(os.sched_getaffinity(0))), "processeurs_machine": essai(os.cpu_count)}
    gh = {k: os.environ.get(v) for k, v in (("depot", "GITHUB_REPOSITORY"), ("commit", "GITHUB_SHA"), ("tache", "GITHUB_WORKFLOW"),
                                            ("lancement", "GITHUB_RUN_ID"), ("tentative", "GITHUB_RUN_ATTEMPT"), ("evenement", "GITHUB_EVENT_NAME"))}
    env["github_actions"] = {k: (v[:200] if v else None) for k, v in gh.items()} if any(gh.values()) else None
    return env


def jouer_heure(E, P, origine, dk, D, part, budget, env=None):
    """Fait avancer le flot sur l'heure jouée P. Rend (notes, compte, evenements)."""
    debut = (P - origine).total_seconds(); fin = debut + 3600
    mods = [(debut + s, rcid) for s, rcid in D["modifs"]]
    vents = [(debut + s, v, bz) for s, v, bz in D["vent"]]
    notes, ev = [], {"bascules": [], "traversees": [], "justificatifs": []}
    compte = {"notes": 0, "sauts": 0, "consecutifs": 0, "calcul_s": 0.0, "ecoute_s": 0.0, "chiffres_max": 0, "tenue": False}
    if E["t_calc"] < debut:                      # première heure, ou heure sans calcul : le flot reprend au début
        E["t_calc"] = max(E["t_calc"], debut); E["fin_note"] = max(E["fin_note"], debut)
    if E["suspens"] is not None and E["suspens"][0] < fin:
        notes.append(E["suspens"]); E["suspens"] = None
    reel = 0.0
    while E["suspens"] is None:
        t = E["t_calc"]
        if t >= fin:
            break
        if reel > budget:                        # la machine a épuisé son temps pour l'heure : la note tient
            compte["tenue"] = True; E["t_calc"] = fin; E["fin_note"] = fin
            break
        h = t / 3600
        e = exposant(E, h)
        if E["signe"] < 0 and e <= EXPOSANT_DEPART:              # retour par zéro : le flot repart côté positif
            E["signe"] = 1; E["h0"] = h; E["fenetre"] = []; E["force_saut"] = True; e = exposant(E, h)
            r = {"temps": round(t, 1)}; E["traversees"].append(r); ev["traversees"].append(r)
        arrivees = [m for m in mods if E["t_calc_prec"] < m[0] <= t]
        if E["force_saut"] or E["p"] is None or arrivees:
            graine = graine_modif(arrivees[-1][1]) if arrivees else graine_modif(f"depart-{round(t)}")
            n = E["signe"] * impulsion(e, graine); saut = 1
            E["force_saut"] = False; compte["sauts"] += 1
        else:
            n = int(E["p"]); saut = 0; compte["consecutifs"] += 1
        p, d, c = monter(n)
        reel += c
        vent = next((v for s, v, bz in reversed(vents) if s <= t), None)
        if vent is None:
            vent = E["vent"] if E["vent"] is not None else (vents[0][1] if vents else CALME_VENT)
        E["vent"] = vent
        ec = ecoute(vent); l = d * ec / HORLOGE
        s = max(E["fin_note"], t + c / part)
        E["fenetre"].append([c, l]); E["fenetre"] = E["fenetre"][-FENETRE_RETRO:]
        sc, sl = sum(x[0] for x in E["fenetre"]), sum(x[1] for x in E["fenetre"])
        chiffres = len(str(abs(p)))
        theta = angle_spirale(p)
        rapport = sc / (part * sl) if sl > 0 else 0.0
        # une note : début dans l'heure (s), côté × chiffres, n mod 3^13, distance, p mod 21, p mod 4, angle, saut, vent,
        # rapport du calcul à la part d'écoute (24 dernières notes), premiers et derniers chiffres de |p|
        note = [round(s - debut, 2), (1 if p > 0 else -1) * chiffres, n % M3, d, p % 21, p % 4, round(theta, 5), saut,
                round(vent), round(rapport, 3), *bouts(p)]
        if E["signe"] > 0 and p > 0 and len(E["fenetre"]) == FENETRE_RETRO and sc > part * sl:   # la bascule
            # le justificatif, saisi avant la remise à zéro de la fenêtre, hors du temps mesuré par monter() : les valeurs
            # mêmes de la comparaison, sans arrondi (json écrit les flottants de façon exacte)
            ev["justificatifs"].append({"temps": round(s, 1), "heure_jouee": cle(P), "chiffres": chiffres, "theta": round(theta, 6),
                "premier": bouts(p), "regle": "côté positif, fenêtre pleine, somme_calcul > part_machine × somme_ecoute",
                "unites": "secondes réelles ; calcul mesuré par time.perf_counter() autour de premiers.monter() ; écoute = d × temps d'écoute / 25",
                "fenetre": [[x[0], x[1]] for x in E["fenetre"]], "taille_fenetre": len(E["fenetre"]), "fenetre_requise": FENETRE_RETRO,
                "somme_calcul": sc, "somme_ecoute": sl, "part_machine": part, "seuil": part * sl, "rapport": sc / (part * sl),
                "moteur": VERSION, "premiers": VERSION_PREMIERS, "environnement": env})
            E["eB"] = e; E["signe"] = -1; E["h1"] = h; E["fenetre"] = []; E["force_saut"] = True
            r = {"temps": round(s, 1), "chiffres": chiffres, "theta": round(theta, 6)}
            E["bascules"].append(r); ev["bascules"].append(r); note.append("bascule")
        E["p"] = str(p); E["t_calc_prec"] = t; E["t_calc"] = s; E["fin_note"] = s + l
        compte["notes"] += 1; compte["calcul_s"] += c; compte["ecoute_s"] += l; compte["chiffres_max"] = max(compte["chiffres_max"], chiffres)
        if s >= fin:
            E["suspens"] = [round(s - debut - 3600, 2)] + note[1:]
        else:
            notes.append(note)
    for k in ("notes", "sauts", "consecutifs"):
        E["totaux"][k] += compte[k]
    return notes, compte, ev


def eclaircir(notes, nmax):
    if len(notes) <= nmax:
        return notes, 1
    pas = math.ceil(len(notes) / nmax)
    return [x for i, x in enumerate(notes) if i % pas == 0 or x[-1] == "bascule"], pas


# ------------------------------------------------------------------ programme
def main():
    ap = argparse.ArgumentParser(description="Fait tourner le flot de Simplexe II sur les données du dépôt.")
    ap.add_argument("depot")
    ap.add_argument("--maintenant", help="instant présent (ISO, UTC), pour les essais")
    ap.add_argument("--origine", help="remplace l'origine lue dans index.html (essais)")
    ap.add_argument("--part", type=float, default=PART_MACHINE, help="part de la machine (essais)")
    ap.add_argument("--minutes", type=float, default=44, help="durée au plus de ce lancement : une heure jouée n'est commencée que si elle peut finir avant")
    a = ap.parse_args()
    depot = Path(a.depot); t_lancement = time.time()
    origine = lire_heure_iso(a.origine) if a.origine else lire_origine(depot)
    maintenant = lire_heure_iso(a.maintenant) if a.maintenant else datetime.now(timezone.utc)
    declenchement = "manuel" if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" else "horaire"
    flot = depot / "flot"; flot.mkdir(exist_ok=True)
    fm = flot / "moteur.json"
    publiees = sorted(f for d in flot.iterdir() if d.is_dir() for f in d.glob("*.json"))
    if not fm.exists() and (publiees or (flot / "histoire.json").exists()):
        raise SystemExit("état du moteur (flot/moteur.json) absent alors qu'une histoire est publiée : refus de la recommencer")
    E = json.loads(fm.read_text(encoding="utf-8")) if fm.exists() else etat_initial(origine)
    if E.get("origine") != iso(origine):
        ancienne = lire_heure_iso(E["origine"])
        if maintenant >= min(ancienne, origine):
            raise SystemExit(f"l'origine a changé ({E['origine']} → {iso(origine)}) alors que le flot est parti : refus de réécrire l'histoire")
        print("l'origine a changé avant le départ : l'histoire calculée pour l'ancienne origine, jamais jouée, est effacée")
        for f in publiees + sorted((depot / "justificatifs").glob("*/*.json")):
            f.unlink()
        for d in [d for d in (depot / "justificatifs").glob("*") if d.is_dir()]:
            d.rmdir()
        for d in [d for d in flot.iterdir() if d.is_dir()]:
            d.rmdir()
        for f in ("histoire.json", "index.json"):
            (flot / f).unlink(missing_ok=True)
        E = etat_initial(origine)
    fh = flot / "histoire.json"
    H = json.loads(fh.read_text(encoding="utf-8")) if fh.exists() and E["derniere"] else {"v": 1, "origine": iso(origine), "echantillons": []}
    presentes = heures_presentes(depot)
    if not presentes:
        print("aucune heure de données : rien à calculer"); return
    limite = lire_heure_iso(presentes[-1] + ":00:00Z") + RETARD          # la dernière heure jouable
    P = lire_heure_iso(E["derniere"] + ":00:00Z") + HEURE if E["derniere"] else origine.replace(minute=0, second=0, microsecond=0)
    faites = 0
    env = environnement()
    while P <= limite and time.time() - t_lancement + BUDGET_HEURE_S <= a.minutes * 60:
        dk, D, erreur = donnees_pour(depot, P, presentes)
        if D is None:
            D = {"vent": [], "kp": [], "modifs": []}; erreur = f"heure de données {dk} illisible"
        fichier = flot / P.strftime("%Y-%m-%d") / P.strftime("%H.json")
        if fichier.exists():
            raise SystemExit(f"{fichier} existe déjà alors que l'état du moteur s'arrête avant : refus de le réécrire")
        fj = depot / "justificatifs" / P.strftime("%Y-%m-%d") / P.strftime("%H.json")
        if fj.exists():
            raise SystemExit(f"{fj} existe déjà alors que l'état du moteur s'arrête avant : refus de le réécrire")
        notes, compte, ev = jouer_heure(E, P, origine, dk, D, a.part, BUDGET_HEURE_S, env)
        if ev["justificatifs"]:
            fj.parent.mkdir(parents=True, exist_ok=True)
            fj.write_text(json.dumps({"v": 1, "heure": cle(P), "origine": iso(origine), "calcule": iso(datetime.now(timezone.utc)),
                                      "bascules": ev["justificatifs"]}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        gardees, pas = eclaircir(notes, NOTES_MAX)
        fichier.parent.mkdir(parents=True, exist_ok=True)
        # le bilan de l'heure : enregistrer.py en tire la ligne de l'archive, une fois l'heure jouée
        bilan = {"notes": compte["notes"], "sauts": compte["sauts"], "consecutifs": compte["consecutifs"], "modifs": len(D["modifs"]),
                 "chiffres_max": compte["chiffres_max"], "signe": E["signe"], "calcul_s": round(compte["calcul_s"], 3),
                 "ecoute_s": round(compte["ecoute_s"], 3), "part_machine": round(a.part, 6),
                 "kp_max": max(D["kp"]) if D["kp"] else None, "vent_max": round(max(v for _, v, _ in D["vent"])) if D["vent"] else None,
                 "donnees": dk, "tenue": compte["tenue"], "declenchement": declenchement, "calcule": iso(datetime.now(timezone.utc))}
        if erreur:
            bilan["erreur"] = erreur
        fichier.write_text(json.dumps({"v": 1, "heure": cle(P), "donnees": dk, "part": round(a.part, 6), "horloge": HORLOGE,
                                       "pas": pas, "total": compte["notes"], "tenue": compte["tenue"], "notes": gardees,
                                       "signe": E["signe"], "bascules": ev["bascules"], "traversees": ev["traversees"],
                                       "bilan": bilan, "moteur": f"moteur.py {VERSION}"}, separators=(",", ":")), encoding="utf-8")
        # un échantillon par heure pour l'histoire, avec son instant (heures réelles depuis l'origine), et chaque note de bascule
        debut_h = (P - origine).total_seconds() / 3600
        if gardees:
            H["echantillons"].append([round(debut_h + gardees[0][0] / 3600, 4), gardees[0]])
        for x in notes:
            if x[-1] == "bascule" and x is not (gardees[0] if gardees else None):
                H["echantillons"].append([round(debut_h + x[0] / 3600, 4), x])
        if len(H["echantillons"]) > HISTOIRE_MAX:
            H["echantillons"] = [x for i, x in enumerate(H["echantillons"]) if i % 2 == 0 or x[1][-1] == "bascule"]
        E["derniere"] = cle(P); faites += 1
        print(f"{cle(P)} : {compte['notes']} notes ({len(gardees)} écrites), {compte['sauts']} sauts, {compte['chiffres_max']} chiffres, "
              f"calcul {compte['calcul_s']:.1f} s, côté {'positif' if E['signe'] > 0 else 'négatif'}"
              + (f", BASCULE à {ev['bascules'][0]['chiffres']} chiffres" if ev["bascules"] else "") + (", retour par zéro" if ev["traversees"] else "")
              + (f" ; {erreur}" if erreur else ""))
        P += HEURE
    H["bascules"] = E["bascules"]; H["traversees"] = E["traversees"]; H["derniere"] = E["derniere"]
    fh.write_text(json.dumps(H, separators=(",", ":")), encoding="utf-8")
    fm.write_text(json.dumps(E, separators=(",", ":")), encoding="utf-8")
    # ménage et index
    seuil = (maintenant - timedelta(days=GARDE_JOURS)).strftime("%Y-%m-%d")
    for racine in (flot, depot / "justificatifs"):
        for d in sorted(racine.iterdir()) if racine.exists() else []:
            if d.is_dir() and d.name < seuil:
                for f in d.glob("*.json"):
                    f.unlink()
                d.rmdir()
    heures = sorted(f"{d.name}T{f.stem}" for d in flot.iterdir() if d.is_dir() for f in d.glob("*.json"))
    (flot / "index.json").write_text(json.dumps({"v": 1, "heures": heures, "origine": iso(origine)}, separators=(",", ":")), encoding="utf-8")
    print(f"{faites} heure(s) jouée(s) calculée(s) ; {len(heures)} heures dans flot/")


if __name__ == "__main__":
    main()
