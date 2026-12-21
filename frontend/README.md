# Frontend — gestion scolaire

React 19 + Vite 7, JavaScript, Tailwind CSS 4, DaisyUI 5, TanStack Query et React Router.

## Démarrage

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

L'API doit tourner sur `http://localhost:8000` (ou la valeur de `VITE_API_URL`). En production, renseigner l'URL publique de l'API dans la variable de build `VITE_API_URL`.

## Vérifications

```bash
npm run lint
npm run test
npm run build
```

## Organisation

- `src/styles/theme.css` : unique fichier de thème (palette, DaisyUI, polices).
- `src/components/ui/` : briques génériques, sans appel API ni règle métier.
- `src/components/layout/` : `AppShell`, `Sidebar`, `Topbar`.
- `src/config/navigation.js` : unique définition du menu et des rôles autorisés.
- `src/lib/api/` : client commun, types JSDoc, exports et données de référence.
- `src/features/` : un dossier par domaine (`api.js`, `hooks.js`, `schemas.js`, `components/`, `pages/`).
- `/design` (développement uniquement) : galerie des composants.

## Authentification

Le jeton d'accès reste en mémoire. Le jeton de rafraîchissement est un cookie `httpOnly` posé par l'API ; toutes les requêtes utilisent `credentials: 'include'`. Aucun `school_id` n'est envoyé par le client : l'API le déduit du jeton.
