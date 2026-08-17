# Conteneur unique Backend + Frontend — Design

**Date :** 2026-08-17
**Statut :** Validé (avec correction 401)

---

## 1. Objectif

Réunir le backend Flask et le frontend Next.js dans **un seul conteneur** pour que l'application se lance avec **une seule commande** (`docker compose up --build -d`), tout en corrigeant l'affichage erroné de l'erreur `401 UNAUTHORIZED` à la connexion.

## 2. Contraintes

- Le port **3000** est occupé par une autre application → ne jamais y toucher.
- Postgres et Redis restent des **services docker-compose séparés** (meilleure pratique, données persistées).
- Mode **production** : `next build` puis `next start` ; API Flask via gunicorn.
- Le conteneur unique n'expose que le port **3001** (frontend). L'API n'est **pas** exposée à l'hôte : les appels passent par le rewrite Next.js en interne.

## 3. Architecture

```
┌──────────────────────────────────────────────┐
│  Conteneur "app" (un seul)                   │
│                                              │
│  supervisord (PID 1)                         │
│  ├── gunicorn  → 0.0.0.0:5000 (API Flask)    │
│  └── next start → 0.0.0.0:3001 (frontend)    │
│                                              │
│  frontend proxi /api/* → http://localhost:5000/api/v1/*
└──────────────────────────────────────────────┘
         │ expose 3001:3001
         ▼
      http://localhost:3001
```

## 4. Dockerfile multi-stage

| Stage | Base | Contenu |
|---|---|---|
| `builder-front` | node:20-alpine | `npm ci`, `next build` (produit `.next/`) |
| `final` | python:3.13-slim | dépendances Python, app Flask, build Next, node runtime |

Points clés :
- Utilisateur **non-root** (`app`, uid 1000).
- `tini` comme init (PID 1 propre, gestion des signaux).
- `EXPOSE 3001`.
- Installation node dans l'image finale pour exécuter `next start`.

## 5. Supervisord

Fichier `supervisord.conf` gère deux programmes :
- `backend` : `gunicorn -w 2 --bind 0.0.0.0:5000 --timeout 120 run:app` (cwd `/app/backend`).
- `frontend` : `next start -p 3001` (cwd `/app/frontend`).
- `autorestart=true`, logs sur stdout (consultables via `docker compose logs`).
- L'API démarre avant le frontend (priorité).

## 6. Proxy API (`frontend/next.config.ts`)

Le rewrite devient piloté par une variable d'environnement :

```ts
destination: `${process.env.BACKEND_URL ?? "http://localhost:5000"}/api/v1/:path*`
```

- En conteneur : `BACKEND_URL=http://localhost:5000` (interne).
- En dev local hors conteneur : `BACKEND_URL=http://localhost:5002`.

## 7. Correction de l'erreur 401 à la connexion

### Symptôme
Mauvais identifiants → le backend renvoie `401` avec le corps JSON :
```json
{"error":{"code":"INVALID_CREDENTIALS","message":"Identifiants invalides."},"success":false}
```
Le frontend affichait le générique `401 UNAUTHORIZED` au lieu de `Identifiants invalides.`

### Causes
1. `lib/http.ts` ne parsait pas `error.message` quand `error` est un objet (format du backend).
2. `apiFetch` tentait un **refresh** sur toute réponse 401, y compris sur l'endpoint `POST /auth/login` (où un 401 signifie mauvais identifiants, pas un token expiré) — ce qui pouvait déclencher `fireUnauthorized()` et masquer le vrai message.
3. Le format `{"msg": "..."}` de Flask-JWT-Extended (ex. `Missing Authorization Header`) n'était pas géré.

### Correctifs (`lib/http.ts`)
- Extraction du message : `error.message` (objet), puis `error.code`, puis `record.message`, puis `record.msg`.
- Ne pas tenter de refresh sur les endpoints `login`, `refresh`, `logout` (un 401 là = identifiants invalides ou refresh invalide, pas une session à rafraîchir).
- Conserver le refresh existant pour les autres endpoints authentifiés.

## 8. docker-compose.yml

Le service `backend` devient `app` :

```yaml
app:
  build: .
  environment:
    APP_ENV: production
    SECRET_KEY: ${SECRET_KEY:-dev-secret}
    JWT_SECRET_KEY: ${JWT_SECRET_KEY:-dev-jwt-secret}
    DATABASE_URL: postgresql://gestboulan:gestboulan@postgres:5432/gestboulan
    REDIS_URL: redis://redis:6379/0
    CORS_ORIGINS: http://localhost:3001
    BACKEND_URL: http://localhost:5000
  ports:
    - "3001:3001"
  depends_on:
    postgres: { condition: service_healthy }
    redis: { condition: service_healthy }
  healthcheck: curl http://localhost:3001/api/v1/health
  init: true
  restart: unless-stopped
```

Postgres et redis restent inchangés.

## 9. Fichiers

**Créer :**
- `Dockerfile` (racine)
- `supervisord.conf` (racine)
- `frontend/.dockerignore`
- `.dockerignore` (racine)

**Modifier :**
- `frontend/next.config.ts` (variable `BACKEND_URL`)
- `docker-compose.yml` (service `app`)
- `frontend/lib/http.ts` (correction 401, parsing erreurs)

## 10. Vérification

1. `docker compose up --build -d`
2. `curl http://localhost:3001/api/v1/health` → `{"status":"ok"}`
3. Login correct : `POST /api/auth/login` → 200 avec tokens.
4. Login incorrect : `POST /api/auth/login` (mauvais mdp) → message `Identifiants invalides.` (plus de `401 UNAUTHORIZED`).
5. Navigation frontend `http://localhost:3001` → login → dashboard.
6. Ports 3000/5000/5002 (autres apps) **intacts** — le conteneur n'expose que 3001.