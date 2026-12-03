# CLAUDE.md — site-etude-magie

Conventions pour les sessions qui travaillent sur ce dépôt. À lire avant toute modification.

## Contexte
- Propriétaire : Tom. Il utilise **uniquement** une tablette Android et un smartphone : pas d'ordinateur, pas de terminal.
  Tout doit fonctionner via GitHub (Actions, Pages) et l'interface web. Réponses en **français**, termes techniques expliqués simplement.
- Ce dépôt est **public**. Il ne contient **aucune note** : uniquement le code qui fabrique le site.
- Les notes viennent du dépôt **privé** `Bgtmls/coffre-etude-magie` (coffre Obsidian synchronisé par l'extension Fit),
  dossier `Etude magie/` uniquement. Étude du livre « 100 questions pour bien débuter en magie » (S. G. A. Le Maôut).
- Site publié : https://bgtmls.github.io/site-etude-magie/

## Comment le site est fabriqué (chaîne de construction)
`.github/workflows/deploy.yml`, déclenché toutes les 6 h, par le bouton « Run workflow », à chaque push sur `main`,
et par le robot `mettre-a-jour-le-site.yml` du coffre (si le secret `SITE_DISPATCH_TOKEN` existe là-bas).
1. Récupère `Etude magie/` du coffre (checkout « sparse » avec le secret `COFFRE_TOKEN`, jeton en lecture seule).
2. `scripts/prepare.py` → dossier `content/` (filtrage + transformations, voir plus bas) + manifeste JSON.
3. `quartz-community/action@v1` construit le site avec **Quartz 5.4.2** (version épinglée), `quartz.config.yaml`,
   `quartz/styles/custom.scss` et `quartz/static/`.
4. `scripts/verify.py` (garde-fou) : bloque la publication si un fichier exclu, une image, un passage privé,
   un commentaire `<!--SR:` ou un lien interne cassé se trouve dans le site construit.
5. Publication GitHub Pages (`actions/deploy-pages`).

## Structure
```
.github/workflows/deploy.yml   construction + publication (vraies notes du coffre)
.github/workflows/tester.yml   test sans publication sur des notes d'exemple inventées (tests/exemple)
tests/check_exemple.py         résultats attendus du test (cartes, exclusions, pages générées)
quartz.config.yaml             réglages Quartz (extends: default ; on n'écrit que les différences)
quartz/styles/custom.scss      thème « grimoire moderne » (badges, progression, cartes, révision)
quartz/static/revision.js      quiz aléatoire de la page Révision (variables JS, aucun stockage)
scripts/prepare.py             filtrage et transformation du contenu (Python, bibliothèque standard seule)
scripts/verify.py              garde-fou sur le site construit
scripts/build-local.sh         construction locale identique à l'Action (pour tester en session)
GUIDE-TOM.md                   mode d'emploi pour Tom
```

## Notes du coffre : propriétés et types
- Propriétés en tête de fichier : `type`, `question` (numéro de la leçon, 1 à 100), `date`, `vu dans`, `aliases`, `tags`, `publier`.
- Types et couleur de badge (classe CSS `type-…`) : `leçon` (or), `vocabulaire` (violet), `source` (vert),
  `personne` (bleu), `référence` (turquoise) ; tout autre type → badge neutre.
- Cartes de révision : section `## Cartes de révision`, une carte par ligne `Question::Réponse`
  (format de l'extension Spaced Repetition). La ligne `#flashcards/...` est retirée à l'affichage.
- Notes de vocabulaire : le Glossaire prend le premier paragraphe de `## Définition courte`
  (à défaut, le premier paragraphe de la note).

## Ce qui n'est JAMAIS publié (appliqué par prepare.py, contrôlé par verify.py)
- `.obsidian/`, tout dossier ou fichier caché, `_fit/`, `Modèles/`, `Bases/`, `Pièces jointes/`.
- Tout fichier qui n'est pas `.md` (images, `.base`, `.canvas`…) : la photo de `Pièces jointes/` est une page du livre (droit d'auteur).
  Un `![[image]]` devient « *(Illustration du livre non publiée : droit d'auteur.)* ».
- Toute note avec `publier: false` (aussi `non`, `no`, `faux`, `0`).
- Toute section dont le titre commence par « Mes résultats » ou « Privé » (ex. résultats personnels du test de la leçon 4).
- Les commentaires `<!--SR:...-->` (sauf écrits entre accents graves dans un texte explicatif).
- Les liens vers une note non publiée deviennent du texte simple (jamais de lien cassé).

## Transformations faites par prepare.py
- `00 Tableau de bord.md` → `index.md` (page d'accueil) + barre de progression « leçons faites sur 100 » et grille 1–100
  (comptées à partir des notes `type: leçon` qui ont un `question` numérique).
- `![[Leçons.base]]` → tableau automatique des leçons ; `![[Glossaire.base]]` → lien vers la page Glossaire.
- Le premier titre `# …` d'une note devient son titre (`title:`) pour éviter un titre en double.
- Badge de type ajouté en haut de chaque note.
- Cartes `Q::R` → HTML `<label class="flashcard"><input type="checkbox">…` retournées en **CSS seul**.
- Pages générées : `Glossaire.md` (ordre alphabétique sans tenir compte des accents) et `Revision.md`
  (toutes les cartes + quiz, script `./static/revision.js`). Une note du coffre qui porterait le même nom serait écrasée.

## Choix techniques importants (ne pas défaire sans raison)
- `enableSPA: false` : navigation classique, sinon le script de la page Révision ne s'exécuterait pas après un clic.
- `obsidian-flavored-markdown` → `enableCheckbox: false` : sinon Quartz renomme la case à cocher des cartes.
- `note-properties` désactivé (panneau « Properties » en anglais) ; `tag-list` activé à la place.
- `latex` et `cname` désactivés ; `analytics: null` (aucun pistage).
- `slugs.stripDiacritics: true` : adresses sans accents (`/lecons/lecon-04-...`).
- La construction locale doit se faire **hors du dépôt** : Quartz ignore les fichiers listés dans `.gitignore`.

## Ajouter une fonction
1. Transformation du contenu (nouvelle page générée, nouveau filtrage) → `scripts/prepare.py`.
   Toute nouvelle exclusion doit aussi être contrôlée dans `scripts/verify.py`.
2. Apparence → `quartz/styles/custom.scss` (variables Quartz : `--light`, `--lightgray`, `--gray`, `--darkgray`,
   `--dark`, `--secondary`, `--tertiary`, `--highlight` ; mode sombre : `:root[saved-theme="dark"]`). Mobile d'abord.
3. Interactivité → petit fichier dans `quartz/static/`, appelé par `<script src="./static/xxx.js">` depuis une page
   générée à la racine de `content/`. Pas de dépendance externe, pas de stockage obligatoire.
4. Réglages Quartz → `quartz.config.yaml` (uniquement les différences avec la configuration par défaut).
5. Si la règle concerne le filtrage, ajouter un cas dans `tests/exemple/` et `tests/check_exemple.py`.
6. Tester : `scripts/build-local.sh <dossier Quartz 5.4.2 après npm ci> "<coffre>/Etude magie"` puis vérifier
   au téléphone (largeur 390 px, clair et sombre). Le garde-fou doit afficher ✅.
7. Mettre à jour ce fichier et, si l'usage change pour Tom, `GUIDE-TOM.md`.

## Monter de version Quartz
Changer `quartz-version` dans `deploy.yml` après lecture de https://quartz.jzhao.xyz/getting-started/upgrading,
tester en local avec la nouvelle version, puis vérifier que l'Action passe au vert.
