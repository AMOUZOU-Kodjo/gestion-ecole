# API — référence

> Ce fichier est généré depuis `/openapi.json` par `make api-docs`.
> Ne pas le modifier à la main.

**Titre :** API — Gestion de la scolarité  
**Version :** 0.1.0  
**Préfixe métier :** `/api/v1` (la route `/health` reste à la racine).

## Routes disponibles

| Méthode | Chemin | Résumé |
| --- | --- | --- |
| GET | `/health` | Vérifier que l'API répond |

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

M0 (ce socle) : configuration, `/health`, format d'erreur.
M1 à M7 : ajout progressif des routes décrites dans `SKILL.md` §8.
