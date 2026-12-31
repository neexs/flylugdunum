#!/bin/sh
# Copie dans $1 les seuls fichiers nécessaires pour jouer en ligne.
set -e
mkdir -p "$1"; cp -r lyon-vol/. "$1/"; cd "$1"
rm -rf Lancer.cmd serveur.py __pycache__ batiments/masque_*.png
for m in murs_1 murs_2 toits sol monuments marquages places facades bordures batiments; do rm -f "batiments/$m.glb"; done
