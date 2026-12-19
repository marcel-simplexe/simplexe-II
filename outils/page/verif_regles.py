#!/usr/bin/env python3
"""verif_regles.py : contrôle des règles SEC-01 à SEC-13, UI-01 et UI-02 sur une application HTML monofichier.

Usage : python3 verif_regles.py app.html [--precedent ancienne_version.html]
Signale les écarts (ÉCART), les points à relire (À VÉRIFIER) et les règles respectées (OK).
Ne bloque jamais : code de sortie 0, sauf fichier illisible (2).
"""
import re, sys, hashlib, base64, argparse

ap = argparse.ArgumentParser()
ap.add_argument("fichier"); ap.add_argument("--precedent")
a = ap.parse_args()
try:
    s = open(a.fichier, encoding="utf-8", newline="").read()
except Exception as e:
    print(f"Fichier illisible : {e}"); sys.exit(2)

lignes = s.split("\n")
def _blanc(m): return re.sub(r"[^\n]", " ", m.group(0))
masque = re.sub(r"<!--.*?-->", _blanc, s, flags=re.S)
masque = re.sub(r"/\*.*?\*/", _blanc, masque, flags=re.S)
masque = re.sub(r"(^|[\s;{}(,])//[^\n]*", lambda m: m.group(1) + " " * (len(m.group(0)) - len(m.group(1))), masque, flags=re.M)
lignes_m = masque.split("\n")
res = []  # (règle, statut, message)
def R(regle, statut, msg): res.append((regle, statut, msg))
def num(pos): return s.count("\n", 0, pos) + 1

blocs = [(m.group(1), m.start(1)) for m in re.finditer(r"<script>(.*?)</script>", s, re.S)]
externes = re.findall(r"<script[^>]*\bsrc=", s)
code = "\n".join(b for b, _ in blocs)

# ---------- SEC-02 : CSP stricte, empreintes à jour ----------
m = re.search(r'<meta\s+http-equiv="Content-Security-Policy"\s+content="([^"]*)"', s)
if not m:
    R("SEC-02", "ÉCART", "aucune CSP (<meta http-equiv=\"Content-Security-Policy\">)")
else:
    csp = m.group(1)
    dirs = {d.strip().split(" ")[0]: d.strip() for d in csp.split(";") if d.strip()}
    for d in ["default-src", "connect-src", "form-action", "base-uri", "object-src"]:
        if d not in dirs: R("SEC-02", "ÉCART", f"directive {d} absente de la CSP")
    ss = dirs.get("script-src", "")
    if "'unsafe-inline'" in ss: R("SEC-02", "ÉCART", "script-src autorise 'unsafe-inline' (un gestionnaire injecté s'exécuterait)")
    if "'unsafe-eval'" in ss: R("SEC-02", "ÉCART", "script-src autorise 'unsafe-eval'")
    if "connect-src 'none'" not in csp and "connect-src" in dirs: R("SEC-08", "À VÉRIFIER", f"connect-src n'est pas 'none' : {dirs['connect-src']}")
    decl = set(re.findall(r"'sha256-([^']+)'", ss))
    if decl or "'unsafe-inline'" not in ss:
        manq = []
        for b, p in blocs:
            h = base64.b64encode(hashlib.sha256(b.encode()).digest()).decode()
            if h not in decl: manq.append(num(p))
        if manq: R("SEC-02", "ÉCART", f"{len(manq)} bloc(s) script sans empreinte valide dans la CSP (lignes {', '.join(map(str, manq))}) : le navigateur les REFUSE. Lancer build_csp.py")
        else: R("SEC-02", "OK", f"{len(blocs)} bloc(s) script, toutes les empreintes CSP concordent")
        orph = len(decl) - len(blocs) + len(manq)
        if orph > 0: R("SEC-02", "À VÉRIFIER", f"{orph} empreinte(s) de la CSP ne correspondent à aucun bloc (résidus)")
    st_src = dirs.get("style-src", "")
    styles_blocs = [(m2.group(1), m2.start(1)) for m2 in re.finditer(r"<style>(.*?)</style>", s, re.S)]
    if "'unsafe-inline'" in st_src: R("SEC-02", "ÉCART", "style-src autorise 'unsafe-inline' : passer par des empreintes de blocs <style> (build_csp.py)")
    else:
        decl_st = set(re.findall(r"'sha256-([^']+)'", st_src))
        manq_st = [num(p) for b, p in styles_blocs if base64.b64encode(hashlib.sha256(b.encode()).digest()).decode() not in decl_st]
        if manq_st: R("SEC-02", "ÉCART", f"{len(manq_st)} bloc(s) <style> sans empreinte dans style-src (lignes {', '.join(map(str, manq_st))}) : styles ignorés. Lancer build_csp.py")
        elif styles_blocs: R("SEC-02", "OK", f"{len(styles_blocs)} bloc(s) <style> autorisé(s) par empreinte, sans 'unsafe-inline'")
    if "require-trusted-types-for" in csp:
        R("SEC-03", "ÉCART", "Trusted Types exigé : sans politique utilisée partout, l'appli casse sous Chrome/Edge ; règle SEC-03 : ne pas l'utiliser")
    else:
        R("SEC-03", "OK", "pas de Trusted Types déclaré")
if externes: R("SEC-08", "ÉCART", f"{len(externes)} script(s) externe(s) (src=) : dépendance non autorisée")
corps_html = re.sub(r"<script>.*?</script>", "", s, flags=re.S)
gest = re.findall(r"<[^>]+\son[a-z]+\s*=", corps_html)
if gest: R("SEC-02", "ÉCART", f"{len(gest)} attribut(s) on*= dans le balisage : incompatibles avec une CSP sans 'unsafe-inline'")
if re.search(r'(href|src)\s*=\s*["\']\s*javascript:', s, re.I): R("SEC-08", "ÉCART", "URL javascript: dans le balisage")

attr_style = [i + 1 for i, l in enumerate(lignes_m) if re.search(r"(?<![.\w-])style\s*=\s*\\?[\"']", l) and not re.search(r"<meta|http-equiv", l)]
if attr_style: R("SEC-02", "ÉCART", f"{len(attr_style)} attribut(s) style= (bloqués sans 'unsafe-inline') : lignes {', '.join(map(str, attr_style[:12]))}{' …' if len(attr_style) > 12 else ''} ; utiliser des classes ou el.style.propriété en JavaScript")
set_style = [i + 1 for i, l in enumerate(lignes_m) if re.search(r"setAttribute\(\s*[\"'`]style[\"'`]", l)]
if set_style: R("SEC-02", "ÉCART", f"setAttribute(\"style\") : lignes {', '.join(map(str, set_style))} (bloqué par la CSP ; utiliser el.style.propriété)")
refus = [i + 1 for i, l in enumerate(lignes_m) if re.search(r"/[^/\n]*(<\\?/?script|\bon\\w|onerror|onload|javascript:)[^/\n]*/[gimsuy]*", l, re.I)]
if refus: R("SEC-01", "ÉCART", f"filtrage du HTML par liste de refus (expression régulière visant script / on* / javascript:) : lignes {', '.join(map(str, refus))} ; remplacer par assainir() (DOMParser + reconstruction par liste d'autorisation)")
if "DOMParser" in code:
    R("SEC-01", "À VÉRIFIER" if not re.search(r"function\s+assainir\s*\(", code) else "OK", "DOMParser présent" + (" via assainir() : HTML riche reconstruit par liste d'autorisation" if re.search(r"function\s+assainir\s*\(", code) else " : vérifier que le résultat est RECONSTRUIT par liste d'autorisation, jamais réinjecté tel quel"))

# ---------- SEC-08 : réseau, code dynamique, ressources externes ----------
def cherche(regle, motif, quoi, statut="ÉCART"):
    hits = [i + 1 for i, l in enumerate(lignes_m) if re.search(motif, l)]
    if hits: R(regle, statut, f"{quoi} : lignes {', '.join(map(str, hits[:12]))}{' …' if len(hits) > 12 else ''}")
    return hits
n1 = cherche("SEC-08", r"\bfetch\(|XMLHttpRequest|new WebSocket|sendBeacon|new EventSource|\bimport\(", "appel réseau")
n2 = cherche("SEC-08", r"\beval\(|new Function\(|setTimeout\(\s*[\"'`]|setInterval\(\s*[\"'`]", "code dynamique (eval / new Function / timer en chaîne)")
n3 = cherche("SEC-08", r'(src|href)\s*=\s*["\']https?://|url\(\s*["\']?https?://|@import', "ressource externe (http, @import)")
if not (n1 or n2 or n3): R("SEC-08", "OK", "aucun appel réseau, aucun eval, aucune ressource externe")
cherche("SEC-09", r"localStorage|sessionStorage|indexedDB|document\.cookie", "stockage navigateur (données sensibles ? à justifier)", "À VÉRIFIER")
cherche("SEC-10", r"Math\.random", "Math.random (interdit pour graines, jetons, identifiants : crypto.getRandomValues)", "À VÉRIFIER")

# ---------- SEC-01 : échappement ----------
if not re.search(r"function\s+esc\s*\(", code):
    R("SEC-01", "ÉCART", "aucune fonction esc() : l'échappement HTML n'est pas centralisé")
else:
    corps = re.search(r"function\s+esc\s*\([^)]*\)\s*\{(.*?)\n\}", code, re.S)
    txt = corps.group(1) if corps else ""
    if not all(x in txt for x in ["&amp;", "&lt;", "&gt;", "&quot;", "&#39;"]):
        R("SEC-01", "ÉCART", "esc() ne couvre pas les 5 caractères & < > \" '")
    else:
        R("SEC-01", "OK", "esc() couvre & < > \" '")
sinks = [i + 1 for i, l in enumerate(lignes_m) if re.search(r"\.innerHTML\s*[+]?=|outerHTML\s*=|insertAdjacentHTML|document\.write", l)]
R("SEC-01", "À VÉRIFIER", f"{len(sinks)} point(s) d'injection HTML (innerHTML…) : chacun doit être marqué [AUDIT:SINK] ou n'insérer que du HTML échappé")
# interpolations de texte libre non échappées
RISQUE = r"\.\s*(nom|name|lib|libelle|label|titre|title|commentaire|comment|description|texte|text|message|detail|justification|phrase|valeur|value)\b"
def libre_non_echappe(expr):
    e = expr.strip()
    if re.match(r"\(?[A-Z][A-Z0-9_]+\b", e): return False      # table de constantes (libellés fixes)
    if re.match(r"\w+\(", e): return False                     # appel qui renvoie du HTML construit ailleurs
    return bool(re.search(RISQUE, e)) and "esc(" not in e
def args(txt):
    """Découpe les arguments d'un appel au premier niveau (gère (), [], {}, chaînes et gabarits)."""
    out, cur, prof, q, i = [], "", 0, None, 0
    while i < len(txt):
        c = txt[i]
        if q:
            cur += c
            if c == "\\" and i + 1 < len(txt): cur += txt[i + 1]; i += 2; continue
            if c == q: q = None
        elif c in "\"'`": q = c; cur += c
        elif c in "([{": prof += 1; cur += c
        elif c in ")]}":
            if prof == 0: out.append(cur); return out
            prof -= 1; cur += c
        elif c == "," and prof == 0: out.append(cur); cur = ""
        else: cur += c
        i += 1
    out.append(cur); return out
# a) fonctions « HTML brut » : un paramètre est interpolé sans esc() dans un gabarit qui contient une balise
bruts = {}
def _helper(nom, params, corps):
    params = [p.strip().split("=")[0].strip() for p in params.split(",")]
    for gab in re.findall(r"`[^`]*`", corps or ""):
        if not re.search(r"<[a-zA-Z]", gab): continue
        for k, p in enumerate(params):
            if p and re.search(r"\$\{\s*" + re.escape(p) + r"\s*\}", gab): bruts.setdefault(nom, set()).add(k)
for m in re.finditer(r"(?:const|let)\s+(\w+)\s*=\s*\(([^)]*)\)\s*=>\s*(`[^\n]*)", masque): _helper(m.group(1), m.group(2), m.group(3))
for m in re.finditer(r"function\s+(\w+)\s*\(([^)]*)\)\s*\{([^\n]*(?:\n(?!\}).*){0,25})", masque): _helper(m.group(1), m.group(2), m.group(3))
ecarts, revoir = [], []
for i, l in enumerate(lignes_m):
    # b) gabarit HTML direct : ${texte libre} sans esc()
    for gab in re.findall(r"`[^`]*`", l):
        if re.search(r"<[a-zA-Z/]", gab):
            for e in re.findall(r"\$\{([^{}]*)\}", gab):
                if libre_non_echappe(e): ecarts.append(f"{i+1}: ${{{e.strip()[:45]}}}")
    # c) appel d'une fonction « HTML brut » avec du texte libre non échappé à la position injectée
    for nom, pos in bruts.items():
        for m in re.finditer(r"\b" + nom + r"\(", l):
            a_ = args(l[m.end():])
            for k in pos:
                if k < len(a_) and any(libre_non_echappe(e) for e in re.findall(r"\$\{([^{}]*)\}", a_[k])) or (k < len(a_) and libre_non_echappe(a_[k]) and "`" not in a_[k]):
                    ecarts.append(f"{i+1}: argument {k+1} de {nom}() inséré tel quel")
ecarts = sorted(set(ecarts), key=lambda x: int(x.split(":")[0]))
if bruts: R("SEC-01", "À VÉRIFIER", f"fonction(s) qui insèrent un paramètre sans l'échapper : {', '.join(sorted(bruts))} ; tout appel doit leur passer du HTML déjà échappé")
if ecarts: R("SEC-01", "ÉCART", f"{len(ecarts)} texte(s) libre(s) inséré(s) dans du HTML sans esc() : " + " | ".join(ecarts[:8]) + (" …" if len(ecarts) > 8 else ""))
else: R("SEC-01", "OK", "aucun texte libre non échappé détecté dans les gabarits HTML (analyse heuristique)")

# ---------- SEC-04 : CSV ----------
if re.search(r"text/csv|\.csv[`\"']", code):
    if re.search(r"\^\[=\+\\?-@", code) or re.search(r"\^\[=\+\\-@", code):
        R("SEC-04", "OK", "export CSV avec neutralisation des formules (= + - @)")
    else:
        R("SEC-04", "ÉCART", "export CSV sans neutralisation des cellules commençant par = + - @")

# ---------- SEC-05 : bornes ----------
if re.search(r"\.files\b|dataTransfer|FileReader|arrayBuffer\(\)|\.text\(\)", code):
    if re.search(r"\.size\s*>", code): R("SEC-05", "OK", "taille des fichiers lus contrôlée (.size >)")
    else: R("SEC-05", "ÉCART", "fichiers lus sans contrôle de taille (.size)")
    if "DecompressionStream" in code:
        R("SEC-05", "À VÉRIFIER", "décompression présente : vérifier un compteur d'octets décompressés plafonné (bombe ZIP)")
if re.search(r"JSON\.parse\(", code):
    nj = len(re.findall(r"JSON\.parse\(", code))
    R("SEC-05", "À VÉRIFIER", f"{nj} JSON.parse : chaque import doit valider format, version, types et tailles (liste blanche)")

# ---------- SEC-07 : version ----------
mv = re.search(r"const\s+VERSION[_A-Z]*\s*=\s*[\"'](\d+\.\d+\.\d+)[\"']", s)
if not mv: R("SEC-07", "ÉCART", "aucune constante VERSION_APP = \"x.y.z\"")
else:
    R("SEC-07", "OK", f"version {mv.group(1)}")
    if a.precedent:
        p = open(a.precedent, encoding="utf-8", newline="").read()
        mp = re.search(r"const\s+VERSION[_A-Z]*\s*=\s*[\"'](\d+\.\d+\.\d+)[\"']", p)
        norm = lambda t: re.sub(r"\r", "", t)
        if mp and mp.group(1) == mv.group(1) and norm(p) != norm(s):
            R("SEC-07", "ÉCART", f"contenu modifié mais version inchangée ({mv.group(1)}) : un bilan ne permettra pas de savoir quelle version l'a produit")

# ---------- UI-02 : version à côté du nom ----------
if mv:
    v = mv.group(1)
    fichier = a.fichier.replace("\\", "/").split("/")[-1]
    manques = []
    if not re.search(r"[_ -]v?" + re.escape(v) + r"\.html?$", fichier): manques.append(f"nom du fichier (attendu Nom_{v}.html)")
    titre = re.search(r"<title>([^<]*)</title>", s)
    if not ((titre and v in titre.group(1)) or re.search(r"document\.title\s*=[^;\n]*VERSION", code)): manques.append("titre de l'onglet")
    if not re.search(r"(textContent|innerText)\s*=[^;\n]*VERSION|\btext\s*:[^\n]*VERSION", code): manques.append("affichage à l'écran")
    if manques: R("UI-02", "ÉCART", "version absente à côté du nom : " + ", ".join(manques))
    else: R("UI-02", "OK", f"version {v} : nom du fichier, onglet, écran")
    R("UI-02", "À VÉRIFIER", "documents produits : relire un exemplaire, la version doit suivre le nom")
else: R("UI-02", "ÉCART", "aucune version à afficher")

# ---------- SEC-11 : tout export chiffré ----------
def _nombre(expr):
    expr = expr.replace("_", "").strip()
    if not re.fullmatch(r"[\d\s*]+", expr): return None
    v = 1
    for t in expr.split("*"): v *= int(t)
    return v
lc = masque.split("\n")
sorties = [i for i, l in enumerate(lc) if re.search(r"\btelecharger\(", l) and not re.search(r"function\s+telecharger", l)]
libres, sans = [], []
for i in sorties:
    if re.search(r"await\s+(chiffrer|zipChiffre)\(", lc[i]): continue
    if "function exporterSansDonnees" in "\n".join(lc[max(0, i - 3):i + 1]): continue
    libres.append(i + 1)
for i, l in enumerate(lc):
    if re.search(r"\bexporterSansDonnees\(", l) and not re.search(r"function\s+exporterSansDonnees", l):
        (sans if "[AUDIT:SANS-DONNEES]" in "\n".join(lignes[max(0, i - 2):i]) else libres).append(i + 1)
autres = [i + 1 for i, l in enumerate(lc) if re.search(r"window\.print\(|\bprint\(\)|clipboard\.write|showSaveFilePicker|msSaveBlob", l)]
nd = len(re.findall(r"\.download\s*=", masque))
if sorties or autres or nd:
    manques = []
    if libres: manques.append("sortie sans chiffrement ou sans justification, lignes " + ", ".join(map(str, libres)))
    if autres: manques.append("chemin de sortie non chiffrable (impression, presse-papiers…), lignes " + ", ".join(map(str, autres)))
    if nd > 1: manques.append("plusieurs liens de téléchargement : tout doit passer par telecharger()")
    for nom, mini in (("pbkdf2Iterations", 600000), ("mdpMin", 12), ("mdpZipMin", 16)):
        if nom == "pbkdf2Iterations" and "chiffrer(" not in code: continue
        if nom == "mdpMin" and "chiffrer(" not in code: continue
        v = re.search(r"\b" + nom + r"\s*:\s*([\d_\s*]+)", code)
        if not v or (_nombre(v.group(1)) or 0) < mini: manques.append(f"LIMITES.{nom} absent ou inférieur à {mini}")
    if "zipChiffre(" in code and "8ea2b7ca516745bfeafc49904b496089" not in code: manques.append("autotest FIPS-197 absent")
    if manques: R("SEC-11", "ÉCART", " ; ".join(manques))
    else: R("SEC-11", "OK", "toutes les sorties détectées passent par chiffrer() ou zipChiffre() (analyse heuristique)")
    if sans: R("SEC-11", "À VÉRIFIER", "export(s) en clair déclarés sans données, à relire et porter au registre : lignes " + ", ".join(map(str, sans)))

# ---------- SEC-11 : saisie du mot de passe (champ vert, œil) ----------
if re.search(r"type\s*[=:]\s*[\"']password", s):
    css = "".join(re.findall(r"<style[^>]*>(.*?)</style>", s, re.S))
    manques = []
    if "::-ms-reveal" not in css: manques.append("œil natif d'Edge non masqué (::-ms-reveal)")
    if not re.search(r"\.type\s*=[^;\n]*[\"']text[\"']", code): manques.append("pas de bouton œil")
    if ".valide" not in css: manques.append("pas de champ vert (classe valide)")
    if manques: R("SEC-11", "ÉCART", "saisie du mot de passe : " + ", ".join(manques))
    R("SEC-11", "À VÉRIFIER", "œil et champ vert à essayer : masqué à l'ouverture, remasqué en quittant le champ, vert seulement si accepté")

# ---------- SEC-12 : SHA-256 ----------
maison = re.search(r"0x428a2f98|1116352408", code, re.I)
if maison:
    if "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" in code and re.search(r"autotestSha256\(", code):
        R("SEC-12", "OK", "SHA-256 maison avec autotest sur les vecteurs NIST au démarrage")
    else:
        R("SEC-12", "ÉCART", f"SHA-256 maison (ligne {num(s.find(maison.group(0)))}) sans autotest NIST : utiliser crypto.subtle.digest, ou ajouter autotestSha256() (annexe du skill)")
elif "crypto.subtle.digest" in code: R("SEC-12", "OK", "empreintes par crypto.subtle.digest (API du navigateur)")

# ---------- SEC-13 : verrouillage d'inactivité ----------
if re.search(r"\.files\b|dataTransfer|FileReader", code):
    m3 = re.search(r"inactiviteMs\s*:\s*([\d_\s*]+)", code)
    delai = _nombre(m3.group(1)) if m3 else None
    if not delai: R("SEC-13", "ÉCART", "aucun verrouillage d'inactivité (LIMITES.inactiviteMs) alors que l'outil affiche des données chargées")
    elif delai > 600000: R("SEC-13", "ÉCART", f"verrouillage d'inactivité trop tardif : {delai // 60000} min (10 au plus)")
    elif ".inert" not in code: R("SEC-13", "À VÉRIFIER", "délai d'inactivité défini mais contenu non rendu inerte (.inert) pendant le verrouillage")
    else: R("SEC-13", "OK", f"verrouillage après {delai // 60000} min d'inactivité, contenu masqué et inerte")

# ---------- UI-01 : interface claire ----------
def _lum(hexa):
    h = hexa.lstrip("#")
    if len(h) in (3, 4): h = "".join(c * 2 for c in h[:3])
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
styles = "\n".join(re.findall(r"<style>(.*?)</style>", s, re.S))
if re.search(r'<meta\s+name="color-scheme"\s+content="only light"', s) and re.search(r"color-scheme\s*:\s*only\s+light", styles):
    R("UI-01", "OK", "thème clair imposé (meta et CSS color-scheme: only light)")
else:
    R("UI-01", "ÉCART", "thème clair non verrouillé : ajouter <meta name=\"color-scheme\" content=\"only light\"> et :root{color-scheme:only light} (sans « only », le mode sombre forcé d'Edge/Chrome assombrit la page)")
if re.search(r"prefers-color-scheme\s*:\s*dark", styles + code): R("UI-01", "ÉCART", "règle prefers-color-scheme: dark présente : l'interface basculerait en sombre")
fonds = re.findall(r"(?:^|[}\s])(?:html|body|:root|main)\s*\{[^}]*?background(?:-color)?\s*:\s*(#[0-9a-fA-F]{3,8})", styles)
fonds += re.findall(r"--(?:bg|fond|background|panel)\s*:\s*(#[0-9a-fA-F]{3,8})", styles)
sombres = [f for f in fonds if _lum(f) < 0.5]
if sombres: R("UI-01", "ÉCART", f"fond principal sombre : {', '.join(sorted(set(sombres)))} (luminance < 0,5)")
elif fonds: R("UI-01", "OK", f"fond principal clair : {', '.join(sorted(set(fonds)))}")

# ---------- COM : commentaires de revue ----------
guide = "GUIDE DE LECTURE" in s[:20000]
marq = len(re.findall(r"\[AUDIT:(SEC|ENTREE|SINK|INTEGRITE|LIMITE)\]", s))
R("COM-01", "OK" if guide else "ÉCART", "guide de lecture en tête de fichier" + ("" if guide else " absent"))
nl = len(lignes)
if marq == 0: R("COM-02", "ÉCART", "aucun marqueur [AUDIT:…]")
else:
    R("COM-02", "OK" if marq * 400 >= nl else "À VÉRIFIER", f"{marq} marqueur(s) [AUDIT:…] pour {nl} lignes" + ("" if marq * 400 >= nl else " (peu : chaque entrée, sink et contrôle doit être marqué)"))
nsink_marques = len(re.findall(r"\[AUDIT:SINK\]", s))
if sinks and nsink_marques == 0: R("COM-02", "ÉCART", "des innerHTML existent mais aucun [AUDIT:SINK]")

# ---------- rapport ----------
ordre = {"ÉCART": 0, "À VÉRIFIER": 1, "OK": 2}
res.sort(key=lambda r: (ordre[r[1]], r[0]))
print(f"Contrôle des règles : {a.fichier} ({nl} lignes, {len(blocs)} bloc(s) script)\n")
for regle, st, msg in res: print(f"[{st:10}] {regle}  {msg}")
ne = sum(1 for r in res if r[1] == "ÉCART"); nv = sum(1 for r in res if r[1] == "À VÉRIFIER")
print(f"\nBilan : {ne} écart(s), {nv} point(s) à vérifier, {sum(1 for r in res if r[1]=='OK')} règle(s) respectée(s).")
print("Les écarts doivent être corrigés ou justifiés dans le registre de livraison.")
