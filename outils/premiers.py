"""premiers.py : le moteur du flot de Simplexe II (Marcel Simplexe).

Le flot monte toujours d'entier en entier, comme le compteur d'une machine. Côté positif, il s'éloigne de zéro ;
côté négatif, il remonte vers zéro. Il s'arrête sur le premier nombre premier qu'il rencontre (au signe près :
-p est premier quand p l'est). Ce nombre devient une note ; la distance parcourue fait sa durée.

La recherche avance par fenêtres : un crible par les petits premiers écarte presque tous les entiers de la
fenêtre, puis un test BPSW examine les survivants. Le temps réellement passé est mesuré : c'est la matière de
la rétroaction.

La rétroaction : la machine bascule quand elle calcule durablement plus lentement qu'elle ne joue, c'est-à-dire
quand, sur les dernières notes, le temps de calcul cumulé dépasse la durée cumulée des notes (distance x temps
d'écoute par entier). Le cumul évite qu'un à-coup isolé de la machine fasse basculer le flot.

Les premiers trouvés sont « premiers probables » au sens BPSW : aucun contre-exemple n'est connu.
"""
import time

import gmpy2

# Version de ce programme. Historique : 1.0.0, première version ; 1.1.0, crible et fenêtre proportionnés à la taille
# du nombre, comme dans la page (un petit nombre ne paie pas le crible d'un grand).
VERSION = "1.1.0"

FENETRE = 4096
BORNE_CRIBLE = 1 << 16


def _petits_premiers(borne):
    vu = bytearray([1]) * (borne + 1)
    vu[0:2] = b"\x00\x00"
    for i in range(2, int(borne ** .5) + 1):
        if vu[i]:
            vu[i * i::i] = bytearray(len(vu[i * i::i]))
    return [i for i in range(3, borne + 1) if vu[i]]          # 2 est traité à part (les pairs)


PETITS = _petits_premiers(BORNE_CRIBLE)


def reglage(a):
    """Borne du crible et fenêtre selon la taille de a, comme la fonction reglage() de la page."""
    bits = int(a).bit_length()
    borne = min(BORNE_CRIBLE, max(64, 4 * bits))
    fen = 64
    while fen < 2 * bits * 0.6931 and fen < FENETRE:
        fen *= 2
    return borne, fen


def crible(lo, taille, borne=BORNE_CRIBLE):
    """Marque 1 les entiers de [lo, lo + taille) qui n'ont aucun petit facteur jusqu'à borne (lo >= 2)."""
    libre = bytearray([1]) * taille
    for k in range(lo & 1, taille, 2):                         # les pairs
        if lo + k != 2:
            libre[k] = 0
    lo_m = gmpy2.mpz(lo)
    for p in PETITS:
        if p > borne:
            break
        r = int((-lo_m) % p)
        if p >= lo:                                            # ne pas rayer p lui-même
            r += p
        if r < taille:
            libre[r::p] = bytearray(len(libre[r::p]))
    return libre


def _premier_dans(debut, pas, fen=FENETRE, borne=BORNE_CRIBLE):
    """Cherche dans [debut, debut + fen) en valeur absolue, dans le sens pas (+1 : en s'éloignant de zéro,
    -1 : en s'en approchant). Rend la valeur absolue du premier trouvé, ou None."""
    lo = debut if pas > 0 else debut - fen + 1                 # intervalle [lo, lo + fen)
    if lo < 2:
        lo = 2
    taille = (debut - lo + 1) if pas < 0 else fen
    if taille <= 0:
        return None
    libre = crible(lo, taille, borne)
    ordre = range(taille) if pas > 0 else range(taille - 1, -1, -1)
    for k in ordre:
        if libre[k]:
            n = gmpy2.mpz(lo + k)
            if gmpy2.is_bpsw_prp(n):
                return int(n)
    return None


def monter(n):
    """Fait monter le flot depuis l'entier n (signé), d'un entier au moins, jusqu'au premier rencontré.
    Rend (premier signé, distance parcourue, secondes de calcul)."""
    t0 = time.perf_counter()
    if n >= 0:                                                 # s'éloigner de zéro
        a, pas = n + 1, +1
    else:                                                      # remonter vers zéro : |n| décroît
        a, pas = -n - 1, -1
    while True:
        if pas < 0 and a < 2:                                  # le flot a traversé zéro (-1, 0, 1) : 2 l'attend
            premier = 2
            break
        borne, fen = reglage(a)
        p = _premier_dans(a, pas, fen, borne)
        if p is not None:
            premier = p if pas > 0 else -p
            break
        a += pas * fen
    return premier, abs(premier - n), time.perf_counter() - t0


def bascule(calculs, distances, ecoute_par_entier):
    """La rétroaction : vrai si, sur les notes données (en pratique les 24 dernières), le temps de calcul cumulé
    dépasse la durée cumulée des notes. calculs en secondes, distances en entiers franchis."""
    return sum(calculs) > sum(distances) * ecoute_par_entier
