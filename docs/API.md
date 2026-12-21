# API — référence

> Ce fichier est généré depuis `/openapi.json` par `make api-docs`.
> Ne pas le modifier à la main.

**Titre :** API — Gestion de la scolarité  
**Version :** 0.1.0  
**Préfixe métier :** `/api/v1` (la route `/health` reste à la racine).

## Routes disponibles

| Méthode | Chemin | Résumé |
| --- | --- | --- |
| GET | `/api/v1/academic-years` | Lister les années scolaires |
| POST | `/api/v1/academic-years` | Créer une année scolaire |
| PATCH | `/api/v1/academic-years/{year_id}` | Modifier une année scolaire |
| POST | `/api/v1/academic-years/{year_id}/close` | Clôturer une année scolaire |
| POST | `/api/v1/auth/login` | Se connecter |
| POST | `/api/v1/auth/logout` | Se déconnecter |
| POST | `/api/v1/auth/password/forgot` | Demander la réinitialisation du mot de passe |
| POST | `/api/v1/auth/password/reset` | Réinitialiser le mot de passe |
| POST | `/api/v1/auth/refresh` | Rafraîchir le jeton |
| GET | `/api/v1/cancellation-requests` | Lister les demandes d'annulation |
| POST | `/api/v1/cancellation-requests/{demande_id}/approve` | Approuver une annulation (directeur) |
| POST | `/api/v1/cancellation-requests/{demande_id}/reject` | Rejeter une annulation (directeur) |
| GET | `/api/v1/cash-closings` | Lister les clôtures de caisse |
| POST | `/api/v1/cash-closings` | Clôturer la caisse d'une date |
| POST | `/api/v1/cash-closings/{closing_id}/approve` | Valider une clôture de caisse (directeur) |
| GET | `/api/v1/classrooms` | Lister les classes |
| POST | `/api/v1/classrooms` | Créer une classe |
| GET | `/api/v1/dashboard/by-classroom` | Taux de recouvrement par classe |
| GET | `/api/v1/dashboard/summary` | Tableau de bord du directeur |
| GET | `/api/v1/enrollments` | Lister les inscriptions |
| POST | `/api/v1/enrollments` | Inscrire un élève |
| PATCH | `/api/v1/enrollments/{enrollment_id}` | Modifier une inscription |
| GET | `/api/v1/enrollments/{enrollment_id}/discounts` | Lister les remises d'une inscription |
| POST | `/api/v1/enrollments/{enrollment_id}/discounts` | Accorder une remise (directeur) |
| GET | `/api/v1/enrollments/{enrollment_id}/fees` | Lister les échéances d'une inscription |
| POST | `/api/v1/enrollments/{enrollment_id}/generate-fees` | Générer les échéances d'une inscription |
| GET | `/api/v1/exports/overdue` | Exporter l'état des impayés |
| GET | `/api/v1/exports/payments` | Exporter le journal des encaissements |
| GET | `/api/v1/fee-schedules` | Lister les barèmes |
| POST | `/api/v1/fee-schedules` | Créer un barème |
| GET | `/api/v1/fee-schedules/{schedule_id}` | Lire un barème |
| GET | `/api/v1/fee-types` | Lister les types de frais |
| POST | `/api/v1/fee-types` | Créer un type de frais |
| GET | `/api/v1/guardians` | Lister les parents |
| POST | `/api/v1/guardians` | Créer un parent |
| PATCH | `/api/v1/guardians/{guardian_id}` | Modifier un parent |
| GET | `/api/v1/health` | Vérifier que l'API répond |
| GET | `/api/v1/health/db` | Vérifier la base de données (super-admin) |
| GET | `/api/v1/levels` | Lister les niveaux |
| POST | `/api/v1/levels` | Créer un niveau |
| GET | `/api/v1/me` | Lire son profil |
| GET | `/api/v1/overdue` | Lister les impayés échus |
| GET | `/api/v1/payment-promises` | Lister les promesses |
| POST | `/api/v1/payment-promises` | Enregistrer une promesse de paiement |
| PATCH | `/api/v1/payment-promises/{promise_id}` | Modifier une promesse |
| POST | `/api/v1/payment-promises/{promise_id}/close` | Clôturer une promesse |
| GET | `/api/v1/payments` | Lister les paiements de l'école |
| POST | `/api/v1/payments` | Enregistrer un paiement (clé Idempotency-Key obligatoire) |
| GET | `/api/v1/payments/{payment_id}` | Lire un paiement |
| POST | `/api/v1/payments/{payment_id}/cancellation-requests` | Demander l'annulation d'un paiement |
| GET | `/api/v1/public/receipts/verify` | Vérifier publiquement un reçu |
| GET | `/api/v1/receipts` | Lister les reçus |
| GET | `/api/v1/receipts/{receipt_id}` | Lire un reçu |
| GET | `/api/v1/receipts/{receipt_id}/pdf` | Télécharger le reçu au format PDF (A5) |
| GET | `/api/v1/reminder-templates` | Lister les modèles |
| POST | `/api/v1/reminder-templates` | Créer un modèle de message |
| DELETE | `/api/v1/reminder-templates/{template_id}` | Archiver un modèle de message |
| PATCH | `/api/v1/reminder-templates/{template_id}` | Modifier un modèle de message |
| GET | `/api/v1/reminders` | File de suivi |
| POST | `/api/v1/reminders/prepare` | Préparer une ou plusieurs relances |
| PATCH | `/api/v1/reminders/{reminder_id}` | Corriger un brouillon |
| POST | `/api/v1/reminders/{reminder_id}/mark-sent` | Confirmer l'envoi manuel d'une relance |
| GET | `/api/v1/school` | Lire le profil de son école |
| PATCH | `/api/v1/school` | Modifier le profil de son école |
| GET | `/api/v1/schools` | Lister les écoles |
| POST | `/api/v1/schools` | Créer une école |
| GET | `/api/v1/students` | Lister les élèves |
| POST | `/api/v1/students` | Créer un élève |
| POST | `/api/v1/students/import` | Importer des élèves depuis un CSV |
| GET | `/api/v1/students/search` | Rechercher un élève |
| GET | `/api/v1/students/{student_id}` | Lire un élève |
| PATCH | `/api/v1/students/{student_id}` | Modifier un élève |
| GET | `/api/v1/students/{student_id}/enrollments` | Lister les inscriptions d'un élève |
| POST | `/api/v1/students/{student_id}/enrollments` | Inscrire un élève |
| GET | `/api/v1/students/{student_id}/guardians` | Lister les parents d'un élève |
| POST | `/api/v1/students/{student_id}/guardians` | Lier un parent à un élève |
| DELETE | `/api/v1/students/{student_id}/guardians/{guardian_id}` | Délier un parent d'un élève |
| GET | `/api/v1/students/{student_id}/statement` | Situation d'un élève (JSON, CSV, XLSX ou PDF) |
| GET | `/api/v1/terms` | Lister les périodes |
| POST | `/api/v1/terms` | Créer une période |
| GET | `/api/v1/users` | Lister les utilisateurs |
| POST | `/api/v1/users` | Créer un utilisateur |
| DELETE | `/api/v1/users/{user_id}` | Désactiver un utilisateur |
| GET | `/api/v1/users/{user_id}` | Lire un utilisateur |
| PATCH | `/api/v1/users/{user_id}` | Modifier un utilisateur |
| GET | `/health` | Vérifier que l'API répond |
| GET | `/health/db` | Vérifier la base de données (super-admin) |

## Convention d'erreur

```json
{
  "error": {
    "code": "CODE_STABLE",
    "message": "Message en français",
    "details": {}
  }
}
```

Codes HTTP utilisés : 400, 401, 403, 404, 409, 422.

## État des jalons

M0 : socle technique (configuration, `/health`, format d'erreur).
M1 : authentification, rôles, multi-écoles, audit, `/health/db`.
M2 : structure scolaire, élèves, parents, import CSV avec rapport ligne par ligne.
M3 : frais, barèmes, échéanciers idempotents et remises (arrondi entier).
M4 : paiements, imputation, reçus numérotés vérifiables, annulation et clôture.
M5 : impayés filtrables, relances et modèles de messages, promesses de paiement, tableau de bord du directeur et exports CSV/XLSX/PDF.
M6 : frontend React consommant ces routes ; aucune route API ajoutée.
M7 : durcissement et déploiement des services externes.

## Consommation frontend (M6)

- Base configurable par `VITE_API_URL`, préfixe fixe `/api/v1`.
- `Authorization: Bearer <access_token>` sur les routes protégées ; rafraîchissement automatique via `POST /api/v1/auth/refresh` avec le cookie httpOnly, puis rejeu de la requête.
- `credentials: 'include'` sur tous les appels, y compris `POST /api/v1/auth/logout`.
- Aucun `school_id` envoyé : l'API le déduit toujours du jeton (un champ forgé est refusé en 422).
- Listes paginées : `page`, `page_size` ; réponse `{items, total, page, page_size}`.
- Fichiers protégés (reçus, situations, exports) : téléchargement par `fetch` avec le jeton Bearer, puis `Blob` ; un lien nu ne porte pas l'en-tête.
- `POST /api/v1/payments` exige l'en-tête `Idempotency-Key`, conservé par le client jusqu'au succès d'une tentative.
