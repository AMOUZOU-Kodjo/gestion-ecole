---
name: gestion-scolarite
description: Construire la plateforme web de gestion de la scolarité pour écoles privées au Togo (frais de scolarité, échéanciers, encaissements, reçus PDF numérotés, impayés, relances WhatsApp, tableau de bord ; plus tard mobile money, portail parents, notes et bulletins). À utiliser dès qu'une tâche touche à ce projet - backend FastAPI, PostgreSQL, migrations, frontend React (JavaScript) et Tailwind, charte graphique et composants réutilisables, règles financières, modèle de données, tests, déploiement (Cloudflare Pages, Render, Neon, R2, Brevo), stockage de fichiers, envoi d'e-mails, sauvegardes. Charger ce skill avant d'écrire du code, de créer une migration ou de modifier une règle de gestion, même pour une petite modification.
compatibility: Python 3.12, FastAPI, PostgreSQL 16 (Neon), Node 20+, React 18, Docker Compose, Cloudflare Pages, Render, Cloudflare R2, Brevo
---

# Plateforme de gestion de la scolarité (écoles privées, Togo)

## 1. Mission et principes

Tu construis un outil web pour les petites et moyennes écoles privées du Togo. Il remplace les cahiers et tableurs pour : suivre les frais de scolarité, encaisser, émettre des reçus fiables, repérer les impayés et relancer les parents (WhatsApp, SMS). Plus tard : paiement mobile money, portail parents, notes et bulletins.

Utilisateurs réels : un directeur, un caissier ou comptable, une secrétaire. Ils ne sont pas techniciens, travaillent sur téléphone ou ordinateur modeste, avec une connexion parfois faible (3G). L'interface est entièrement en français.

Principes, par ordre d'importance :

1. **L'argent doit être exact.** Une erreur de solde ou de reçu détruit la confiance. Les règles financières sont testées.
2. **Simple avant complet.** Un caissier doit encaisser en moins de 30 secondes.
3. **Backend d'abord**, puis frontend aligné sur la documentation OpenAPI.
4. **Petites étapes vérifiables.** Une étape terminée = tests verts + démonstration possible.
5. **Ne jamais inventer une règle métier.** Si une règle manque ou est ambiguë, pose une question courte, puis note la décision dans `docs/DECISIONS.md`.

Source de vérité fonctionnelle : ce fichier, puis `docs/CAHIER_DES_CHARGES.md` s'il existe (le lire en entier au début d'une nouvelle session). En cas de contradiction, signale-la à l'utilisateur au lieu de choisir seul.

## 2. Protocole de travail

1. Au début de la session : lire ce skill, le cahier des charges, `docs/DECISIONS.md` et `git log -n 15`.
2. Avant chaque étape : annoncer en quelques lignes ce que tu vas faire et dans quels fichiers.
3. Travailler dans l'ordre des jalons de la section 10, un jalon à la fois. Ne pas commencer le suivant tant que les tests du jalon courant ne passent pas.
4. Après chaque étape : lancer `make lint` et `make test`, puis répondre avec ce format :
   - **Fait** : ce qui est implémenté.
   - **Comment tester** : commandes ou requêtes concrètes (Swagger sur `/docs`, ou `curl`).
   - **Décisions et hypothèses** : ce que tu as choisi et pourquoi.
   - **Prochaine étape** et **Questions** éventuelles.
5. Commits petits et fréquents, préfixes `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`.
6. Répondre en français, de façon concise. Code, noms de variables, tables et routes en anglais.

## 3. Stack imposée

**Backend**
- Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x (style 2.0, session synchrone), Alembic, PostgreSQL 16.
- Authentification : `argon2-cffi` pour les mots de passe, `PyJWT` pour les jetons.
- PDF des reçus : ReportLab (pas de dépendance système) ; QR code avec `qrcode`.
- Exports Excel : `openpyxl`. Import CSV : module `csv` standard.
- Services externes : `httpx` pour l'API Brevo, `boto3` pour Cloudflare R2 (compatible S3), `Pillow` pour valider et ré-encoder les images envoyées, `python-multipart` pour les envois de fichiers, `psycopg` 3 comme pilote PostgreSQL.
- Qualité : `pytest`, `httpx`, `ruff`, `mypy` en mode raisonnable.
- Configuration par variables d'environnement via `pydantic-settings`, fichier `.env.example` versionné, `.env` ignoré par git.

**Frontend** (après le jalon M5, sauf demande contraire)
- **JavaScript (modules ES) et JSX, pas de TypeScript.** React 18 avec Vite, React Router, TailwindCSS et DaisyUI, TanStack Query, `react-hook-form` avec `zod` pour la validation. Les objets de l'API et les props sont documentés en JSDoc (`@typedef`, `@param`). ESLint et Prettier obligatoires.
- Vitest pour les composants critiques.
- Police Quicksand auto-hébergée avec Fontsource ; icônes avec `lucide-react` uniquement (voir section 9).

**Infra**
- Développement local : Docker Compose (services `api`, `db` PostgreSQL, `mailpit`, et plus tard `redis`), `Makefile` avec : `make dev`, `make test`, `make lint`, `make migrate`, `make seed`.
- Production : Cloudflare Pages (frontend), Render (API en Docker), Neon (PostgreSQL), Cloudflare R2 (fichiers et sauvegardes), Brevo (e-mails par API HTTPS). Cloudinary est optionnel, réservé aux images publiques sans donnée sensible. Détails et contraintes à la section 14.
- Intégration continue GitHub Actions : lint et tests à chaque push.
- Ne pas ajouter de dépendance sans la justifier dans le message de commit.

## 4. Structure du dépôt

```
scolarite/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config.py, security.py, deps.py, errors.py
│   │   ├── db/            # base.py, session.py
│   │   ├── models/        # modèles SQLAlchemy
│   │   ├── schemas/       # schémas Pydantic (entrée et sortie)
│   │   ├── services/      # TOUTE la logique métier
│   │   ├── api/v1/        # routeurs fins (validation, droits, appel des services)
│   │   ├── pdf/           # génération des reçus
│   │   └── integrations/  # email.py (Brevo, SMTP), storage.py (R2), whatsapp.py (liens wa.me)
│   ├── alembic/
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/              # React + Vite, public/_redirects pour Cloudflare Pages
├── docs/                  # CAHIER_DES_CHARGES.md, DECISIONS.md, API.md, DEPLOIEMENT.md
├── .github/workflows/     # ci.yml, backup.yml (sauvegarde quotidienne vers R2)
├── docker-compose.yml
├── Makefile
└── .env.example
```

Règle : un routeur ne contient aucune règle métier. Il vérifie le rôle, valide l'entrée, appelle un service, renvoie un schéma.

Les services n'appellent jamais Brevo, R2 ou Cloudinary directement : ils passent par `app/integrations/`.

## 5. Règles transversales (non négociables)

**Multi-écoles (multi-tenant)**
- Toute table métier a une colonne `school_id` (indexée, non nulle, clé étrangère).
- `school_id` vient toujours du jeton de l'utilisateur connecté, jamais du corps de la requête.
- Toute requête de lecture, modification ou suppression filtre par `school_id`. Fournir un helper unique et l'utiliser partout.
- Pour chaque ressource, écrire un test qui prouve qu'un utilisateur de l'école A reçoit 404 sur une ressource de l'école B.

**Argent**
- Montants en FCFA, entiers, colonne `BIGINT`. Jamais de `float`, jamais de `Decimal` pour les montants.
- Le frontend formate : `125 000 FCFA`. L'API renvoie des entiers bruts.
- Les remises en pourcentage sont calculées puis arrondies à l'entier ; la différence d'arrondi est reportée sur la dernière tranche.

**Intégrité**
- Aucune suppression physique des élèves, paiements, reçus, échéanciers. Utiliser `archived_at` ou un statut (`cancelled`).
- Les reçus sont immuables. Une erreur se corrige par annulation motivée puis nouveau paiement.
- Toute opération financière et tout changement de configuration des frais écrit une ligne dans `audit_log` (qui, quand, action, valeur avant et après en JSON).
- Opérations d'argent dans une seule transaction de base de données.

**Idempotence des paiements**
- `POST /payments` exige l'en-tête `Idempotency-Key`. Table `idempotency_key` avec contrainte unique `(school_id, key)`. Une requête répétée renvoie le résultat de la première, sans créer de second paiement.

**Numérotation des reçus**
- Séquentielle, sans trou, par école et par année scolaire, format `R-2026-000123`.
- Table `receipt_counter (school_id, academic_year_id, last_number)`. Dans la transaction du paiement : `SELECT ... FOR UPDATE` sur la ligne du compteur, incrément, création du reçu. Contrainte unique `(school_id, academic_year_id, number)`.
- Test obligatoire : 20 paiements simultanés (threads) produisent 20 numéros distincts et consécutifs.

**Sécurité**
- Mots de passe Argon2. JWT d'accès de 15 minutes, jeton de rafraîchissement de 7 jours avec rotation, révocable.
- Limitation des tentatives de connexion (par IP et par identifiant).
- Rôles : `super_admin`, `director`, `accountant`, `secretary`, `teacher`, `parent`. Dépendance `require_roles(...)` sur chaque route ; refus par défaut.
- CORS limité aux origines configurées. Entrées validées par Pydantic. Aucune donnée personnelle ni secret dans les logs.
- Messages d'erreur sans fuite d'information (pas de trace SQL au client).

**Conventions d'API**
- Préfixe `/api/v1`, JSON en `snake_case`, dates ISO 8601, `timestamptz` en UTC en base.
- Pagination : `?page=1&page_size=50`, réponse `{ "items": [], "total": 0, "page": 1, "page_size": 50 }`.
- Erreurs : `{ "error": { "code": "PAYMENT_EXCEEDS_BALANCE", "message": "…", "details": {} } }` avec codes HTTP corrects (400, 401, 403, 404, 409, 422).

**Services externes et fichiers**
- Le disque du serveur est éphémère (Render) : n'y conserve jamais un fichier. Les reçus PDF sont générés à la demande. Les fichiers envoyés par les utilisateurs et les sauvegardes vont dans Cloudflare R2, via `app/integrations/storage.py` (interface : `put`, `get`, `presigned_url`, `delete`).
- Buckets privés par défaut, accès par URL signée de courte durée (10 minutes au plus). Clés d'objet de la forme `{school_id}/{type}/{uuid}.{ext}`, jamais le nom de fichier fourni par l'utilisateur.
- Validation des envois : PNG et JPEG uniquement, 2 Mo au plus, ré-encodage avec Pillow pour supprimer les métadonnées EXIF.
- Cloudinary (optionnel) : uniquement des images publiques sans donnée sensible, comme les logos. Jamais de reçus, de sauvegardes ni de photos d'élèves.
- E-mails : `app/integrations/email.py` avec deux backends choisis par `EMAIL_BACKEND` : `smtp` (Mailpit en local) et `brevo` (production, API HTTPS `POST https://api.brevo.com/v3/smtp/email`, en-tête `api-key`, appelée avec `httpx`). Pas de SMTP en production : Render bloque les ports SMTP sur ses services gratuits.
- Un e-mail part en tâche de fond (`BackgroundTasks`), avec un délai maximal de 10 secondes. Un échec est journalisé sans bloquer l'opération : un encaissement ne dépend jamais d'un e-mail.
- L'e-mail d'un parent est facultatif : aucun parcours critique ne doit en dépendre. Les relances passent par WhatsApp.
- Toute intégration externe a un délai maximal, une gestion d'erreur explicite et un test avec un faux client : aucun appel réseau réel dans les tests.
- `GET /health` ne touche pas la base, pour laisser Neon se mettre en veille.

**Données d'élèves mineurs**
- Collecter le minimum. Exports journalisés. Pas de partage avec des tiers. Prévoir l'export et la suppression d'un élève à la demande de l'école.

## 6. Modèle de données (résumé)

Tous les champs `id` sont des UUID. Toutes les tables ont `school_id`, `created_at`, `updated_at`, sauf `school` et `user` du super administrateur.

- `school(name, logo_url, address, phone, receipt_header)`
- `user(school_id nullable, full_name, email, phone, password_hash, role, is_active)`
- `academic_year(label, start_date, end_date, is_current, closed_at)` et `term(academic_year_id, name, start_date, end_date)`
- `level(name, position)` et `classroom(academic_year_id, level_id, name, capacity)`
- `student(matricule unique par école, last_name, first_name, birth_date, sex, status, archived_at)`
- `enrollment(student_id, academic_year_id, classroom_id, status)` : une inscription par année ; les frais sont rattachés à l'inscription.
- `guardian(full_name, phone, is_whatsapp, email)` et `student_guardian(student_id, guardian_id, relationship, is_primary)`
- `fee_type(name, code)`, `fee_schedule(academic_year_id, level_id, fee_type_id, total_amount)` et `fee_schedule_line(fee_schedule_id, rank, due_date, amount)`
- `discount(enrollment_id, kind, value, reason, approved_by)` avec `kind` parmi `amount` ou `percent`
- `student_fee(enrollment_id, fee_type_id, label, due_date, amount_due, amount_paid, status)` : une échéance ; `status` parmi `unpaid`, `partial`, `paid`, `cancelled`
- `payment(student_id, enrollment_id, amount, method, reference, paid_at, payer_name, received_by, status, unallocated_amount, idempotency_key)` avec `method` parmi `cash`, `mobile_money`, `bank`, `cheque` et `status` parmi `valid`, `cancelled`
- `payment_allocation(payment_id, student_fee_id, amount)`
- `receipt(payment_id unique, academic_year_id, number, issued_at, verification_code)`
- `payment_cancellation(payment_id, requested_by, reason, status, approved_by, decided_at)`
- `cash_closing(date, expected_total, counted_total, difference, closed_by)`
- `reminder_template(name, body)`, `reminder_log(student_id, guardian_id, channel, body, status, sent_by)`, `payment_promise(student_id, promised_date, amount, status, note)`
- `audit_log(user_id, action, entity, entity_id, before, after, ip)`
- `receipt_counter` et `idempotency_key` (voir section 5)

`amount_paid` et `status` de `student_fee` sont dérivés des allocations valides. Ils sont mis à jour dans la même transaction, et un test vérifie qu'ils restent cohérents après paiement, paiement partiel et annulation.

## 7. Règles de gestion à implémenter exactement

**Génération de l'échéancier.** À l'inscription (ou quand l'utilisateur lance la génération), créer une `student_fee` par ligne de barème (`fee_schedule_line`) correspondant au niveau et à l'année. La génération est idempotente : relancée, elle ne duplique rien. Un changement de classe ou de remise recalcule uniquement les échéances non payées.

**Remises (règle par défaut, à confirmer avec l'utilisateur).** Une remise réduit proportionnellement les échéances encore impayées du frais concerné. Montant fixe : réparti au prorata. Pourcentage : appliqué à chaque échéance puis arrondi, l'écart d'arrondi allant sur la dernière. Motif obligatoire. Une remise supérieure à un seuil configurable exige le rôle `director`.

**Solde.** `solde = somme(amount_due) - somme(amount_paid)` sur les échéances non annulées. Un solde négatif n'existe pas au niveau d'une échéance : l'excédent est un crédit (`unallocated_amount` du paiement).

**Retard.** Une échéance est en retard si `due_date < aujourd'hui` et `amount_due - amount_paid > 0`. L'ancienneté du retard se compte en jours depuis `due_date`.

**Imputation d'un paiement (algorithme).**
1. Récupérer les échéances de l'inscription avec solde positif, triées par `due_date` croissante puis par création.
2. Répartir le montant en remplissant les échéances dans cet ordre (`min(reste, solde_échéance)`). Créer une `payment_allocation` par échéance touchée.
3. Si un reste subsiste : refuser avec `PAYMENT_EXCEEDS_BALANCE`, sauf si la requête contient `allow_advance=true`. Dans ce cas, le reste est conservé dans `payment.unallocated_amount`.
4. Le payeur peut choisir manuellement les échéances à régler : l'API accepte une liste d'allocations explicite, validée (la somme égale le montant, aucune allocation ne dépasse le solde).

**Annulation d'un paiement.** Le caissier crée une demande avec motif. Le directeur approuve ou rejette. À l'approbation, dans une transaction : statut du paiement `cancelled`, allocations annulées, `amount_paid` des échéances recalculé, reçu marqué « ANNULÉ » (jamais supprimé), ligne d'audit. Le caissier ne peut jamais annuler seul.

**Reçu PDF.** Format A5. Contenu : en-tête de l'école (nom, logo, adresse, téléphone), numéro, date, élève et classe, payeur, moyen de paiement et référence, détail des échéances réglées, montant payé, solde restant de l'élève, QR code vers la vérification publique. Le QR contient une URL avec le numéro et un code de vérification signé (HMAC), vérifiable sans connexion via `GET /api/v1/public/receipts/verify`.

**Clôture de caisse.** Pour une date, calculer le total attendu par moyen de paiement à partir des paiements valides ; le caissier saisit le montant compté ; l'écart est enregistré ; le directeur valide. Une journée clôturée n'accepte plus de modification sans l'autorisation du directeur.

**Relances.**
- Variables des modèles de message : `{nom_parent}`, `{nom_eleve}`, `{montant}`, `{echeance}`, `{ecole}`.
- Numéros togolais : 8 chiffres, indicatif `228`. Normaliser : retirer espaces, tirets et `+`, retirer `00`, préfixer `228` si le numéro a 8 chiffres.
- Lien WhatsApp : `https://wa.me/228XXXXXXXX?text=<message encodé URL>`.
- En phase 1, l'API prépare les messages et les liens (`POST /reminders/prepare`) ; l'utilisateur clique pour envoyer ; il confirme ensuite « envoyé » (`reminder_log`). Aucun envoi automatique.
- Une promesse de paiement a une date ; elle apparaît dans la liste de rappels du caissier à cette date.

## 8. Endpoints (phase 1, préfixe /api/v1)

- **Auth** : `POST /auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/password/forgot`, `/auth/password/reset` ; `GET /me`.
- **Écoles** (super admin) : `POST /schools`, `GET /schools` ; **école courante** : `GET` et `PATCH /school`.
- **Utilisateurs** : CRUD sur `/users` (directeur).
- **Structure** : `/academic-years`, `/terms`, `/levels`, `/classrooms` (CRUD, `POST /academic-years/{id}/close`).
- **Élèves** : `/students` (liste avec recherche, création, détail, modification, archivage), `/students/{id}/enrollments`, `/students/{id}/guardians`, `POST /students/import` (CSV, paramètre `dry_run=true` pour prévisualiser), `GET /students/{id}/statement`.
- **Frais** : `/fee-types`, `/fee-schedules`, `POST /enrollments/{id}/generate-fees`, `/enrollments/{id}/discounts`.
- **Paiements** : `POST /payments`, `GET /payments`, `GET /payments/{id}`, `POST /payments/{id}/cancellation-requests`, `POST /cancellation-requests/{id}/approve`, `/reject`.
- **Reçus** : `GET /receipts/{id}/pdf`, `GET /public/receipts/verify`.
- **Caisse** : `POST /cash-closings`, `GET /cash-closings`, `POST /cash-closings/{id}/approve`.
- **Impayés et relances** : `GET /overdue` (filtres classe, niveau, ancienneté, montant), `/reminder-templates`, `POST /reminders/prepare`, `POST /reminders/{id}/mark-sent`, `/payment-promises`.
- **Tableau de bord** : `GET /dashboard/summary`, `GET /dashboard/by-classroom`.
- **Exports** : `GET /exports/payments?format=csv|xlsx`, `GET /exports/overdue?format=csv|xlsx`.
- `GET /health` sans authentification et sans accès à la base ; `GET /health/db` (rôle `super_admin`) vérifie aussi la base.

Générer et garder à jour `docs/API.md` à partir de l'OpenAPI.

## 9. Frontend (à partir du jalon M6)

- Mobile d'abord, composants DaisyUI, gros boutons, texte lisible, états de chargement (squelettes), toasts d'erreur et de succès, aucune action destructive sans confirmation.
- Routes protégées par rôle. Jetons gérés proprement (rafraîchissement automatique, déconnexion si échec).
- Fonctions utilitaires : `formatFcfa(n)`, `formatDateFr(d)`, `normalizeTogoPhone(s)`.
- Pages : Connexion, Tableau de bord, Élèves (liste, fiche, import), Frais et barèmes, **Encaisser** (écran principal : recherche élève, solde, montant, moyen, validation, reçu en un clic), Reçus, Impayés et relances, Caisse, Rapports, Paramètres (école, utilisateurs, modèles de messages).
- Documenter les objets de l'API en JSDoc (`@typedef`) à partir du schéma OpenAPI, dans `src/lib/api/types.js`. Aucune règle financière dupliquée côté client : le serveur est l'autorité.
- Cloudflare Pages : commande de build `npm run build`, dossier `dist`, fichier `public/_redirects` contenant `/* /index.html 200` (sinon React Router renvoie des erreurs 404 au rafraîchissement). L'URL de l'API vient de `VITE_API_URL`, jamais écrite en dur.
- Authentification : jeton d'accès gardé en mémoire, jeton de rafraîchissement dans un cookie `httpOnly`, `Secure`, `SameSite=Lax`, posé sur le domaine parent (`app.` et `api.` partagent le même domaine).


### Charte graphique

- **Police** : Quicksand, auto-hébergée avec Fontsource (graisses 500, 600 et 700, sous-ensemble latin). Jamais de Google Fonts. Numéros de reçu et références de transaction en police à chasse fixe (`font-mono`). Montants avec `tabular-nums` : vérifier l'alignement des colonnes.
- **Un seul fichier de thème**, `src/styles/theme.css` (variables CSS), relié à Tailwind et à un thème DaisyUI nommé `scolarite`, en suivant la documentation des versions installées. Aucune couleur, police ou espacement écrit en dur dans un composant.
- **Palette validée par l'utilisateur** :
  - `--color-bg` `#F3F4F6` : fond du body (« blanc cendré »).
  - `--color-surface` `#FFFFFF` et `--color-border` `#E5E7EB` : cartes, tableaux, barre latérale, séparateurs.
  - `--color-text` `#1F2937` et `--color-text-muted` `#4B5563`.
  - `--color-primary` `#1D4ED8`, `--color-primary-hover` `#1E40AF`, `--color-primary-soft` `#DBEAFE` (fond de l'élément actif du menu).
  - `--color-success` `#15803D` (payé), `--color-warning` `#B45309` (partiel), `--color-danger` `#B91C1C` (impayé, retard, annulation), `--color-info` `#0369A1`.
- Un statut n'est jamais signalé par la couleur seule : composant `StatusBadge` avec couleur, icône et texte (« Payé », « Partiel », « En retard »).
- Contraste texte/fond d'au moins 4,5 pour 1, cibles tactiles d'au moins 44 px, taille de base 16 px.
- Reçus PDF : même identité sobre ; Quicksand optionnelle (fichier TTF embarqué dans ReportLab), sinon Helvetica.

### Mise en page et barre latérale

- `AppShell` (`components/layout/`) = barre latérale + barre supérieure + zone de contenu sur fond `--color-bg`, avec des cartes blanches. Toutes les pages connectées l'utilisent.
- **Ordinateur (1024 px et plus)** : barre latérale fixe, **ouverte** (environ 256 px, icône et libellé) ou **réduite** (environ 72 px, icônes seules avec info-bulle). Bouton de bascule : `ChevronsLeft` pour réduire (`<`), `ChevronsRight` pour ouvrir (`>`). L'état est mémorisé par utilisateur dans `localStorage`, toujours dans un `try/catch`.
- **Téléphone et tablette (moins de 1024 px)** : barre latérale **fermée par défaut**, ouverte en panneau superposé par un bouton `>` de la barre supérieure, fermée par `<`, par un toucher sur le fond grisé, par la touche Échap et après chaque navigation. Le défilement de la page est bloqué tant que le panneau est ouvert.
- Accessibilité : `aria-expanded`, `aria-controls`, libellés « Ouvrir le menu » et « Réduire le menu », focus gardé dans le panneau mobile, animation courte et désactivée si `prefers-reduced-motion`.
- Le menu est défini une seule fois dans `src/config/navigation.js` (libellé, route, icône, rôles autorisés). Ajouter une page = ajouter une entrée.
- État géré par les hooks partagés `useDisclosure` et `useMediaQuery`.

### Icônes

- Bibliothèque unique : `lucide-react`. Import nominatif de chaque icône, jamais d'import global. Taille 20 px par défaut, `strokeWidth` 1.75, couleur héritée du texte.
- Fichier central `src/components/ui/icons.js` qui réexporte chaque icône sous un nom métier, par exemple `export { Banknote as PaymentIcon } from "lucide-react"`. Les pages importent depuis ce fichier. Vérifier les noms dans la version installée : certaines icônes sont renommées d'une version à l'autre.
- Interdits : émojis, images générées par IA, autres bibliothèques d'icônes mélangées.
- Une icône seule (sans texte) a toujours un `aria-label` ou une info-bulle.

### Composants réutilisables et organisation du code

```
src/
├── app/                 # routeur, fournisseurs (Query, Auth), point d'entrée
├── components/
│   ├── ui/              # briques génériques : Button, Input, Table, Modal, icons.js...
│   └── layout/          # AppShell, Sidebar, Topbar, PageHeader
├── features/            # un dossier par domaine : students, fees, payments, reminders, dashboard, settings
│   └── students/        # api.js, hooks.js, schemas.js, components/, pages/
├── hooks/               # useDisclosure, useMediaQuery, useDebounce, useLocalStorage
├── lib/                 # api/client.js, api/types.js (JSDoc), format.js, permissions.js
├── config/              # navigation.js
└── styles/              # theme.css, fonts.css
```

- Un composant par fichier, nom en PascalCase, extension `.jsx`. Un hook par fichier, `useXxx.js`.
- Si le même bloc d'interface apparaît deux fois, l'extraire en composant : `components/ui/` pour les briques génériques, `features/<domaine>/components/` pour les briques métier. C'est une obligation de maintenance, pas une option.
- Les composants de `ui/` ne contiennent aucune règle métier ni appel d'API : uniquement des props, documentées en JSDoc, avec des valeurs par défaut explicites.
- Une feature n'importe jamais le code interne d'une autre feature : ce qui est partagé va dans `components/`, `hooks/` ou `lib/`.
- Composants de base à créer au début de M6, avant toute page métier : `Button`, `IconButton`, `Input`, `Select`, `Textarea`, `FormField`, `MoneyInput`, `PhoneInput`, `Card`, `Badge`, `StatusBadge`, `Table`, `ResponsiveTable` (cartes sur téléphone), `Pagination`, `SearchInput`, `Modal`, `ConfirmDialog`, `Toast`, `Spinner`, `Skeleton`, `EmptyState`, `ErrorState`, `PageHeader`, `StatCard`, `AppShell`, `Sidebar`, `Topbar`.
- Page `/design`, réservée au développement, qui affiche tous les composants avec leurs variantes, pour les vérifier visuellement et éviter les doublons.
- Formulaires : `react-hook-form` et `zod`, messages d'erreur en français.
- Appels API : un fichier `api.js` par feature qui utilise le client commun `lib/api/client.js` ; hooks TanStack Query dans `hooks.js`.
- Tailwind : les classes utilitaires vivent dans les composants `ui/`. Les pages assemblent des composants et évitent les longues chaînes de classes.
- Avant de terminer une page ou un composant : `npm run lint` propre, test à 360 px de large et sur ordinateur, aucune couleur ou police en dur.

## 10. Jalons de construction

Chaque jalon se termine par : tests verts, `docs/API.md` à jour, résumé dans le format de la section 2.

- **M0 – Socle** : dépôt, `docker-compose` (api, db, mailpit), `Dockerfile` du backend, configuration, `GET /health`, Alembic initialisé, `pytest` avec base de test PostgreSQL, CI, `Makefile`.
- **M1 – Authentification, rôles, multi-écoles, audit** : tests d'isolation et de permissions. Commande `python -m app.cli create-superadmin` pour créer le premier compte (aucun compte par défaut).
- **M2 – Structure scolaire, élèves, parents, import CSV** : tests d'import avec erreurs ligne par ligne.
- **M3 – Frais, barèmes, échéanciers, remises** : tests de génération idempotente et d'arrondi.
- **M4 – Cœur financier** : paiements, imputation, reçus numérotés, PDF, annulation avec validation, idempotence, clôture de caisse. Tests de concurrence et de cohérence des soldes.
- **M5 – Impayés, relances, promesses, tableau de bord, exports.**
- **M6 – Frontend** : d'abord le socle d'interface (thème, polices, icônes, `AppShell` avec barre latérale, composants de `components/ui/`, page `/design`), puis page par page dans l'ordre : connexion, élèves, frais, encaisser, impayés, tableau de bord, paramètres.
- **M7 – Durcissement et déploiement** : revue de sécurité, performances (index, requêtes lentes), services externes branchés (R2, Brevo), sauvegarde quotidienne automatique vers R2 avec restauration testée, déploiement sur Cloudflare Pages, Render et Neon selon la section 14, `docs/DEPLOIEMENT.md` rédigé, données de démonstration (`make seed`).

Critères d'acceptation du MVP (à vérifier à la fin de M7) :
- Paiement partiel puis complémentaire : soldes, imputations et reçus corrects.
- Numéros de reçus sans doublon ni trou, même en concurrence.
- Annulation impossible sans validation du directeur, trace complète.
- Aucun accès croisé entre écoles (test automatique).
- Import de 300 élèves en moins de 2 minutes avec rapport d'erreurs clair.
- Liste des impayés par classe en moins de 3 secondes pour 1 500 élèves.
- Une sauvegarde se restaure sur un environnement vierge.
- Le déploiement de production fonctionne de bout en bout (frontend, API, base, fichiers, e-mail) et `GET /health` répond.
- Un e-mail de réinitialisation de mot de passe arrive via Brevo depuis le domaine d'envoi authentifié.

## 11. Tests

- Base PostgreSQL réelle pour les tests (pas de SQLite). Fabriques de données dans `tests/factories.py`.
- Couverture visée supérieure à 90 % sur `services/` financiers.
- Tests obligatoires : génération d'échéancier, remise et arrondi, imputation (exacte, partielle, multiple, excédent refusé, avance autorisée), annulation et recalcul, numérotation concurrente, idempotence, isolation entre écoles pour chaque ressource, permissions par rôle, import CSV, normalisation des numéros de téléphone, calcul du retard.
- Un bogue corrigé = un test de non-régression ajouté.
- Jamais de test désactivé, ignoré ou affaibli pour obtenir un résultat vert : en cas de blocage, expliquer le problème.

## 12. Définition de « terminé » pour une tâche

- Le comportement demandé fonctionne et a été exécuté, pas seulement écrit.
- Tests ajoutés et verts, `make lint` propre.
- Migration Alembic créée si le schéma change, réversible, jamais de modification d'une migration déjà appliquée.
- Droits et filtrage par `school_id` vérifiés.
- Audit ajouté pour toute action financière ou de configuration.
- Documentation mise à jour (`docs/API.md`, `docs/DECISIONS.md` si une décision a été prise).
- Pour le frontend : composants existants réutilisés, aucune couleur ou police en dur, vérifié à 360 px de large et sur ordinateur, `npm run lint` propre.

## 13. Interdits

- Supprimer physiquement des données financières ou des élèves.
- Utiliser des nombres à virgule pour de l'argent.
- Faire confiance à un `school_id` envoyé par le client.
- Écrire des secrets, mots de passe ou jetons dans le code, les logs ou les commits.
- Contourner une règle de gestion « pour aller plus vite ».
- Ajouter des fonctionnalités hors périmètre (comptabilité générale, paie, e-learning, application native).
- Détenir ou faire transiter des fonds de parents : la plateforme enregistre et rapproche, elle ne conserve jamais l'argent.
- Écrire sur le disque du serveur des fichiers à conserver : il est éphémère.
- Utiliser SMTP en production, ou stocker reçus, sauvegardes et photos d'élèves sur un service d'images public.
- Écrire du TypeScript, mélanger plusieurs bibliothèques d'icônes, utiliser des émojis ou des images générées à la place d'icônes, ou écrire une couleur ou une police en dur dans un composant.
- Copier-coller un bloc d'interface au lieu d'en faire un composant réutilisable.
- Lancer des migrations automatiquement et en parallèle depuis plusieurs instances de l'API.

## 14. Déploiement et services externes

**Architecture cible**
- **Frontend** : Cloudflare Pages, build Vite, domaine `app.<domaine>`.
- **API** : Render, service web Docker, domaine `api.<domaine>`. Instance payante dès que l'outil sert à une vraie caisse. Région : Francfort si disponible.
- **Base** : Neon PostgreSQL 16, même région que l'API, `sslmode=require`. Utiliser la chaîne de connexion « pooled » pour l'API et la chaîne directe pour `pg_dump` et les migrations.
- **Fichiers et sauvegardes** : Cloudflare R2, deux buckets privés : `scolarite-private` et `scolarite-backups`.
- **E-mails** : Brevo par API HTTPS. Domaine d'envoi authentifié (SPF, DKIM, DMARC) dans le DNS Cloudflare.
- **Images publiques (optionnel)** : Cloudinary, logos seulement.
- **DNS et TLS** : Cloudflare. `app.` et `api.` sous le même domaine parent, pour que les cookies fonctionnent en « même site ».

**Limites des plans gratuits** (à revérifier à la date du déploiement, elles changent)
- Render gratuit : arrêt après 15 minutes sans trafic, réveil d'environ une minute, disque éphémère, ports SMTP bloqués, non prévu pour la production.
- Neon gratuit : 1 Go de stockage, 100 heures de calcul par mois, mise en veille après 5 minutes, restauration instantanée limitée à 6 heures.
- Brevo gratuit : 300 e-mails par jour, mention « Sent with Brevo » dans les messages.
- R2 gratuit : 10 Go de stockage par mois.
- Cloudinary gratuit : 25 crédits par mois, images de 10 Mo au plus.

Conséquence : le plan gratuit est acceptable pour le développement et les démonstrations. Un pilote avec un vrai caissier exige une instance Render payante.

**Dockerfile du backend**
- Image `python:3.12-slim`, utilisateur non root, installation des dépendances depuis `pyproject.toml`.
- Commande de démarrage : `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`. Une seule instance de l'API en MVP, donc pas de migrations concurrentes.
- Health check sur `/health`. Tester l'image en local avec Docker Compose avant tout déploiement.

**Variables d'environnement** (liste à garder dans `.env.example`, valeurs jamais dans le dépôt)
```
APP_ENV=production
DATABASE_URL=postgresql+psycopg://<utilisateur>:<mot_de_passe>@<hôte-pooled>/<base>?sslmode=require
JWT_SECRET=
JWT_ACCESS_MINUTES=15
JWT_REFRESH_DAYS=7
RECEIPT_HMAC_SECRET=
COOKIE_DOMAIN=.<domaine>
CORS_ORIGINS=https://app.<domaine>
PUBLIC_API_URL=https://api.<domaine>
EMAIL_BACKEND=brevo            # smtp en local avec Mailpit
BREVO_API_KEY=
MAIL_FROM_EMAIL=
MAIL_FROM_NAME=
R2_ACCOUNT_ID=
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_PRIVATE=scolarite-private
R2_BUCKET_BACKUPS=scolarite-backups
CLOUDINARY_URL=                # optionnel
```
Côté frontend : `VITE_API_URL` uniquement.

**Sauvegardes (obligatoires avant tout pilote)**
- Workflow GitHub Actions `backup.yml`, planifié chaque nuit : `pg_dump` (format custom, client de même version majeure que le serveur) depuis la chaîne directe de Neon, stockée en secret GitHub.
- Chiffrement avec `age` (clé publique dans le workflow, clé privée conservée hors du dépôt par le propriétaire), puis envoi vers `scolarite-backups` avec un client compatible S3 et l'endpoint R2.
- Rétention : 30 sauvegardes quotidiennes et 12 mensuelles, nettoyage par script.
- Une procédure de restauration écrite dans `docs/DEPLOIEMENT.md`, exécutée sur une base vierge avant le pilote, puis chaque mois. Une sauvegarde jamais restaurée n'est pas une sauvegarde.
- Jeton R2 de la sauvegarde limité au bucket `scolarite-backups`.

**Surveillance**
- Ping externe de `/health` toutes les 10 minutes (cron-job.org ou équivalent), avec alerte en cas d'indisponibilité. En plan gratuit, il garde aussi l'API éveillée.
- Logs structurés sans donnée personnelle. Alerte sur les erreurs serveur.

**Sécurité du déploiement**
- Secrets uniquement dans les tableaux de bord de Render, GitHub et Cloudflare. Jetons R2 limités à un bucket. Rotation immédiate en cas de fuite.
- HTTPS partout, HSTS, CORS limité à l'origine exacte du frontend, cookies `Secure`.
- Aucun compte par défaut : le premier compte est créé avec `python -m app.cli create-superadmin`.

**Procédure de mise en production (dans cet ordre)**
1. Créer le projet Neon et noter les deux chaînes de connexion.
2. Créer les buckets R2 et leurs jetons limités.
3. Authentifier le domaine d'envoi chez Brevo, créer la clé API.
4. Créer le service Render depuis le dépôt (Docker), renseigner les variables, ajouter le domaine `api.<domaine>`.
5. Créer le projet Cloudflare Pages, renseigner `VITE_API_URL`, ajouter le domaine `app.<domaine>`.
6. Créer le premier compte, puis une école de test.
7. Vérifier de bout en bout : connexion, création d'un élève, paiement, reçu PDF, e-mail de test, sauvegarde et restauration.

**Passage au payant (quand le pilote devient réel)**
- Render : instance payante pour supprimer la mise en veille et autoriser les ports SMTP si besoin.
- Neon : plan Launch (paiement à l'usage), mise en veille désactivable.
- Brevo : plan Starter pour supprimer le plafond quotidien et la mention Brevo.


## 15. Phases suivantes (ne rien commencer sans accord explicite de l'utilisateur)

**Phase 2**
- Paiement mobile money via un agrégateur agréé (T-Money, Flooz) : lien de paiement, webhook signé et vérifié, idempotent, rapprochement automatique avec génération du reçu. Frais de passerelle configurables (école ou parent).
- Portail parents (situation, échéances, paiement, reçus).
- Relances automatiques planifiées avec limite d'un message automatique par parent et par jour (Redis et worker). Render n'offre pas de plan gratuit pour les workers : prévoir une instance payante ou une tâche planifiée GitHub Actions.
- PWA installable avec consultation hors ligne.

**Phase 3**
- Notes et bulletins : matières, coefficients, évaluations, moyennes, rangs, appréciations, bulletins PDF trimestriels, saisie par les enseignants, verrouillage par période.
- Présences et communication aux parents.

## 16. Quand demander à l'utilisateur au lieu de décider

- Une règle de remise, de bourse ou d'imputation qui n'est pas décrite ici.
- Le format exact d'un reçu, d'un bulletin ou d'un export demandé par une école.
- Le choix de l'agrégateur de paiement, de l'hébergeur ou d'un service payant.
- Toute opération irréversible sur des données existantes.
- Un conflit entre ce skill et le cahier des charges.
- Le choix du nom de domaine, le passage à un plan payant (Render, Neon, Brevo) ou l'ajout d'un nouveau service externe.
