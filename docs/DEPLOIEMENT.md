# Déploiement et exploitation (M7)

Ce document est la procédure de référence. `docs/DEPLOY_RENDER.md` garde l'historique
des essais Render. Les secrets ne sont jamais écrits dans le dépôt.

## 1. Architecture actuelle

| Composant | Service | État |
| --- | --- | --- |
| Frontend | Cloudflare Pages, projet `sukufe` | `https://sukufe.pages.dev`, branche `master`, root `frontend`, build `npm run build`, sortie `dist` |
| API | Render, service Docker `gestion-ecole-api` | `https://gestion-ecole-api-d993.onrender.com`, santé `/health` |
| Base | Neon PostgreSQL 16 | `DATABASE_URL` (pooled) dans Render, chaîne directe en secret GitHub pour `pg_dump` |
| Fichiers | Cloudflare R2 `gestion-ecole` | préfixes `recus/` et `backups/` (D010, D011) |
| E-mails | Brevo API HTTPS | code en place, domaine d'envoi et clé à valider dans le dashboard |
| Sauvegardes | GitHub Actions → R2 | `.github/workflows/backup.yml`, quotidien 02:00 UTC |

Le frontend et l'API ne partagent pas encore le même domaine parent ; le cookie de
rafraîchissement fonctionne avec `CORS_ORIGINS=https://sukufe.pages.dev` et HTTPS.
Un domaine parent commun (`app.`/`api.`) reste recommandé avant le pilote (P011).

## 2. Variables et secrets

### Application (Render, dashboard)

- `APP_ENV=production`
- `LOG_LEVEL=INFO`, `SLOW_REQUEST_MS=1000` (journalisation structurée, sans donnée personnelle)
- `DATABASE_URL` : chaîne Neon pooled, avec `sslmode=require`
- `JWT_SECRET`, `RECEIPT_HMAC_SECRET` : générés par Render
- `CORS_ORIGINS=https://sukufe.pages.dev,http://localhost:5173`
- `PUBLIC_API_URL=https://gestion-ecole-api-d993.onrender.com`
- `FRONTEND_URL=https://sukufe.pages.dev`
- `EMAIL_BACKEND=brevo`, `BREVO_API_KEY`, `MAIL_FROM_EMAIL`, `MAIL_FROM_NAME`

### Build Cloudflare Pages

- `VITE_API_URL=https://gestion-ecole-api-d993.onrender.com`
  (valeur figée au build : changer l'API exige un nouveau déploiement).

### GitHub Actions (secrets du dépôt)

- `NEON_DATABASE_URL_DIRECT` : chaîne directe Neon pour `pg_dump`, jamais la chaîne pooled.
- `R2_ACCOUNT_ID`
- `R2_BACKUP_ACCESS_KEY_ID` / `R2_BACKUP_SECRET_ACCESS_KEY` : jeton limité au bucket de sauvegarde.
- `R2_BACKUP_BUCKET=gestion-ecole`
- `AGE_PUBLIC_KEY` : clé publique `age`.

La clé privée `age` reste chez le propriétaire, hors du dépôt. Aucune clé API, aucun
mot de passe et aucun jeton ne doivent apparaître dans un commit, un log ou une issue.

## 3. Mise en production

1. Créer le projet Neon et relever les deux chaînes de connexion.
2. Créer le bucket R2 privé et un jeton backup limité à ce bucket.
3. Générer la paire de clés `age` localement :
   `age-keygen -o age-key.txt` puis `age-keygen -y age-key.txt`.
4. Renseigner les secrets GitHub ci-dessus.
5. Déployer l'API Render depuis `master` ; vérifier `/health` puis `/docs`.
6. Déployer le frontend Cloudflare Pages ; vérifier `/connexion`.
7. Créer le premier compte : `make create-superadmin` (aucun compte par défaut).
8. Créer une école puis son directeur via `python -m app.cli create-director`.
9. Pour une démonstration seulement : `make seed` crée `École Démo` et les comptes
   `demo-*@exemple.tg` avec le mot de passe `Demo2026!`. La commande est idempotente,
   ne crée pas de super-admin, ne touche pas aux autres écoles et **refuse de
   s'exécuter en production sans `--force`** (à n'utiliser que sur une base de test).
10. Vérifier : connexion, élève, frais, encaissement, reçu PDF, relance, export,
    e-mail de réinitialisation, sauvegarde puis restauration.

Passer au payant avant un vrai pilote : instance Render payante (plus de veille),
Neon Launch, Brevo Starter, comme prévu au cahier des charges §16.

## 4. Sauvegardes

Le workflow `.github/workflows/backup.yml` :

1. exporte Neon avec `pg_dump --format=custom --no-owner --no-privileges` ;
2. chiffre le fichier avec `age -r "$AGE_PUBLIC_KEY"` ;
3. supprime immédiatement le fichier en clair ;
4. dépose deux objets dans R2 : `backups/daily-<horodatage>.dump.age` et
   `backups/monthly-<AAAA-MM>.dump.age` ;
5. applique la rétention : 30 quotidiennes et 12 mensuelles.

Les objets sont privés. L'accès de lecture se fait par URL signée de 10 minutes au
plus (`app.integrations.storage.presigned_get_url`) ou par le jeton backup GitHub.

### Restauration sur une base vierge

```bash
cd backend
../.venv/bin/python -m scripts.backup_r2 download backups/daily-20261221T020000Z.dump.age /tmp/backup.dump.age
age -d -i /chemin/hors-depot/age-key.txt -o /tmp/backup.dump /tmp/backup.dump.age
pg_restore --clean --if-exists --no-owner --no-privileges \
  --dbname 'postgresql+psycopg://.../scolarite_restauration' /tmp/backup.dump
DATABASE_URL='postgresql+psycopg://.../scolarite_restauration' ../.venv/bin/python -m alembic current
rm -f /tmp/backup.dump /tmp/backup.dump.age
```

La restauration doit être exécutée sur une base vierge avant le pilote, puis chaque
mois. Ne jamais la lancer sur une base existante sans accord explicite : `pg_restore
--clean` remplace les objets déjà présents.

## 5. Vérifications avant commit

```bash
cd backend
../.venv/bin/python -m ruff check . && ../.venv/bin/python -m ruff format --check . && ../.venv/bin/python -m mypy app
TEST_DATABASE_URL='postgresql+psycopg://scolarite:scolarite@localhost:55432/scolarite_test' ../.venv/bin/python -m pytest
DATABASE_URL='postgresql+psycopg://scolarite:scolarite@localhost:55432/scolarite_migrate' ../.venv/bin/python -m alembic upgrade head
DATABASE_URL='postgresql+psycopg://scolarite:scolarite@localhost:55432/scolarite_migrate' ../.venv/bin/python -m alembic check
```

La base de test et la base de vérification des migrations doivent être **distinctes** :
la fixture pytest fait `drop_all`, ce qui laisserait `alembic_version` sans ses tables
et ferait échouer `alembic check` à tort. `make seed` exige `APP_ENV=test` et une base
locale ; ne jamais le lancer avec la `DATABASE_URL` de production.

## 6. Surveillance et sécurité

- Une sonde externe interroge `GET /health` toutes les 10 minutes et alerte en cas
  d'échec. Cette route ne touche pas la base.
- Les journaux applicatifs ne contiennent ni mot de passe, ni jeton, ni donnée
  personnelle. Les secrets sont masqués par GitHub/Render/Cloudflare.
- HTTPS partout ; HSTS à activer sur Cloudflare ; CORS limité à l'origine exacte du
  frontend.
- La limitation des tentatives de connexion est en mémoire pour le MVP ; Redis est
  prévu en phase 2 si plusieurs instances API sont déployées.

## 7. Points encore à traiter avant le pilote

- Valider le domaine d'envoi Brevo (SPF, DKIM, DMARC) et recevoir un e-mail de test.
- Choisir un domaine parent commun pour `app.` et `api.` (P011).
- Exécuter une restauration réelle depuis R2 sur une base vierge ; le workflow et le
  script sont prêts, mais aucun objet de production n'a encore été restauré ici.
- Trancher les points métier ouverts dans `docs/DECISIONS.md` (P002, P005, P007,
  P008, P009, P012).
