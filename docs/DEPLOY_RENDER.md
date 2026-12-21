# Déploiement Render — backend

## 1. Principe

Le service Render exécute l'image Docker définie dans `backend/Dockerfile` : elle lance
`alembic upgrade head` puis `uvicorn` sur le port fourni par Render (`PORT`).
La base reste **Neon** (production, D008) : son URL n'est jamais écrite dans le dépôt.
Le blueprint `render.yaml` ne contient que des valeurs non secrètes ou générées par Render.

Plan `free` pour les essais : mise en veille après inactivité, premier réveil d'environ une minute.
Le cahier demande une instance payante pour un pilote avec un vrai caissier.

## État actuel (20/12/2026 — M5/M6)

Service déployé et migrations appliquées jusqu'à `head` (`0006_followup_dashboard`). La migration
a été validée en `upgrade`/`check`/`downgrade`/`upgrade` sur PostgreSQL local. Un test de bout
en bout a validé : `/health`, `/docs`, `/openapi.json`, connexion, `/me`, `/school`, création
d'année/niveau/classe, création d'élève avec matricule, recherche, inscription en doublon refusée
(409), parent et liage, import CSV `dry_run` puis réel, refus d'un `school_id` forgé (422), refus
à un enseignant (403), `/health/db` en super-admin. Le test M3 a ajouté : création d'un type de
frais et d'un barème, génération d'échéances puis second appel sans doublon, remise du directeur
à 50 % avec répartition arrondie. Le test M4 a ajouté : encaissement avec clé d'idempotence
(rejeu renvoyant la même réponse), reçu `R-2026-000001`, vérification publique HMAC, PDF A5,
demande d'annulation approuvée avec restauration du solde et reçu marqué annulé, clôture de caisse
avec écarts puis validation, `school_id` forgé refusé (422) et enseignant refusé (403). Le test M5
a ajouté : `/overdue` et `/dashboard/summary` (attendu ramené à 0 sur une échéance dont la remise
dépasse le montant), création d'un modèle, préparation/PATCH/marquage d'une relance avec verrouillage
après envoi (409), promesse enregistrée puis clôturée avec modification refusée (409), situation
élève et exports en CSV/XLSX/PDF, `school_id` forgé refusé (422) et enseignant refusé (403). Des comptes
de démonstration (`admin-render@exemple.tg`, `directeur-render@exemple.tg`, `x@exemple.tg`) existent
dans la base Neon pour ces essais ; le jeu de données de test reste dans l'école « École Test Render ».

Frontend (M6) déployé sur Cloudflare Pages : `https://sukufe.pages.dev` (projet `sukufe`, branche `master`,
répertoire `frontend`, build `npm run build`, sortie `dist`, variable `VITE_API_URL=https://gestion-ecole-api-d993.onrender.com`).
Côté Render, `CORS_ORIGINS` doit inclure `https://sukufe.pages.dev` et `FRONTEND_URL` doit pointer vers cette URL
(pour les liens de réinitialisation et les cookies/CORS). Mettre à jour ces variables dans le dashboard Render
puis redéployer/redémarrer l'API après chaque changement d'URL frontend.

## 2. Créer le service

1. Pousser `master` sur `github.com/AMOUZOU-Kodjo/gestion-ecole.git` (déjà fait pour ce jalon).
2. Render Dashboard → **New** → **Blueprint** → connecter le dépôt, branche `master`.
3. Render détecte `render.yaml` à la racine ; nommer le blueprint, par exemple `gestion-ecole`.
4. À l'invite `DATABASE_URL`, coller la chaîne Neon **avec pooler** issue de `.env`
   (`postgresql+psycopg://…?sslmode=require&channel_binding=require`). Ne jamais la committer.
5. `JWT_SECRET` et `RECEIPT_HMAC_SECRET` sont générés automatiquement par Render.
6. Appliquer le blueprint ; attendre la fin du premier déploiement.

Le service est alors disponible sur `https://gestion-ecole-api-d993.onrender.com` (suffixe attribué par Render).

## 3. Vérifier le déploiement

```bash
curl -i https://gestion-ecole-api-d993.onrender.com/health
# {"status":"ok","app":"scolarite","env":"production"}

curl -i https://gestion-ecole-api-d993.onrender.com/docs   # Swagger UI
```

La route `/health` ne touche pas Neon : elle répond même si la base est en veille.
`/health/db` demande un jeton `super_admin`.

## 4. Créer les premiers comptes (Render Shell)

Aucun compte par défaut n'est versionné. Dans Render Dashboard → service `gestion-ecole-api`
→ **Shell**, créer le super-administrateur puis le directeur de l'école de test :

```bash
python -m app.cli create-superadmin \
  --full-name "Administrateur" --email "admin@exemple.tg" --password "<mot-de-passe>"

curl -s -X POST https://gestion-ecole-api-d993.onrender.com/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"identifier":"admin@exemple.tg","password":"<mot-de-passe>"}'
# récupérer access_token

curl -s -X POST https://gestion-ecole-api-d993.onrender.com/api/v1/schools \
  -H "Authorization: Bearer <access_token>" -H 'Content-Type: application/json' \
  -d '{"name":"École Test"}'
# récupérer l'id de l'école

python -m app.cli create-director \
  --full-name "Directeur Test" --email "directeur@exemple.tg" \
  --school-id '<id-de-l-ecole>' --password '<mot-de-passe>'
```

Ces commandes n'utilisent pas l'API : elles amorcent uniquement les premiers comptes et ne
modifient pas les rôles autorisés sur les routes (D013).

## 5. Tester les routes M2

```bash
curl -s -X POST https://gestion-ecole-api-d993.onrender.com/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"identifier":"directeur@exemple.tg","password":"<mot-de-passe>"}'

TOKEN='<access_token du directeur>'
API='https://gestion-ecole-api-d993.onrender.com/api/v1'

curl -s -H "Authorization: Bearer $TOKEN" "$API/me"
curl -s -H "Authorization: Bearer $TOKEN" "$API/school"
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  "$API/academic-years" -d '{"label":"2026-2027","start_date":"2026-09-01","end_date":"2027-06-30","is_current":true}'
curl -s -H "Authorization: Bearer $TOKEN" "$API/students"
```

Le schéma exact des charges utiles est visible dans Swagger (`/docs`) et dans `docs/API.md`.

## 6. Configuration à compléter plus tard

- `CORS_ORIGINS` : remplacer `http://localhost:5173` par l'origine du frontend Cloudflare Pages
  dès son déploiement (séparer plusieurs origines par des virgules).
- `FRONTEND_URL` : même origine, utilisée pour les liens de réinitialisation.
- `BREVO_API_KEY`, `MAIL_FROM_EMAIL`, `MAIL_FROM_NAME` : renseigner quand les e-mails seront actifs
  (ports SMTP bloqués sur Render, d'où `EMAIL_BACKEND=brevo`).
- `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` : renseigner avant l'upload de fichiers ;
  buckets et préfixes sont déjà configurés dans le blueprint (D010, D011).
- Passer du plan `free` à un plan payant avant tout pilote réel.
