#!/usr/bin/env python3
"""Test du filtrage sur les notes d'exemple (tests/exemple). Usage : check_exemple.py <site construit> <manifeste>"""
import json, sys
from pathlib import Path

site, manifest = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
everything = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in site.rglob("*") if p.suffix in {".html", ".json", ".xml"})
errors = []
def must(cond, msg):
    if not cond: errors.append(msg)
must(manifest["lessons_done"] == [7], "la leçon 7 doit être comptée")
must(manifest["cards"] == 3, f"3 cartes attendues, {manifest['cards']} trouvées")
must(manifest["vocabulary"] == 1, "1 mot de vocabulaire attendu")
for secret in ["très personnel", "Phrase secrète", "Contenu confidentiel", "SR:!2026"]:
    must(secret not in everything, f"texte privé publié : {secret}")
must((site / "glossaire.html").is_file(), "page Glossaire absente")
must((site / "revision.html").is_file(), "page Révision absente")
must((site / "static" / "revision.js").is_file(), "script du quiz absent")
must("progress-bar" in (site / "index.html").read_text(encoding="utf-8"), "barre de progression absente")
must("flashcard" in (site / "revision.html").read_text(encoding="utf-8"), "cartes absentes de la page Révision")
if errors:
    print("❌ " + "\n❌ ".join(errors)); sys.exit(1)
print("✅ Test des notes d'exemple réussi.")
