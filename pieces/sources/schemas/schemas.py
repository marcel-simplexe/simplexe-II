"""schemas.py : les schémas de la pièce II de Simplexe II (Marcel Simplexe) (SVG sobres, convertis en PDF pour XeLaTeX).

Usage : python3 schemas.py DOSSIER   (écrit DOSSIER/*.svg ; rsvg-convert -f pdf en fait les PDF)
Convention, celle des schémas de Simplexe I : fond gris clair = donnée externe ; tirets = sans donnée externe ;
trait plein = calcul. Trois schémas : le trajet des données, le fonctionnement courant, la bascule.
"""
# Version de ce programme. Historique : 1.0.0, première version ; 1.1.0, le trajet des données réelles (schéma 1) ;
# le fonctionnement courant et la bascule décrivent les données réelles et la machine de GitHub ; 1.2.0, la bascule
# montre que ses mesures sont archivées.
VERSION = "1.2.0"
import sys
from pathlib import Path
from PIL import ImageFont

POLICE = Path(__file__).resolve().parents[1] / "fonts" / "EBGaramond-Regular.ttf"
POLICE_I = Path(__file__).resolve().parents[1] / "fonts" / "EBGaramond-Italic.ttf"
ENCRE, TRAIT, PALE, EXT = "#222", "#555", "#888", "#E9EBEF"
W = 560


def largeur(t, taille, ital=False):
    return ImageFont.truetype(str(POLICE_I if ital else POLICE), 100).getlength(t) * taille / 100


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class S:
    def __init__(self, h):
        self.h, self.o = h, []

    def texte(self, x, y, t, taille=9.5, ancre="start", ital=False, couleur=ENCRE, maxl=None):
        if maxl is not None:
            assert largeur(t, taille, ital) <= maxl + 0.5, f"trop long ({largeur(t, taille, ital):.0f} > {maxl}) : {t}"
        st = ' font-style="italic"' if ital else ""
        self.o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{taille}" text-anchor="{ancre}" fill="{couleur}"{st}>{esc(t)}</text>')

    def boite(self, x, y, w, h, titre, lignes=(), sorte="calcul", centre=True):
        fill = EXT if sorte == "externe" else "none"
        dash = ' stroke-dasharray="3 2"' if sorte == "interne" else ""
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{fill}" stroke="{TRAIT}" stroke-width="0.7"{dash}/>')
        cx = x + w / 2 if centre else x + 7
        an = "middle" if centre else "start"
        n = 1 + len(lignes)
        y0 = y + h / 2 - (n - 1) * 6.2 + 3.6
        self.texte(cx, y0, titre, 10.5, an, maxl=w - 10)
        for i, l in enumerate(lignes):
            self.texte(cx, y0 + 12.4 * (i + 1) - 0.6, l, 8.8, an, ital=True, couleur="#444", maxl=w - 10)

    def fleche(self, pts, pointe=True, pale=False):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        m = ' marker-end="url(#p)"' if pointe else ""
        self.o.append(f'<path d="{d}" fill="none" stroke="{PALE if pale else TRAIT}" stroke-width="0.7"{m}/>')

    def ligne(self, x1, y1, x2, y2, c=PALE, w=0.5, dash=""):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{da}/>')

    def legende(self, y, sortes=("externe", "calcul", "interne")):
        x = 10
        noms = {"externe": "donnée externe", "calcul": "calcul", "interne": "sans donnée externe"}
        for sorte, t in ((k, noms[k]) for k in sortes):
            fill = EXT if sorte == "externe" else "none"
            dash = ' stroke-dasharray="3 2"' if sorte == "interne" else ""
            self.o.append(f'<rect x="{x}" y="{y - 7}" width="14" height="9" rx="1.5" fill="{fill}" stroke="{TRAIT}" stroke-width="0.7"{dash}/>')
            self.texte(x + 19, y, t, 8.8, ital=True, couleur="#444")
            x += 19 + largeur(t, 8.8, True) + 22

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}" '
                f'font-family="EB Garamond, Garamond, serif">\n'
                f'<defs><marker id="p" viewBox="0 0 8 8" refX="7.5" refY="4" markerWidth="6" markerHeight="6" orient="auto">'
                f'<path d="M0,0.8 L7.5,4 L0,7.2" fill="none" stroke="{TRAIT}" stroke-width="1"/></marker></defs>\n'
                + "\n".join(self.o) + "\n</svg>\n")


# ------------------------------------------------------------------ 1. le trajet des données
def trajet():
    s = S(0)
    s.boite(10, 14, 118, 62, "NOAA SWPC", ["vent solaire mesuré en L1", "(v, Bz) ; Kp"], "externe")
    s.boite(10, 96, 118, 62, "Wikipédia en français", ["modifications d'articles", "de l'heure achevée"], "externe")
    s.boite(150, 30, 112, 112, "Collecte horaire", ["GitHub Actions,", "collecter.py, la collecte", "de Simplexe I ; mesures", "datées de leur arrivée"])
    s.boite(282, 14, 84, 62, "donnees/", ["un fichier par", "heure UTC"])
    s.boite(282, 96, 84, 62, "Moteur", ["moteur.py ; mesure", "son temps de calcul"])
    s.boite(386, 14, 76, 62, "flot/", ["notes, histoire,", "état de reprise"])
    s.boite(386, 96, 76, 62, "branche archive", ["une ligne par", "heure jouée"])
    s.boite(482, 14, 70, 62, "La page", ["restitue", "l'heure jouée"])
    s.boite(482, 96, 70, 62, "Le journal", ["pièce III,", "chaque nuit"])
    s.fleche([(128, 45), (150, 66)]); s.fleche([(128, 127), (150, 106)])
    s.fleche([(262, 66), (282, 45)])
    s.fleche([(324, 76), (324, 96)])
    s.fleche([(366, 120), (376, 120), (376, 45), (386, 45)])
    s.fleche([(424, 76), (424, 96)])
    s.fleche([(462, 45), (482, 45)]); s.fleche([(462, 127), (482, 127)])
    s.fleche([(366, 32), (374, 32), (374, 8), (517, 8), (517, 14)], pale=True)
    s.texte(446, 5, "le ciel d'avant-hier", 8.2, "middle", ital=True, couleur="#444")
    y = 200
    s.ligne(20, y, 545, y, TRAIT, 0.7)
    for x, h1, h2 in ((60, "t", "la mesure, la modification"), (206, "t + 1 h, ou plus", "collecte ; rattrapage sur 72 h"),
                      (340, "t + 1 h, ou plus", "calcul de l'heure jouée t + 48 h"), (504, "t + 48 h", "joué dans la page")):
        s.ligne(x, y - 4, x, y + 4, TRAIT, 0.7)
        s.texte(x, y - 9, h1, 9.5, "middle")
        s.texte(x, y + 16, h2, 8.8, "middle", ital=True, couleur="#444")
    s.legende(248, ("externe", "calcul"))
    s.o = ['<g transform="translate(0 12)">'] + s.o + ["</g>"]   # place pour le libellé du haut
    s.h = 270
    return s.svg()


# ------------------------------------------------------------------ 2. le fonctionnement courant
LIGNES_NOAA = [
    ("vitesse du vent v", ["dislocation des chambres (× 0,75 à 1,25),", "et par elle la torsion ; cadence des notes"], ["durée des notes ; temps", "d'écoute de la rétroaction"]),
    ("Bz", ["—"], ["mode de la vielle, en miroir", "dans les négatifs"]),
    ("Kp", ["—"], ["chien de la vielle", "quand Kp atteint 5"]),
]
LIGNES_WIKI = [
    ("chaque modification", ["un saut : le flot repart d'un nombre neuf,", "posé ailleurs dans le triangle"], ["la suite des premiers", "consécutifs est rompue"], "environ 1 000 par heure"),
]


def courant():
    xD, wD, xI, wI, xS, wS = 34, 128, 186, 222, 432, 120
    rangs = [(d, i, so, None, "noaa") for d, i, so in LIGNES_NOAA] + [(d, i, so, sous, "wiki") for d, i, so, sous in LIGNES_WIKI]
    hauteurs = [26 if (len(i) == 1 and len(so) == 1 and not sous) else 34 for d, i, so, sous, g in rangs]
    y = 36
    s = S(0)
    s.texte(xD + wD / 2, 22, "Donnée", 10.5, "middle"); s.texte(xI + 2, 22, "Dans l'image", 10.5); s.texte(xS + 2, 22, "Dans le son", 10.5)
    ys = {}
    for k, ((d, img, son, sous, g), h) in enumerate(zip(rangs, hauteurs)):
        if k == len(LIGNES_NOAA):
            y += 10
        ys.setdefault(g, [y, y])
        s.boite(xD, y + 2, wD, h - 4, d, [sous] if sous else [], "externe")
        cy = y + h / 2
        s.fleche([(xD + wD, cy), (xI - 4, cy)])
        for x0, w, ls in ((xI, wI, img), (xS, wS, son)):
            y0 = cy - (len(ls) - 1) * 5.6 + 3.2
            for j, l in enumerate(ls):
                s.texte(x0 + 2, y0 + 11.2 * j, l, 9.3, maxl=w - 4, couleur=PALE if l == "—" else ENCRE)
        y += h
        ys[g][1] = y
        s.ligne(xD, y, W - 8, y, "#DDD", 0.5)
    s.ligne(xS - 10, 30, xS - 10, y, "#DDD", 0.5)
    for g, nom in (("noaa", "NOAA SWPC"), ("wiki", "Wikipédia")):
        a, b = ys[g]; m = (a + b) / 2
        s.o.append(f'<text x="14" y="{m:.1f}" font-size="9.5" text-anchor="middle" fill="{ENCRE}" font-style="italic" transform="rotate(-90 14 {m:.1f})">{nom}</text>')
        s.ligne(22, a + 3, 22, b - 3, PALE, 0.6)
    y += 14
    s.boite(xD, y, W - 8 - xD, 52, "Sans donnée externe", ["les premiers et leur taille (un chiffre par heure réelle) ; leur note, leur place dans le triangle 3-adique ;",
                                                           "la spirale des premiers ; la nuit et le solide de l'heure du logiciel ; la brume des mille tirages ;",
                                                           "l'âge ; le temps de calcul de la machine de GitHub ; l'inclinaison de l'appareil"], "interne")
    y += 52 + 22
    s.legende(y, ("externe", "interne"))
    s.h = y + 10
    return s.svg()


# ------------------------------------------------------------------ 3. la bascule, l'effondrement de Simplexe II
def bascule():
    s = S(0)
    s.boite(10, 14, 150, 50, "NOAA SWPC", ["vitesse du vent v"], "externe")
    s.boite(10, 84, 150, 50, "L'horloge", ["un chiffre de plus par", "heure réelle (côté positif)"], "interne")
    s.boite(10, 154, 150, 50, "La machine de GitHub", ["temps mesuré de chaque", "recherche de premier"], "interne")
    s.boite(10, 224, 150, 50, "Wikipédia", ["chaque modification : un saut"], "externe")
    s.boite(186, 14, 138, 50, "Temps d'écoute", ["0,02 + 0,18 (780 − v) / 500 s", "par entier franchi"])
    s.boite(186, 84, 138, 50, "Taille des nombres", ["le coût d'un entier croît", "avec elle"])
    s.boite(186, 154, 138, 50, "Temps de calcul", ["par entier franchi"])
    s.boite(186, 238, 138, 58, "Calcul > écoute / 3 ?", ["cumulés sur les 24 dernières", "notes ; côté positif"])
    s.fleche([(160, 39), (186, 39)]); s.fleche([(160, 109), (186, 109)]); s.fleche([(160, 179), (186, 179)])
    s.fleche([(255, 134), (255, 154)])
    s.fleche([(255, 204), (255, 238)])
    s.fleche([(324, 39), (340, 39), (340, 267), (324, 267)])
    s.fleche([(160, 249), (172, 249), (172, 262), (186, 262)], pale=True)
    s.texte(10, 288, "relance une recherche, sans effet sur le rapport :", 8.6, ital=True, couleur="#444")
    s.texte(10, 299, "calcul et écoute portent sur les mêmes entiers", 8.6, ital=True, couleur="#444")
    # la taille du flot, sans échelle
    gx, gy, gw, gh = 372, 34, 176, 140
    s.ligne(gx, gy + gh / 2, gx + gw, gy + gh / 2, "#CCC", 0.5)
    s.ligne(gx, gy, gx, gy + gh, TRAIT, 0.6)
    s.texte(gx - 4, gy + gh / 2 + 3, "0", 8.8, "end")
    s.texte(gx, gy - 20, "taille du flot (signée), sans échelle", 8.8, ital=True, couleur="#444")
    m = gy + gh / 2; H = gh / 2 - 8
    pts = [(0, 0), (0.3, 1), (0.3, -1), (0.6, 0), (0.85, 0.83), (0.85, -0.83), (1, -0.33)]
    s.o.append('<path d="M' + " L".join(f"{gx + gw * x:.1f},{m - H * v:.1f}" for x, v in pts) + f'" fill="none" stroke="{ENCRE}" stroke-width="1"/>')
    for x, v, t in ((0.3, 1, "bascule"), (0.85, 0.83, "bascule")):
        s.texte(gx + gw * x, m - H * v - 5, t, 8.6, "middle", ital=True, couleur="#444")
    s.texte(gx + gw * 0.6, m + 13, "retour par zéro", 8.6, "middle", ital=True, couleur="#444")
    s.texte(gx + gw / 2, gy + gh + 12, "temps", 8.8, "middle", ital=True, couleur="#444")
    # la bascule et ce qu'elle laisse
    s.boite(352, 252, 120, 52, "Bascule", ["le flot passe dans les négatifs ;", "ses 24 mesures sont archivées"])
    s.fleche([(324, 280), (352, 280)])
    ys = 360
    sorties = [("Descente", ["un chiffre de moins", "par heure réelle"]),
               ("Retour par zéro", ["à un million : le flot", "repart côté positif"]),
               ("Vielle", ["profil négatif, en do,", "sombre ; mode en miroir"]),
               ("Tableau", ["figure en miroir, flamme", "froide, torsion inversée"]),
               ("Bras fossile", ["à l'angle du premier ;", "pâlit, ne disparaît pas"])]
    xs = [8, 118, 228, 338, 448]
    s.ligne(412, 296, 412, ys - 12, TRAIT, 0.7); s.ligne(xs[0] + 52, ys - 12, xs[4] + 52, ys - 12, TRAIT, 0.7)
    for x, (t, l) in zip(xs, sorties):
        s.fleche([(x + 52, ys - 12), (x + 52, ys)])
        s.boite(x, ys, 104, 52, t, l)
    s.texte(10, 322, "Le vent fixe le temps d'écoute, donc le seuil ;", 9.3, ital=True, couleur="#444")
    s.texte(10, 334, "la machine, par son temps de calcul, déclenche.", 9.3, ital=True, couleur="#444")
    y = ys + 52 + 24
    s.legende(y)
    s.h = y + 10
    return s.svg()


if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for nom, f in (("schema-1-trajet", trajet), ("schema-2-courant", courant), ("schema-3-bascule", bascule)):
        (d / f"{nom}.svg").write_text(f(), encoding="utf-8")
        print(nom)
