"""fabriquer-brume.py : la brume des mille tirages de Simplexe II (Marcel Simplexe).

Entrée : le dossier des mille épreuves du procédé simplexe (images/*.jpg, 768 × 768, tirées le 2 décembre 2026).
Sortie : brume/brume-mille-tirages.jpg, 512 × 512 en gris, que la page embarque telle quelle.

Ce que fait ce script, dans l'ordre, sans hasard :
1. chaque épreuve est passée en gris et réduite à 512 × 512 ;
2. on en calcule la moyenne et le maximum, pixel par pixel ;
3. le maximum, qui garde le grain des épreuves, est lissé par un flou gaussien de rayon 3 pixels ;
   puis moyenne et maximum sont étirés entre leurs centiles 1 et 99,7 ;
4. la brume est la moyenne, texturée par le maximum : moyenne x (0,5 + 0,5 x maximum), étirée entre ses centiles
   1 et 99,8, puis élevée à la puissance 1,15, et lissée encore par un flou gaussien de rayon 1,5 pixel ;
5. elle s'éteint en fondu vers les bords (de 0,30 à 0,48 du côté, depuis le centre, en courbe douce) ;
6. elle est enregistrée en JPEG, qualité 88.

Usage : python3 fabriquer-brume.py DOSSIER_DES_EPREUVES SORTIE.jpg
"""
import glob
import sys

import numpy as np
from PIL import Image

# Version de ce programme. Historique : 1.0.0, première version ; 1.1.0, maximum et brume lissés, qualité 88
# (la brume agrandie à l'écran ne doit plus montrer le grain des épreuves).
VERSION = "1.1.0"
COTE = 512


def etirer(a, bas, haut):
    a0, a1 = np.percentile(a, bas), np.percentile(a, haut)
    return np.clip((a - a0) / (a1 - a0), 0, 1)


def lisser(a, rayon):
    """Flou gaussien d'écart type « rayon » pixels, séparable, bords prolongés par réflexion."""
    r = int(np.ceil(3 * rayon)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / rayon) ** 2); k /= k.sum()
    for axe in (0, 1):
        b = np.pad(a, [(r, r) if i == axe else (0, 0) for i in (0, 1)], mode="reflect")
        a = sum(w * np.take(b, range(i, i + a.shape[axe]), axis=axe) for i, w in enumerate(k))
    return a


def main(dossier, sortie):
    fichiers = sorted(glob.glob(f"{dossier}/images/*.jpg"))
    if not fichiers:
        sys.exit("aucune épreuve trouvée dans " + dossier + "/images")
    somme = np.zeros((COTE, COTE)); maxi = np.zeros((COTE, COTE))
    for f in fichiers:
        g = np.asarray(Image.open(f).convert("L").resize((COTE, COTE), Image.LANCZOS), np.float64) / 255
        somme += g; maxi = np.maximum(maxi, g)
    maxi = lisser(maxi, 3)
    moy, mx = etirer(somme / len(fichiers), 1, 99.7), etirer(maxi, 1, 99.7)
    b = lisser(etirer(moy * (0.5 + 0.5 * mx), 1, 99.8) ** 1.15, 1.5)
    y, x = np.mgrid[0:COTE, 0:COTE] / (COTE - 1) - 0.5
    t = np.clip((np.hypot(x, y) - 0.30) / (0.48 - 0.30), 0, 1)
    b *= 1 - t * t * (3 - 2 * t)
    Image.fromarray((255 * b).astype(np.uint8)).save(sortie, quality=88, optimize=True)
    print(f"{len(fichiers)} épreuves fondues dans {sortie}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
