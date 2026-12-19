#!/usr/bin/env python3
"""build_csp.py : fabrique la version livrable d'une application HTML monofichier.

Usage : python3 build_csp.py app.html [--version 1.2.0 | --incrementer] [--sortie livrable.html]
  1. met à jour la constante VERSION_APP si demandé (avant le calcul des empreintes) ;
  2. recalcule l'empreinte SHA-256 de chaque bloc <script> et de chaque bloc <style>, et réécrit
     script-src et style-src (sans 'unsafe-inline') ;
  3. affiche l'empreinte SHA-256 du fichier produit (à consigner au registre de livraison).
Sans --sortie, le fichier est modifié sur place (copie de sauvegarde .bak).
"""
import re, sys, hashlib, base64, argparse, shutil

ap = argparse.ArgumentParser()
ap.add_argument("fichier"); ap.add_argument("--version"); ap.add_argument("--incrementer", action="store_true"); ap.add_argument("--sortie")
a = ap.parse_args()
s = open(a.fichier, encoding="utf-8", newline="").read()

RV = r'(const\s+VERSION[_A-Z]*\s*=\s*["\'])(\d+)\.(\d+)\.(\d+)(["\'])'
mv = re.search(RV, s)
if a.version or a.incrementer:
    if not mv: sys.exit("Aucune constante VERSION_APP = \"x.y.z\" : ajoutez-la dans le premier bloc de script.")
    nouvelle = a.version or f"{mv.group(2)}.{mv.group(3)}.{int(mv.group(4)) + 1}"
    if not re.fullmatch(r"\d+\.\d+\.\d+", nouvelle): sys.exit("Version attendue au format x.y.z")
    s = re.sub(RV, lambda m: m.group(1) + nouvelle + m.group(5), s, count=1)
    print(f"Version : {mv.group(2)}.{mv.group(3)}.{mv.group(4)} -> {nouvelle}")

blocs = re.findall(r"<script>(.*?)</script>", s, re.S)
if re.search(r"<script\s[^>]*>", s): print("Attention : balise <script …> avec attributs non prise en compte (les scripts doivent être en <script> nu).")
H = lambda b: "'sha256-" + base64.b64encode(hashlib.sha256(b.encode()).digest()).decode() + "'"
emp = [H(b) for b in blocs]
styles = re.findall(r"<style>(.*?)</style>", s, re.S)
if re.search(r"<style\s[^>]*>", s): print("Attention : balise <style …> avec attributs non prise en compte (les styles doivent être en <style> nu).")
emp_st = [H(b) for b in styles]
corps = re.sub(r"<script>.*?</script>", "", s, flags=re.S)
n_attr = len(re.findall(r"\sstyle\s*=\s*[\"']", corps)) + len(re.findall(r"style\s*=\s*\\?[\"']", "\n".join(blocs)))
if n_attr: print(f"Attention : {n_attr} attribut(s) style= : ils seront BLOQUÉS par la CSP (style-src sans 'unsafe-inline'). Passer par des classes ou el.style.")
m = re.search(r'(<meta\s+http-equiv="Content-Security-Policy"\s+content=")([^"]*)(")', s)
if not m: sys.exit("Aucune balise CSP : partir du gabarit du skill (SEC-02).")
dirs = [d.strip() for d in m.group(2).split(";") if d.strip()]
dirs = [d for d in dirs if not d.startswith(("script-src", "style-src", "require-trusted-types-for", "trusted-types"))]
pos = 1 if dirs and dirs[0].startswith("default-src") else 0
dirs.insert(pos, "script-src " + " ".join(emp))
dirs.insert(pos + 1, "style-src " + (" ".join(emp_st) if emp_st else "'none'"))
s = s[:m.start(2)] + "; ".join(dirs) + s[m.end(2):]

dest = a.sortie or a.fichier
if not a.sortie: shutil.copyfile(a.fichier, a.fichier + ".bak")
open(dest, "w", encoding="utf-8", newline="").write(s)
print(f"{len(blocs)} bloc(s) script, {len(styles)} bloc(s) style ; script-src et style-src réécrites ({len(emp)} + {len(emp_st)} empreinte(s)).")
print(f"Fichier : {dest}\nSHA-256 : {hashlib.sha256(s.encode()).hexdigest()}")
