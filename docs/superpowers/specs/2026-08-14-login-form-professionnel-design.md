# Design — Formulaire de connexion professionnel (Frontend)

## Contexte

Projet GestBoulan : ERP de boulangerie. Frontend Next.js 16 (App Router) + TypeScript + Tailwind. Backend Flask + JWT. Le frontend doit pouvoir s'authentifier contre le backend.

## Problèmes critiques identifiés

1. **Proxy incorrect** — `next.config.ts` pointe vers `localhost:5000` (port occupé) au lieu de `localhost:5002`, et le chemin `/api/:path*` ne contient pas le préfixe `/v1` attendu par le backend.
2. **Page de login non routée** — `app/auth/login.page.tsx` n'est pas une route valide dans l'App Router (convention: `page.tsx` dans un dossier). La redirection depuis `page.tsx` échoue.
3. **Store d'auth en mock** — `store/authStore.ts` utilise des données simulées au lieu d'appeler le backend.
4. **Field mismatch** — le formulaire envoie `email` mais le backend attend `identifier` (username ou email).
5. **Response mismatch** — le frontend attend `{ user, token }` mais le backend renvoie `{ access_token, refresh_token, token_type, expires_in, user }`.

## Solution

### 1. Correction du proxy (`next.config.ts`)

```ts
source: '/api/:path*'
destination: 'http://localhost:5002/api/v1/:path*'
```

### 2. Restructuration des pages auth

- Renommer `app/auth/login.page.tsx` → `app/auth/login/page.tsx` (App Router)
- Supprimer `app/login.page.tsx` (placeholder mort)

### 3. Store d'auth connecté au backend

- `store/authStore.ts` : `login()` appelle `apiFetch("/auth/login", { method: "POST", body: ... })`
- Stocke `access_token` dans localStorage sous la clé `token`
- Stocke `user` dans localStorage sous la clé `user`
- Implémente `checkAuth()` qui lit le token depuis localStorage
- Implémente `logout()` qui appelle `/auth/logout` puis nettoie le storage

### 4. Formulaire de connexion — spécifications UX

**Champs :**
- Identifiant : texte libre (username ou email), validation basique (non-vide)
- Mot de passe : toggle affichage/masquage (œil), validation (non-vide, min 1)
- "Se souvenir de moi" : checkbox → localStorage (persistant) vs sessionStorage (session)

**Comportements :**
- Loading state sur le bouton pendant l'appel API
- Affichage des erreurs sous forme de toast ou de message sous le formulaire
- Redirection vers `/` après login réussi
- Redirection vers `/auth/login` si non authentifié (depuis page d'accueil)

**Design :**
- Couleurs projet : `--primary` rouge boulangerie (`221 100% 50%`)
- Card blanc centrée verticalement
- Inputs avec `focus:ring-2`, bordure grise
- Responsive (mobile + desktop)
- Police Geist Sans (déjà configurée)

### 5. Intégration avec le reste de l'app

- `lib/auth.ts` : adapter les types pour match `access_token` / `refresh_token`
- `lib/http.ts` + `services/api/index.ts` : utiliser `access_token` pour l'Authorization header
- Le store persiste dans localStorage → `checkAuth()` au montage initial

## Vérification des routes

Toutes les routes du backend seront testées avec `curl` depuis le conteneur pour confirmer qu'elles répondent correctement :

| Route | Méthode | Auth |
|---|---|---|
| `/health` | GET | Public |
| `/ready` | GET | Public |
| `/api/v1/auth/login` | POST | Public |
| `/api/v1/auth/me` | GET | JWT |
| `/api/v1/auth/refresh` | POST | Refresh JWT |
| `/api/v1/auth/logout` | POST | Refresh JWT |
| `/api/v1/auth/change-password` | POST | JWT |
| `/api/v1/users/**` | various | JWT + perms |
| `/api/v1/roles/**` | various | JWT + perms |
| `/api/v1/purchasing/**` | various | JWT + perms |
| `/api/v1/reference/**` | various | JWT + perms |
| `/api/v1/sales/**` | various | JWT + perms |
| `/api/v1/billing/**` | various | JWT + perms |
| `/api/v1/accounting/**` | various | JWT + perms |
| `/api/v1/recipes/**` | various | JWT + perms |
| `/api/v1/production/**` | various | JWT + perms |
| `/api/v1/stock/**` | various | JWT + perms |
| `/api/v1/traceability/**` | various | JWT + perms |
| `/api/v1/quality/**` | various | JWT + perms |
