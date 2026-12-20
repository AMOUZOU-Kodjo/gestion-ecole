# Décisions et points à confirmer

Mémoire des choix pris pendant la construction. Une règle métier absente du cahier des charges est **signalée ici, jamais devinée** (voir `SKILL.md` §1.5 et §16).

Statuts : **Accepté** = appliqué dans le code · **À confirmer** = en attente d'un accord de l'utilisateur ou d'une école pilote.

## Décisions acceptées

| ID | Décision | Date |
| --- | --- | --- |
| D001 | Le cahier des charges est déplacé vers `docs/CAHIER_DES_CHARGES.md` pour respecter le protocole du skill. Son contenu n'est pas modifié. | 20/12/2026 |
| D002 | Le jalon M0 est un **socle technique uniquement** : configuration, `/health` sans base, Alembic initialisé, tests, lint, CI, Docker Compose, Makefile. Aucune règle financière n'est codée dans ce jalon. | 20/12/2026 |
| D003 | `GET /health` répond sans authentification et **sans ouvrir de connexion** à la base. Un test le prouve. `/health/db` (rôle `super_admin`) sera ajouté en M1. | 20/12/2026 |
| D004 | La cible du projet reste **Python 3.12**. L'environnement local fournit Python 3.14 par défaut ; les vérifications utilisent un environnement `uv` en 3.12.8. Docker n'est pas installé localement : les conteneurs sont décrits, non exécutés ici. | 20/12/2026 |
| D005 | Les erreurs d'API utilisent dès M0 le format uniforme `{ "error": { "code", "message", "details" } }`, pour ne pas avoir à le refactoriser plus tard. | 20/12/2026 |
| D006 | **Tous les rôles** (`super_admin`, `director`, `accountant`, `secretary`, `teacher`, `parent`) sont modélisés et contrôlés dès M1, simultanément. Les routes des phases 2 et 3 restent fermées jusqu'aux jalons qui les créent. Décision prise par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D007 | Les tests utilisent une **vraie base PostgreSQL**, jamais SQLite. Une instance locale isolée sert les tests sur le port 55432 via `TEST_DATABASE_URL` ; la CI utilise son service PostgreSQL sur le port 5432. | 20/12/2026 |
| D008 | L'URL Neon fournie par l'utilisateur est la base de **production** (`DATABASE_URL`), stockée uniquement dans `.env` (non versionné). `TEST_DATABASE_URL` reste une base locale isolée : la fixture de test fait `drop_all` et ne doit jamais viser Neon. Le reste de la configuration de déploiement (`APP_ENV`, e-mails, secrets) reste à aligner séparément. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D009 | L'import CSV du jalon M2 crée **uniquement les élèves**, sans créer ni lier de comptes parents. Le rattachement des parents se fera dans une étape séparée, non dans l'import. Confirmé par l'utilisateur le 20/12/2026 (« la production sans parents »). | 20/12/2026 |
| D010 | Le bucket R2 privé de production est `gestion-ecole`, sur l'endpoint S3 Cloudflare fourni. L'identifiant de compte est stocké dans `.env` (non versionné) et l'endpoint est dérivé de `R2_ACCOUNT_ID`. Les clés d'accès restent à renseigner. | 20/12/2026 |
| D011 | Les fichiers privés et les sauvegardes utilisent **le même bucket** `gestion-ecole`, distingués par les préfixes `recus/` et `backups/`. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D012 | Le matricule élève suit le format `AAAA-NNNN` : `AAAA` est l'année scolaire de début, `NNNN` un compteur à 4 chiffres **par école et par année scolaire**, jamais réutilisé. Exemple : `2026-0001`. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D013 | Les écritures de structure, élèves et parents (M2) sont limitées au **directeur** et à la **secrétaire**, conformément au cahier (F2/F3). Les rôles comptable, enseignant et parent n'y ont pas accès dans ce jalon. | 20/12/2026 |
| D014 | Le CSV d'import élèves utilise les en-têtes exacts `last_name;first_name;birth_date;sex;classroom;status` (séparateur `;`, UTF-8 avec BOM toléré). Le matricule est généré (D012) sur l'année scolaire courante ; `status` accepte `enrolled`, `transferred`, `dropped` (vide = `enrolled`) ; `classroom` est le nom exact d'une classe de l'année courante et toute ambiguïté est signalée ligne par ligne. Aucun parent n'est créé (D009). Ancien point P014, confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D015 | Aucune route `DELETE` n'est exposée en M2 pour les périodes, niveaux et classes : le cahier ne définit pas leur historisation et les données dépendantes restent protégées par des clés étrangères. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D016 | Le backend est déployé sur Render par le blueprint `render.yaml` (Docker, Francfort, plan `free` pour les essais). `DATABASE_URL` pointe sur Neon et est saisie dans le dashboard ; `JWT_SECRET` et `RECEIPT_HMAC_SECRET` sont générés par Render. Les migrations sont jouées au démarrage par le `CMD` du Dockerfile, et les premiers comptes (super-admin, directeur) sont créés par `app.cli` sans modifier les autorisations des routes (D013). | 20/12/2026 |
| D017 | M3 : montants entiers en FCFA (`BIGINT`, jamais `float`/`Decimal` pour le calcul), total d'un barème égal à la somme de ses tranches, génération idempotente par `(inscription, tranche)`, une seule remise par inscription, répartition sans perte : montant fixe au prorata du solde impayé, pourcentage arrondi à l'entier avec les restes d'arrondi attribués en priorité à la dernière tranche (sans rendre une échéance négative). Les écritures de frais restent limitées au directeur et à la secrétaire (D013). Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D018 | Le modèle `discount` du skill n'a pas de `fee_type_id` : en M3 la remise s'applique donc à **toutes les échéances impayées de l'inscription**, et non à un seul type de frais. Une remise par type de frais reste à spécifier si besoin (P002). | 20/12/2026 |
| D019 | Le seuil de remise « director only » n'étant pas chiffré, toute remise en M3 exige le rôle `director` et est journalisée avec `approved_by`. P002 reste partiellement ouvert sur le seuil et la remise par type de frais. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D020 | Aucune bourse ni remise fratrie en M3 : le modèle `discount` ne couvre que `amount` et `percent`, conformément au skill. P009 reste ouvert et sera traité séparément. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D021 | M4 : les reçus portent le format `R-AAAA-000123`, séquentiel sans trou par école et par **année scolaire**. Le compteur est verrouillé par `SELECT ... FOR UPDATE` et incrémenté dans la transaction du paiement. P001 est ainsi tranché. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D022 | M4 : une avance est stockée dans `payment.unallocated_amount` ; aucune échéance ne devient négative, le solde élève reste positif ou nul. Un paiement supérieur au solde est refusé sauf `allow_advance: true`. P003 est ainsi tranché. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D023 | M4 : seuls `accountant` et `director` accèdent aux écritures de caisse (paiements, reçus, annulations, clôtures). L'annulation suit RG9 : le comptable demande, le directeur approuve ou rejette ; aucune suppression physique (RG6). Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D024 | M4 : chaque paiement exige un en-tête `Idempotency-Key` propre à l'école ; une clé rejouée renvoie la réponse mémorisée (200) sans créer de second reçu. Les modifications financières sont journalisées avec acteur, date, IP et valeurs avant/après (RG7). | 20/12/2026 |
| D025 | M4 : le QR code du reçu pointe vers `GET /public/receipts/verify` avec une signature HMAC de `RECEIPT_HMAC_SECRET` (`school_id:numéro`), comparée à temps constant. Le PDF A5 est généré à la demande, jamais stocké. | 20/12/2026 |
| D026 | M5 : le journal des encaissements, l'état des impayés et la situation par élève sont exportables en **CSV (séparateur `;`), XLSX et PDF** ; la situation est renvoyée en JSON par défaut. Chaque export est journalisé (RG7). P004 est tranché. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D027 | M5 : RG11 est exposé par `PATCH /reminders/{id}` tant que le statut est `pending` ; `POST /reminders/{id}/mark-sent` verrouille ensuite la relance. Le texte saisi lors du PATCH est rendu avec les cinq variables autorisées, comme à la préparation. Aucun envoi automatique : l'API ne produit que le texte et le lien `https://wa.me/228XXXXXXXX?text=...`, avec numéros togolais normalisés ; un numéro invalide est ignoré sans bloquer la préparation. P006 est tranché. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D028 | M5 : lecture des impayés, relances, promesses, situations, dashboard et exports pour `director`, `accountant` et `secretary` ; création/modification pour `director` et `accountant`. `teacher` et `parent` sont exclus en phase 1 (portail parents en phase 2). Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D029 | M5 : les périodes du dashboard sont calendaires — jour courant, semaine lundi→dimanche, mois civil — cohérentes avec la clôture de caisse. « Attendu » = somme des échéances non annulées après remises (plafonnée à zéro par échéance pour rester cohérente avec `balance_of`), « encaissé » = somme de `amount_paid`, « impayé » = différence ; le taux est un pourcentage arrondi à 2 décimales. Les encaissements jour/semaine/mois comptent les paiements `valid` par `paid_at` UTC. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D030 | M5 : une promesse suit un statut **manuel** (`pending`, `fulfilled`, `cancelled`) sans rapprochement automatique avec un paiement. `GET /payment-promises?due_only=true` affiche les rappels du caissier à la date promise. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |
| D031 | M5 : `POST /reminders/prepare` accepte une liste explicite de `student_ids` ; sans liste, les filtres de `/overdue` sont appliqués. Une seule relance par élève, sur le solde le plus élevé. Si aucun parent n'est lié, un brouillon est créé avec le nom « Parent » et sans lien WhatsApp. Confirmé par l'utilisateur le 20/12/2026. | 20/12/2026 |

## Points à confirmer avec l'utilisateur

Ces sujets sont des écarts entre le cahier et le skill, ou des hypothèses du cahier. **Aucun choix n'est fait ici.**

| ID | Sujet | Pourquoi il faut trancher |
| --- | --- | --- |
| P002 | Remises : seuil chiffré déclenchant l'approbation director, et remise limitée à un type de frais | La répartition et l'arrondi sont tranchés (D017/D018/D019) ; le seuil reste à chiffrer avec une école pilote. |
| P005 | Partage du reçu au parent via WhatsApp (F5.4) | Aucun endpoint dédié dans la liste du skill. |
| P007 | Réinitialisation du mot de passe par le directeur (F1.4) | Seuls `forgot` et `reset` sont listés. |
| P008 | Reprise des soldes à l'ouverture de l'année suivante (F2.3) | `POST /academic-years/{id}/close` existe, la reprise n'est pas décrite. |
| P009 | Bourses et remise fratrie (F4.4) | Le modèle `discount` ne les distingue pas. |
| P011 | Nom commercial et nom de domaine | Les buckets, préfixes et clés d'accès R2 sont renseignés (D010, D011). |
| P012 | Prix, agrégateur de paiement, plans payants, formalités juridiques sur les mineurs, calendrier et modèle de bulletin | Questions ouvertes du cahier (§15) ; le skill interdit de les trancher seul. |

## Procédure

Toute décision prise au cours d'un jalon est ajoutée à ce fichier **dans le commit qui l'applique**, avec son identifiant (`D006`, etc.) et sa date. Un point `Pxxx` passe en décision acceptée uniquement après accord explicite de l'utilisateur.
