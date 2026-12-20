# API — référence

> Ce fichier est généré depuis `/openapi.json` par `make api-docs`.
> Ne pas le modifier à la main.

**Titre :** API — Gestion de la scolarité  
**Version :** 0.1.0  
**Préfixe métier :** `/api/v1` (la route `/health` reste à la racine).

## Routes disponibles

| Méthode | Chemin | Résumé |
| --- | --- | --- |
| POST | `/api/v1/auth/login` | Se connecter |
| POST | `/api/v1/auth/logout` | Se déconnecter |
| POST | `/api/v1/auth/password/forgot` | Demander la réinitialisation du mot de passe |
| POST | `/api/v1/auth/password/reset` | Réinitialiser le mot de passe |
| POST | `/api/v1/auth/refresh` | Rafraîchir le jeton |
| GET | `/api/v1/health` | Vérifier que l'API répond |
| GET | `/api/v1/health/db` | Vérifier la base de données (super-admin) |
| GET | `/api/v1/me` | Lire son profil |
| GET | `/api/v1/school` | Lire le profil de son école |
| PATCH | `/api/v1/school` | Modifier le profil de son école |
| GET | `/api/v1/schools` | Lister les écoles |
| POST | `/api/v1/schools` | Créer une école |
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
M2 à M7 : ajout progressif des routes décrites dans `SKILL.md` §8.
