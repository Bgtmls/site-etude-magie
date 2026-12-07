#!/usr/bin/env python3
"""Prépare le contenu du site à partir du dossier « Etude magie » du coffre.

Usage : python3 scripts/prepare.py <dossier source "Etude magie"> <dossier content/> <manifeste.json>

Ce script n'utilise que la bibliothèque standard de Python (aucune installation).
Il :
  1. copie uniquement les notes .md autorisées (jamais les images ni les .base) ;
  2. retire ce qui est privé (sections « Mes résultats », commentaires <!--SR:...-->) ;
  3. transforme les cartes « Question::Réponse » en cartes retournables (HTML + CSS) ;
  4. remplace les liens vers des notes non publiées par du texte simple ;
  5. génère la page d'accueil (tableau de bord + progression), le Glossaire et la page Révision ;
  6. écrit un manifeste (liste de ce qui a été exclu) que scripts/verify.py utilise
     pour vérifier le site construit ;
  7. si la variable d'environnement MAGIE_PASSWORD existe (secret GitHub), ajoute ce mot de passe
     à CHAQUE page : le module encrypted-pages de Quartz les chiffre toutes (site protégé).

Les conventions sont décrites dans CLAUDE.md.
"""

from __future__ import annotations

import html
import json
import re
import os
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# Réglages : ce qui ne doit jamais être publié
# ---------------------------------------------------------------------------

# Dossiers exclus (n'importe où dans le chemin)
EXCLUDED_DIRS = {"Modèles", "Modeles", "Bases", "Pièces jointes", "Pieces jointes", "_fit"}
# Titres de sections retirées (avec tout leur contenu, jusqu'au titre suivant de même niveau ou plus haut)
PRIVATE_HEADINGS = ("mes résultats", "mes resultats", "privé", "prive")
# Valeurs de la propriété « publier » qui empêchent la publication
FALSE_VALUES = {"false", "non", "no", "faux", "0"}

TOTAL_LESSONS = 100
HOME_SOURCE = "00 Tableau de bord"  # devient la page d'accueil (index.md)

# Pages générées : nom de fichier (sans .md) -> titre affiché
GENERATED = {"Glossaire": "Glossaire", "Revision": "Révision"}

TYPE_LABELS = {
    "leçon": ("Leçon", "lecon"),
    "vocabulaire": ("Vocabulaire", "vocabulaire"),
    "source": ("Source", "source"),
    "personne": ("Personne", "personne"),
    "référence": ("Référence", "reference"),
    "livre": ("Livre", "livre"),
    "guide": ("Guide", "guide"),
}

SR_COMMENT = re.compile(r"[ \t]*(?<!`)<!--\s*SR:.*?-->", re.DOTALL)  # pas dans du `code`
WIKILINK = re.compile(r"(!?)\[\[([^\]\|#]*)(#[^\]\|]*)?(?:\|([^\]]*))?\]\]")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
CARD_LINE = re.compile(r"^(?!\s*[-*>|#])(.+?)(?<!:):{2}(?!:)(.+)$")
FLASHCARD_TAG_LINE = re.compile(r"^\s*#flashcards(/\S*)?\s*$")


def norm(name: str) -> str:
    """Clé de comparaison : minuscules, sans accents, espaces simplifiés."""
    s = unicodedata.normalize("NFKD", name)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def sort_key(name: str) -> str:
    return norm(name)


# ---------------------------------------------------------------------------
# Lecture des notes
# ---------------------------------------------------------------------------


@dataclass
class Note:
    src: Path
    rel: Path  # chemin relatif dans le dossier source
    frontmatter: str  # texte brut entre les ---
    body: str
    props: dict = field(default_factory=dict)
    title: str = ""
    removed_snippets: list = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.rel.stem

    @property
    def type(self) -> str:
        return str(self.props.get("type", "")).strip().lower()


def split_frontmatter(text: str) -> tuple[str, str]:
    text = text.lstrip("﻿")
    if text.startswith("---"):
        m = re.match(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|$)", text, re.DOTALL)
        if m:
            return m.group(1), text[m.end():]
    return "", text


def parse_props(fm: str) -> dict:
    """Lecture simple des propriétés de premier niveau (suffisant pour type, publier, question…)."""
    props: dict = {}
    for line in fm.splitlines():
        m = re.match(r"^([^\s:#][^:]*):\s*(.*)$", line)
        if not m:
            continue
        key, value = m.group(1).strip(), m.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        props[key] = value
    return props


def is_excluded_path(rel: Path) -> bool:
    for part in rel.parts:
        if part.startswith(".") or part in EXCLUDED_DIRS:
            return True
    return False


def load_notes(src_root: Path) -> tuple[list[Note], list[str], list[str]]:
    """Retourne (notes publiables, notes exclues, fichiers non-notes ignorés)."""
    published, excluded_notes, ignored_files = [], [], []
    for path in sorted(src_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(src_root)
        if path.suffix.lower() != ".md":
            ignored_files.append(str(rel))  # images, .base, .canvas… jamais copiés
            continue
        if is_excluded_path(rel):
            excluded_notes.append(str(rel))
            continue
        fm, body = split_frontmatter(path.read_text(encoding="utf-8"))
        props = parse_props(fm)
        if str(props.get("publier", "")).strip().lower() in FALSE_VALUES:
            excluded_notes.append(str(rel))
            continue
        published.append(Note(src=path, rel=rel, frontmatter=fm, body=body, props=props))
    return published, excluded_notes, ignored_files


# ---------------------------------------------------------------------------
# Nettoyage
# ---------------------------------------------------------------------------


def remove_private_sections(note: Note) -> None:
    lines = note.body.split("\n")
    out, skip_level = [], 0
    for line in lines:
        m = HEADING.match(line)
        if m:
            level = len(m.group(1))
            if skip_level and level <= skip_level:
                skip_level = 0
            if not skip_level and norm(m.group(2)).startswith(PRIVATE_HEADINGS):
                skip_level = level
                note.removed_snippets.append(m.group(2).strip())
                continue
        if skip_level:
            text = line.strip()
            if len(text) >= 8:
                note.removed_snippets.append(text)
            continue
        out.append(line)
    note.body = "\n".join(out)


def extract_title(note: Note) -> None:
    """Le premier titre de niveau 1 devient le titre de la page (évite un titre en double)."""
    lines = note.body.split("\n")
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        m = HEADING.match(line)
        if m and len(m.group(1)) == 1:
            note.title = m.group(2).strip()
            del lines[i]
            note.body = "\n".join(lines)
        break
    if not note.title:
        note.title = note.props.get("title") or note.name


class LinkFixer:
    """Garde les liens vers les notes publiées, transforme les autres en texte simple."""

    def __init__(self, names: list[str]):
        self.by_norm = {norm(n): n for n in names}
        self.by_norm[norm(HOME_SOURCE)] = "index"
        for fname, title in GENERATED.items():
            self.by_norm[norm(fname)] = fname
            self.by_norm[norm(title)] = fname
        self.dropped: set[str] = set()

    def resolve(self, target: str) -> str | None:
        base = target.strip().split("/")[-1]
        if base.lower().endswith(".md"):
            base = base[:-3]
        return self.by_norm.get(norm(base))

    def fix(self, text: str, in_frontmatter: bool = False) -> str:
        def repl(m: re.Match) -> str:
            bang, target, anchor, alias = m.group(1), m.group(2), m.group(3) or "", m.group(4)
            sep = "|"
            if target.endswith("\\"):  # lien avec alias dans un tableau : [[Note\\|texte]]
                target, sep = target[:-1], "\\|"
            if anchor.endswith("\\"):
                anchor, sep = anchor[:-1], "\\|"
            label = (alias or target.split("/")[-1]).strip()
            ext = Path(target.strip()).suffix.lower()
            if bang and ext and ext != ".md":
                if ext == ".base":
                    return self.base_embed(target)
                self.dropped.add(target.strip())
                return "*(Illustration du livre non publiée : droit d'auteur.)*"
            resolved = self.resolve(target) if target.strip() else None
            if resolved is None:
                if target.strip():
                    self.dropped.add(target.strip())
                return label
            if bang:
                return f"![[{resolved}{anchor}]]"
            shown = alias if alias is not None else (target.strip() if resolved != "index" else "Tableau de bord")
            if in_frontmatter:
                # dans les propriétés : texte simple (Quartz ne les affiche pas comme liens)
                return shown
            return f"[[{resolved}{anchor}{sep}{shown}]]" if (alias is not None or resolved != target.strip()) else f"[[{resolved}{anchor}]]"

        return WIKILINK.sub(repl, text)

    # Les vues Obsidian « Bases » ne sont pas publiées : on les remplace par un équivalent.
    def base_embed(self, target: str) -> str:
        name = norm(Path(target).stem)
        if name.startswith("lecon"):
            return "<!--AUTO-LESSONS-->"
        if name.startswith("glossaire"):
            return "→ Voir le [[Glossaire]] (généré automatiquement à partir des notes de vocabulaire)."
        return ""


# ---------------------------------------------------------------------------
# Cartes de révision
# ---------------------------------------------------------------------------


def inline_md_to_html(text: str, fixer: LinkFixer) -> str:
    """Mini-conversion pour l'intérieur des cartes (gras, italique, liens → texte)."""
    text = WIKILINK.sub(lambda m: (m.group(4) or m.group(2).split("/")[-1]).strip(), text)
    text = html.escape(text.strip(), quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return text


def card_html(question: str, answer: str, fixer: LinkFixer, source: str = "") -> str:
    q, a = inline_md_to_html(question, fixer), inline_md_to_html(answer, fixer)
    src = f' data-source="{html.escape(source)}"' if source else ""
    return (
        f'<label class="flashcard"{src}>'
        '<input type="checkbox" class="flashcard-toggle" aria-label="Retourner la carte">'
        '<span class="flashcard-inner">'
        f'<span class="flashcard-face flashcard-front"><span class="flashcard-label">Question</span><span class="flashcard-text">{q}</span><span class="flashcard-hint">Touchez pour retourner</span></span>'
        f'<span class="flashcard-face flashcard-back"><span class="flashcard-label">Réponse</span><span class="flashcard-text">{a}</span></span>'
        "</span></label>"
    )


def transform_cards(note: Note, fixer: LinkFixer) -> list[tuple[str, str]]:
    """Dans la section « Cartes de révision », remplace les lignes Q::R par des cartes."""
    lines = note.body.split("\n")
    out, cards, in_section, section_level, pending = [], [], False, 0, []

    def flush():
        if pending:
            out.append('<div class="flashcards">' + "".join(card_html(q, a, fixer) for q, a in pending) + "</div>")
            out.append("")
            pending.clear()

    for line in lines:
        m = HEADING.match(line)
        if m:
            level = len(m.group(1))
            if in_section and level <= section_level:
                flush()
                in_section = False
            if norm(m.group(2)).startswith("cartes de revision"):
                in_section, section_level = True, level
            out.append(line)
            continue
        if in_section:
            if FLASHCARD_TAG_LINE.match(line):
                continue
            cm = CARD_LINE.match(line.strip())
            if cm and cm.group(1).strip() and cm.group(2).strip():
                q, a = cm.group(1).strip(), cm.group(2).strip()
                pending.append((q, a))
                cards.append((q, a))
                continue
            if not line.strip():
                continue
            flush()
        out.append(line)
    flush()
    note.body = "\n".join(out)
    return cards


# ---------------------------------------------------------------------------
# Pages générées
# ---------------------------------------------------------------------------


def badge_html(note: Note) -> str:
    t = note.type
    label, cls = TYPE_LABELS.get(t, (t.capitalize(), re.sub(r"[^a-z]", "", norm(t)) or "autre"))
    if not t:
        return ""
    parts = [f'<span class="type-badge type-{cls}">{html.escape(label)}</span>']
    if t == "leçon" and str(note.props.get("question", "")).strip():
        parts.append(f'<span class="type-badge type-numero">Question {html.escape(str(note.props["question"]).strip())} / {TOTAL_LESSONS}</span>')
    return '<p class="type-badges">' + " ".join(parts) + "</p>\n\n"


def lesson_number(note: Note) -> int | None:
    try:
        return int(str(note.props.get("question", "")).strip())
    except ValueError:
        return None


def lessons_table(lessons: list[Note]) -> str:
    rows = ["| N° | Leçon | Date |", "|---|---|---|"]
    for n in lessons:
        rows.append(f"| {lesson_number(n)} | [[{n.name}]] | {n.props.get('date', '')} |")
    return "\n".join(rows)


def progress_html(done: list[int]) -> str:
    count = len(done)
    pct = round(count * 100 / TOTAL_LESSONS, 1)
    cells = []
    for i in range(1, TOTAL_LESSONS + 1):
        cls = "done" if i in done else "todo"
        cells.append(f'<span class="progress-cell {cls}" title="Question {i}">{i}</span>')
    return (
        '<div class="progress-block">'
        f'<p class="progress-title"><strong>{count}</strong> leçon{"s" if count > 1 else ""} étudiée{"s" if count > 1 else ""} sur {TOTAL_LESSONS}</p>'
        f'<div class="progress-bar" role="progressbar" aria-valuemin="0" aria-valuemax="{TOTAL_LESSONS}" aria-valuenow="{count}" aria-label="Progression">'
        f'<div class="progress-fill" style="width:{pct}%"></div></div>'
        f'<p class="progress-pct">{pct:g} %</p>'
        f'<div class="progress-grid" aria-hidden="true">{"".join(cells)}</div>'
        "</div>"
    )


def short_definition(note: Note) -> str:
    """Le premier paragraphe de « ## Définition courte », sinon le premier paragraphe de la note."""
    lines = note.body.split("\n")

    def paragraph_from(start: int) -> str:
        para = []
        for line in lines[start:]:
            s = line.strip()
            if HEADING.match(s) or (not s and para):
                break
            if not s or s.startswith(("|", "![", "<", ">")):
                if para:
                    break
                continue
            para.append(s)
        return " ".join(para)

    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if m and norm(m.group(2)).startswith("definition"):
            text = paragraph_from(i + 1)
            if text:
                return text
    return paragraph_from(0)


# Mot de passe du site (secret GitHub MAGIE_PASSWORD). Vide = site non protégé (test sur notes d'exemple).
PASSWORD = os.environ.get("MAGIE_PASSWORD", "")
PAGES_WRITTEN: list[str] = []
WATCHED: list[str] = []  # extraits qui ne doivent JAMAIS être lisibles sans le mot de passe


def watch(text: str) -> None:
    clean = re.sub(r"<[^>]+>|\[\[[^\]]*\]\]|[*_`#>|]", " ", text)
    clean = re.sub(r"\s+", " ", html.unescape(clean)).strip()
    if len(clean) >= 12 and " " in clean:
        WATCHED.append(clean[:80])


def write_note(path: Path, frontmatter: str, body: str) -> None:
    """Écrit une page. Le titre est mis EN TÊTE DU CONTENU (# Titre) : il est ainsi dans la zone chiffrée
    (le module « article-title », qui l'afficherait en clair, est désactivé dans quartz.config.yaml)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fm = frontmatter.strip("\n")
    m = re.search(r"^title:\s*(.+)$", fm, re.MULTILINE)
    title = json.loads(m.group(1)) if m and m.group(1).startswith('"') else (m.group(1).strip() if m else path.stem)
    watch(title)
    for line in body.split("\n"):
        if len(line.strip()) >= 40:
            watch(line)
            if len(WATCHED) > 4000:
                break
    if PASSWORD:
        fm = set_prop(fm, "password", PASSWORD)
    PAGES_WRITTEN.append(path.name)
    path.write_text(f"---\n{fm}\n---\n\n# {title}\n\n{body.lstrip()}", encoding="utf-8")


def set_prop(frontmatter: str, key: str, value: str) -> str:
    line = f"{key}: {json.dumps(value, ensure_ascii=False)}"
    if re.search(rf"^{re.escape(key)}:", frontmatter, re.MULTILINE):
        return re.sub(rf"^{re.escape(key)}:.*$", line, frontmatter, count=1, flags=re.MULTILINE)
    return f"{line}\n{frontmatter}" if frontmatter else line


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------


def main(src_root: Path, out_root: Path, manifest_path: Path) -> int:
    if PASSWORD and len(PASSWORD) < 12:
        print("ERREUR : MAGIE_PASSWORD trop court (12 caractères minimum).", file=sys.stderr)
        return 1
    if not src_root.is_dir():
        print(f"ERREUR : dossier source introuvable : {src_root}", file=sys.stderr)
        return 1
    notes, excluded_notes, ignored_files = load_notes(src_root)
    names = [n.name for n in notes]
    fixer = LinkFixer(names)

    if out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True)

    all_cards: list[tuple[Note, list[tuple[str, str]]]] = []
    removed_snippets: list[str] = []
    stripped_sr = 0
    for note in notes:
        stripped_sr += len(SR_COMMENT.findall(note.body))
        note.body = SR_COMMENT.sub("", note.body)
        remove_private_sections(note)
        removed_snippets += note.removed_snippets
        extract_title(note)
        note.body = fixer.fix(note.body)
        note.frontmatter = fixer.fix(note.frontmatter, in_frontmatter=True)
        cards = transform_cards(note, fixer)
        if cards:
            all_cards.append((note, cards))

    lessons = sorted((n for n in notes if n.type == "leçon" and lesson_number(n)), key=lesson_number)
    done = sorted({lesson_number(n) for n in lessons})
    vocab = sorted((n for n in notes if n.type == "vocabulaire"), key=lambda n: sort_key(n.title))

    home_found = False
    for note in notes:
        fm = set_prop(note.frontmatter, "title", note.title)
        body = note.body
        if note.name == HOME_SOURCE:
            home_found = True
            body = body.replace("<!--AUTO-LESSONS-->", "\n\n" + lessons_table(lessons))
            body = progress_html(done) + "\n\n" + body
            fm = set_prop(fm, "title", "Tableau de bord")
            write_note(out_root / "index.md", fm, body)
            continue
        body = body.replace("<!--AUTO-LESSONS-->", lessons_table(lessons))
        write_note(out_root / note.rel, fm, badge_html(note) + body)

    if not home_found:
        body = progress_html(done) + "\n\n## Leçons\n\n" + lessons_table(lessons)
        write_note(out_root / "index.md", 'title: "Tableau de bord"', body)

    # --- Glossaire ---
    gl = [
        '<p class="type-badges"><span class="type-badge type-vocabulaire">Glossaire</span></p>',
        "",
        f"Les **{len(vocab)} mots** de vocabulaire de l'étude, par ordre alphabétique. "
        "Cette page est générée automatiquement à partir des notes `type: vocabulaire`.",
        "",
    ]
    letter = None
    for n in vocab:
        first = norm(n.title)[:1].upper() or "#"
        if first != letter:
            if letter is not None:
                gl.append("")
            letter = first
            gl += [f"## {letter}", ""]
        definition = short_definition(n)
        seen = n.props.get("vu dans", "")
        line = f"- **[[{n.name}|{n.title}]]** : {definition}"
        if seen:
            seen_target = fixer.resolve(re.sub(r"[\[\]]", "", seen).split("|")[0])
            if seen_target:
                line += f" *(vu dans [[{seen_target}]])*"
        gl.append(line)
    write_note(out_root / "Glossaire.md", 'title: "Glossaire"\ntags: [glossaire]', "\n".join(gl) + "\n")

    # --- Révision ---
    total = sum(len(c) for _, c in all_cards)
    rv = [
        f'<div class="revision-tools" id="revision-tools" data-total="{total}">'
        f'<p class="revision-intro"><strong>{total} cartes</strong> rassemblées depuis toutes les notes. '
        "Touchez une carte pour la retourner.</p>"
        '<div class="revision-buttons">'
        '<button type="button" class="rv-btn rv-primary" id="rv-start">🎲 Quiz aléatoire</button>'
        '<button type="button" class="rv-btn" id="rv-flipall">Tout retourner</button>'
        "</div>"
        '<div class="quiz-panel" id="rv-quiz" hidden>'
        '<p class="quiz-status"><span id="rv-pos">1</span> / <span id="rv-count">0</span> · '
        'Sues : <strong id="rv-ok">0</strong> · À revoir : <strong id="rv-ko">0</strong></p>'
        '<div class="quiz-stage" id="rv-stage"></div>'
        '<div class="revision-buttons">'
        '<button type="button" class="rv-btn rv-ko" id="rv-again">À revoir</button>'
        '<button type="button" class="rv-btn rv-ok" id="rv-know">Je savais</button>'
        "</div>"
        '<div class="revision-buttons"><button type="button" class="rv-btn" id="rv-stop">Quitter le quiz</button></div>'
        "</div>"
        "</div>",
        "",
    ]
    rv.append('<div id="revision-deck">')
    rv.append("")
    for note, cards in sorted(all_cards, key=lambda nc: (nc[0].type != "leçon", lesson_number(nc[0]) or 0, sort_key(nc[0].title))):
        rv.append(f"## [[{note.name}|{note.title}]]")
        rv.append("")
        rv.append('<div class="flashcards">' + "".join(card_html(q, a, fixer, note.title) for q, a in cards) + "</div>")
        rv.append("")
    rv.append("</div>")
    # le script du quiz est ajouté dans l'en-tête de la page par scripts/finitions.py
    # (un script placé dans le contenu ne s'exécuterait pas une fois la page déchiffrée)
    write_note(out_root / "Revision.md", 'title: "Révision"\ntags: [révision]', "\n".join(rv) + "\n")

    manifest = {
        "published_notes": sorted(str(n.rel) for n in notes),
        "excluded_notes": sorted(excluded_notes),
        "ignored_files": sorted(ignored_files),
        "dropped_link_targets": sorted(fixer.dropped),
        "removed_private_snippets": removed_snippets,
        "sr_comments_removed": stripped_sr,
        "lessons_done": done,
        "cards": total,
        "vocabulary": len(vocab),
        "protected": bool(PASSWORD),
        "pages_written": len(PAGES_WRITTEN),
        "watched_fragments": sorted(set(WATCHED)),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Notes publiées : {len(notes)} | exclues : {len(excluded_notes)} | fichiers ignorés : {len(ignored_files)}")
    print(f"Leçons faites : {len(done)}/{TOTAL_LESSONS} | cartes : {total} | vocabulaire : {len(vocab)}")
    print("Site PROTÉGÉ par mot de passe : chaque page sera chiffrée." if PASSWORD else "Site NON protégé (aucun MAGIE_PASSWORD fourni).")
    print(f"Sections privées retirées : {sum(1 for _ in removed_snippets)} lignes | commentaires SR retirés : {stripped_sr}")
    if fixer.dropped:
        print("Liens transformés en texte (cible non publiée) : " + ", ".join(sorted(fixer.dropped)))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
