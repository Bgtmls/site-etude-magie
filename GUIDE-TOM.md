# Guide de Tom — le site « Grimoire d'étude »

Adresse du site : **https://bgtmls.github.io/site-etude-magie/**

Comment ça marche, en une phrase : un **robot de GitHub** (une « GitHub Action » : un programme qui tourne tout seul
sur les ordinateurs de GitHub) lit ton dossier `Etude magie` dans ton coffre privé, enlève ce qui doit rester privé,
fabrique le site et le publie. Tu n'as rien à installer.

> 💡 Sur tablette ou téléphone, certains menus de github.com n'apparaissent qu'en **version ordinateur** :
> dans le navigateur, menu **⋮** → coche **« Version pour ordinateur »** (Chrome) ou **« Site pour ordinateur »** (Samsung Internet).

---

## Mise en route (une seule fois)

### Étape 1 — Rendre le dépôt du site public
Pourquoi : GitHub Pages (l'hébergement gratuit) ne fonctionne qu'avec un dépôt public sur un compte gratuit.
Ce dépôt ne contient **aucune note**, seulement le code du site.
1. Ouvre https://github.com/Bgtmls/site-etude-magie → onglet **Settings** (⚙️ Paramètres).
2. Tout en bas, zone rouge **Danger Zone** → **Change visibility** → **Change to public**.
3. Confirme (GitHub demande de taper le nom du dépôt, puis éventuellement ton mot de passe ou un code).

✅ Attendu : le dépôt affiche « Public » à côté de son nom.

### Étape 2 — Créer le jeton de lecture du coffre et le ranger dans les Secrets
Un **jeton d'accès** (« token ») est un mot de passe spécial, limité à ce qu'on lui autorise. Ici : **lire seulement**
le coffre. Un **secret** est un coffre-fort de GitHub où le robot va chercher ce mot de passe sans que personne ne le voie.

**A. Créer le jeton**
1. Ouvre https://github.com/settings/personal-access-tokens/new
2. **Token name** : `site-etude-magie - lecture coffre`
3. **Expiration** : choisis **Custom** et une date dans 1 an (note-la dans ton agenda : il faudra le renouveler).
4. **Repository access** : **Only select repositories** → choisis **coffre-etude-magie**.
5. **Permissions** → **Repository permissions** → **Contents** → **Read-only**.
   (« Metadata : Read-only » se coche tout seul, c'est normal.) Ne touche à rien d'autre.
6. En bas : **Generate token** → confirme.
7. **Copie le jeton** (commence par `github_pat_…`). ⚠️ Il ne sera plus jamais affiché. Ne le colle nulle part ailleurs.

**B. Le ranger dans les Secrets du dépôt du site**
1. Ouvre https://github.com/Bgtmls/site-etude-magie/settings/secrets/actions
2. **New repository secret**.
3. **Name** : `COFFRE_TOKEN` (exactement, en majuscules).
4. **Secret** : colle le jeton → **Add secret**.

✅ Attendu : `COFFRE_TOKEN` apparaît dans la liste « Repository secrets ».

### Étape 3 — Activer GitHub Pages
1. Ouvre https://github.com/Bgtmls/site-etude-magie/settings/pages
2. **Build and deployment** → **Source** : choisis **GitHub Actions**.

### Étape 4 — Lancer la première construction
1. Ouvre https://github.com/Bgtmls/site-etude-magie/actions
2. À gauche : **Construire et publier le site** → bouton **Run workflow** → **Run workflow** (vert).
3. Attends 2 à 4 minutes. Une **coche verte** ✅ = c'est publié.
4. Ouvre https://bgtmls.github.io/site-etude-magie/

ℹ️ Tu verras peut-être une première ligne avec une **croix rouge** ❌ : c'est l'essai automatique lancé avant que le
jeton existe. Tu peux l'ignorer.

### Étape bonus — Mise à jour immédiate (facultatif)
Sans cette étape, le site se met à jour **toutes les 6 heures**. Avec elle, il se met à jour **2 à 4 minutes** après
chaque synchronisation de Fit qui touche `Etude magie`.
1. Le petit robot « déclencheur » doit être présent dans la branche principale (`main`) du coffre :
   demande à Claude de créer la demande de fusion (« pull request »), puis touche **Merge pull request** → **Confirm**.
2. Crée un **deuxième jeton** sur https://github.com/settings/personal-access-tokens/new :
   - nom `coffre - déclencher le site`, expiration 1 an ;
   - **Only select repositories** → **site-etude-magie** (pas le coffre !) ;
   - **Repository permissions** → **Actions** → **Read and write**. Rien d'autre.
3. Range-le dans les secrets **du coffre** : https://github.com/Bgtmls/coffre-etude-magie/settings/secrets/actions
   → **New repository secret** → Name `SITE_DISPATCH_TOKEN` → colle → **Add secret**.

Ce deuxième jeton ne peut **que** relancer le robot du site : il ne peut ni lire ni modifier ton coffre.

---

## Mot de passe du site (le site est protégé)
Chaque page du site est **chiffrée** : transformée en charabia illisible qu'on ne retransforme qu'avec le bon mot de passe.
Sans lui, on ne voit qu'un cadenas et « Grimoire protégé ». Le mot de passe est rangé dans un **secret** GitHub
(coffre-fort que personne ne peut relire), nommé `MAGIE_PASSWORD`.

**Le créer ou le changer**
1. Choisis une **phrase de passe** : 5 mots pris au hasard (ouvre un livre 5 fois au hasard, prends le premier nom
   commun de chaque page), en minuscules, sans accent, reliés par des tirets. Forme : `cerise-tunnel-orage-piano-lagune`
   (n'utilise pas celle-ci). Au moins 12 caractères.
2. Enregistre-la d'abord dans ton gestionnaire de mots de passe (passwords.google.com → Ajouter, ou note verrouillée Samsung Notes).
3. Ouvre https://github.com/Bgtmls/site-etude-magie/settings/secrets/actions
   - création : **New repository secret** → Name `MAGIE_PASSWORD` → colle la phrase → **Add secret** ;
   - changement : ✏️ à côté de `MAGIE_PASSWORD` → nouvelle phrase → **Update secret**.
4. Relance la construction (Actions → **Construire et publier le site** → **Run workflow**). L'ancien mot de passe ne marche plus.

**Au quotidien** : le mot de passe est demandé une fois par onglet, puis retenu jusqu'à sa fermeture.
La recherche, le graphe et le menu n'affichent les notes qu'après déverrouillage.

**Limites honnêtes**
- L'**adresse** d'une page contient le nom de la note (ex. `…/vocabulaire/zetetique`). Elle n'est listée nulle part,
  mais un lien partagé montre ce nom (pas le contenu).
- Ce qui a été public **avant** la protection a pu être copié (moteurs de recherche, archives du web) : on ne peut pas l'effacer.
- La solidité dépend de la phrase : 5 mots au hasard = très solide ; un mot simple = faible.

---

## Ajouter une leçon et voir le site mis à jour
1. Dans Obsidian, crée la note dans `Etude magie/Leçons/` avec le modèle **Leçon**.
2. Remplis bien **`question:`** avec le numéro de la question (1 à 100) : c'est lui qui fait avancer la barre de progression.
3. Écris tes cartes dans la section `## Cartes de révision`, une par ligne : `Question::Réponse`.
4. Nouveau mot ? Note dans `Vocabulaire/` avec `type: vocabulaire` et une section `## Définition courte` :
   il apparaîtra tout seul dans le **Glossaire**.
5. Synchronise avec **Fit**.
6. Le site se met à jour au plus tard dans 6 heures (ou 2 à 4 minutes avec l'étape bonus).
   Pressé ? Actions → **Construire et publier le site** → **Run workflow**.

### Garder quelque chose privé
- Toute une note : ajoute la propriété **`publier: false`**.
- Une partie de note : mets-la sous un titre qui commence par **« Mes résultats »** ou **« Privé »**
  (ex. `## Privé — mes impressions`). Tout ce qui suit jusqu'au titre suivant de même niveau est retiré du site.
- Les images (`Pièces jointes/`), les modèles, les Bases et le dossier `.obsidian` ne sont **jamais** publiés.

---

## Le site ne se met pas à jour ? (du plus probable au moins probable)
1. **Attendre et rafraîchir** : la mise à jour prend 2 à 4 minutes après la fin du robot. Tire la page vers le bas
   pour l'actualiser, ou ouvre-la en navigation privée.
2. **Regarder le robot** : https://github.com/Bgtmls/site-etude-magie/actions → touche la dernière ligne.
   - ❌ sur **« Vérifier que le jeton… »** : « Jeton manquant » → refais l'étape 2 B ; « Mot de passe manquant » →
     crée le secret `MAGIE_PASSWORD` (section « Mot de passe du site »).
   - ❌ sur **« Récupérer UNIQUEMENT le dossier… »** (message *Bad credentials* ou *Not Found*) : le jeton a **expiré**
     ou ne vise pas le bon dépôt → sur https://github.com/settings/personal-access-tokens ouvre le jeton →
     **Regenerate token**, puis remplace la valeur du secret `COFFRE_TOKEN` (étape 2 B, bouton ✏️ du secret).
   - ❌ sur **« Garde-fou »** : le robot a trouvé quelque chose qui ne doit pas être publié et a **bloqué** la publication
     (c'est voulu). Le détail est écrit dans la ligne en rouge. Copie-le à Claude.
   - ❌ ailleurs (« Construire et chiffrer le site avec Quartz ») : touche **Re-run jobs** une fois ; si ça recommence, copie le message à Claude.
3. **La construction automatique s'est arrêtée** : GitHub met en pause les robots programmés d'un dépôt public après
   60 jours sans modification du dépôt (il t'envoie un e-mail). Actions → **Construire et publier le site** →
   bouton **Enable workflow**. Avec l'étape bonus, ce cas ne gêne pas les mises à jour après une synchro.
4. **Ma leçon n'est pas comptée dans la progression** : vérifie `type: leçon` et `question:` (un nombre) en tête de note.
5. **Page 404 sur tout le site** : l'étape 3 (Source = GitHub Actions) n'est pas faite.
