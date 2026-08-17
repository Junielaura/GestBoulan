# Conteneur Unique Backend + Frontend — Plan d'implémentation

> **Pour les agents d'exécution :** SOUS-COMPÉTENCE REQUISE : utiliser superpowers:subagent-driven-development (recommandé) ou superpowers:executing-plans pour implémenter ce plan tâche par tâche. Les étapes utilisent la syntaxe checkbox (`- [ ]`) pour le suivi.

**Objectif :** Réunir le backend Flask et le frontend Next.js dans un seul conteneur docker (lançable via `docker compose up --build -d`), exposé sur le port 3001, tout en corrigeant l'affichage de l'erreur 401 à la connexion.

**Architecture :** Un Dockerfile multi-stage (node:20-alpine pour builder le frontend → python:3.13-slim comme image finale) avec supervisord comme PID 1 qui supervise deux processus : gunicorn (API Flask sur 0.0.0.0:5000 interne) et `next start` (frontend sur 0.0.0.0:3001). Le frontend proxi `/api/*` vers le backend en interne via le rewrite Next.js piloté par `BACKEND_URL`. Postgres et Redis restent des services docker-compose séparés.

**Tech Stack :** Docker, docker-compose, Python 3.13, Node 20, Flask/gunicorn, Next.js 16, supervisord, tini.

## Contraintes globales

- Ne **jamais** toucher aux ports 3000, 5000, 5002 à l'hôte (autres applications). Le conteneur n'expose que **3001**.
- Mode **production** : `next build` + `next start` ; API via gunicorn.
- Backend (Flask) : port **5000** interne uniquement, jamais exposé à l'hôte.
- Utilisateur **non-root** (uid 1000, nom `app`) dans l'image finale.
- `init: true` dans docker-compose + `tini` pour la gestion des signaux.
- Healthcheck : `GET /api/v1/health` → 200 `{"status":"ok"}`.
- En production (APP_ENV=production), le backend exige `SECRET_KEY` et `DATABASE_URL` — fournis via l'environnement docker-compose.
- Le rewrite Next.js utilise `process.env.BACKEND_URL` avec défaut `http://localhost:5000`.

---

### Task 1: Corriger le parsing des erreurs 401 dans `lib/http.ts`

**Fichiers :**
- Modifier : `frontend/lib/http.ts:73-92`
- Test : vérification par commande (pas de test unitaire frontend existant)

**Interfaces :**
- Consomme : le format d'erreur du backend `{"error":{"code":...,"message":...},"success":false}` et `{"msg":"..."}` (Flask-JWT-Extended).
- Produit : `apiFetch` retourne `{ success: false, status, data, error: string }` avec `error` = le vrai message.

- [ ] **Étape 1 : Lire le bloc de gestion d'erreur actuel**

Ouvrir `frontend/lib/http.ts` et localiser le bloc `if (!response.ok) { ... }` (lignes ~73-92).

- [ ] **Étape 2 : Remplacer le bloc `if (!response.ok)`**

Remplacer le bloc complet par :

```ts
    if (!response.ok) {
      const record = data && typeof data === "object" && !Array.isArray(data) ? (data as Record<string, unknown>) : {};
      const rawError = record.error;
      let message = `Erreur ${response.status}`;
      if (typeof record.message === "string") {
        message = record.message;
      } else if (typeof record.msg === "string") {
        message = record.msg;
      } else if (typeof rawError === "string") {
        message = rawError;
      } else if (rawError && typeof rawError === "object") {
        const errObj = rawError as Record<string, unknown>;
        if (typeof errObj.message === "string") message = errObj.message;
        else if (typeof errObj.code === "string") message = errObj.code;
      }
      return {
        success: false,
        status: response.status,
        data: unwrapPayload(data) as T,
        error: message,
      };
    }
```

- [ ] **Étape 3 : Ne pas tenter de refresh sur les endpoints d'authentification**

Localiser le bloc `if (!result.success && result.status === 401) { ... }` (lignes ~102-126). Le remplacer pour exclure les endpoints `login`, `refresh`, `logout` :

```ts
  const AUTH_ENDPOINTS = new Set(["/auth/login", "/auth/refresh", "/auth/logout"]);

  let result = await attempt(getAccessToken());

  if (!result.success && result.status === 401 && !AUTH_ENDPOINTS.has(endpoint)) {
    const refresh = getRefreshToken();
    if (!refresh) {
      clearTokens();
      fireUnauthorized();
      return result;
    }

    if (!isRefreshing) {
      isRefreshing = true;
      const refreshResult = await doRefresh(refresh);
      isRefreshing = false;
      flushQueue();

      if (refreshResult) {
        result = await attempt(getAccessToken());
      } else {
        clearTokens();
        fireUnauthorized();
      }
    } else {
      await new Promise<void>((resolve) => pendingQueue.push(resolve));
      result = await attempt(getAccessToken());
    }
  }

  return result;
```

Placer la constante `AUTH_ENDPOINTS` au niveau module, après `const API_BASE = "/api";`.

- [ ] **Étape 4 : Vérifier typecheck et lint**

Depuis `frontend/` :
- `npx tsc --noEmit` → aucune erreur
- `npm run lint` → aucune erreur

- [ ] **Étape 5 : Tester le login avec mauvais mot de passe**

Le serveur de dev actuel tourne sur 3001. Vérifier que le message correct est renvoyé :
```bash
curl -s -X POST http://localhost:3001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"admin","password":"WRONG"}'
```
Attendu : HTTP 401 avec corps JSON `{"error":{"code":"INVALID_CREDENTIALS","message":"Identifiants invalides.",...},"success":false}`.

- [ ] **Étape 6 : Commit**

```bash
git add frontend/lib/http.ts
git commit -m "fix(auth): message d'erreur réel au lieu de 401 UNAUTHORIZED"
```

---

### Task 2: Rendre le rewrite Next.js piloté par `BACKEND_URL`

**Fichiers :**
- Modifier : `frontend/next.config.ts`

**Interfaces :**
- Produit : le frontend proxi `/api/:path*` vers `${BACKEND_URL}/api/v1/:path*` (défaut `http://localhost:5000`).

- [ ] **Étape 1 : Remplacer le contenu de `frontend/next.config.ts`**

```ts
import type { NextConfig } from "next";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:5000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${BACKEND_URL}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
```

- [ ] **Étape 2 : Vérifier le comportement en dev local**

Depuis `frontend/`, relancer le serveur de dev avec `BACKEND_URL=http://localhost:5002` :
```bash
BACKEND_URL=http://localhost:5002 npx next dev -p 3001 &
```
Puis tester :
```bash
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:3001/api/v1/health
curl -s -X POST http://localhost:3001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"admin","password":"Admin@123456"}' -o /dev/null -w "%{http_code}\n"
```
Attendu : 200 puis 200.

- [ ] **Étape 3 : Commit**

```bash
git add frontend/next.config.ts
git commit -m "feat(frontend): rewrite API piloté par BACKEND_URL"
```

---

### Task 3: Créer le Dockerfile multi-stage

**Fichiers :**
- Créer : `Dockerfile` (racine projet)
- Créer : `.dockerignore` (racine projet)
- Créer : `frontend/.dockerignore`

**Interfaces :**
- Produit : image `gestboulan-app` avec backend Flask sur :5000 et frontend Next sur :3001, utilisateur non-root `app`.

- [ ] **Étape 1 : Créer `.dockerignore` racine**

```
.git
.history
*.md
docs/
.history/
node_modules/
**/__pycache__/
**/*.pyc
backend/.venv/
backend/tests/
frontend/.next/
frontend/node_modules/
```

- [ ] **Étape 2 : Créer `frontend/.dockerignore`**

```
node_modules
.next
*.tsbuildinfo
```

- [ ] **Étape 3 : Créer le `Dockerfile` racine**

```dockerfile
# ---- Stage 1 : builder le frontend ----
FROM node:20-alpine AS builder-front
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- Stage final : backend + frontend buildé ----
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NODE_VERSION=20 \
    PATH="/opt/node/bin:$PATH"

# tini pour la gestion des signaux
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl supervisor \
    && rm -rf /var/lib/apt/lists/*

# Node runtime pour next start
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && curl -fsSL https://nodejs.org/dist/v20.20.2/node-v20.20.2-linux-x64.tar.xz -o /tmp/node.tar.xz \
    && mkdir -p /opt/node \
    && tar -xJf /tmp/node.tar.xz -C /opt/node --strip-components=1 \
    && rm /tmp/node.tar.xz \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Backend
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/

# Frontend buildé (déjà compilé au stage 1)
COPY --from=builder-front /build/frontend/package.json ./frontend/package.json
COPY --from=builder-front /build/frontend/node_modules ./frontend/node_modules
COPY --from=builder-front /build/frontend/.next ./frontend/.next
COPY --from=builder-front /build/frontend/public ./frontend/public
COPY --from=builder-front /build/frontend/next.config.ts ./frontend/next.config.ts
COPY --from=builder-front /build/frontend/tsconfig.json ./frontend/tsconfig.json

# Utilisateur non-root
RUN useradd --create-home --uid 1000 app && chown -R app:app /app
USER app

COPY supervisord.conf /etc/supervisor/conf.d/app.conf

EXPOSE 3001

CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/app.conf"]
```

- [ ] **Étape 4 : Valider la syntaxe du Dockerfile**

Depuis la racine :
```bash
docker build --check . 2>&1 | head -20
```
Attendu : pas d'erreur de syntaxe Dockerfile (la vérification réseau/système de build --check peut être limitée ; sinon exécuter le build complet en Task 5).

- [ ] **Étape 5 : Commit**

```bash
git add Dockerfile .dockerignore frontend/.dockerignore
git commit -m "feat(docker): Dockerfile multi-stage backend+frontend"
```

---

### Task 4: Créer la config supervisord

**Fichiers :**
- Créer : `supervisord.conf`

**Interfaces :**
- Produit : deux programmes supervisés : `backend` (gunicorn :5000) et `frontend` (`next start` :3001), autorestart, logs stdout.

- [ ] **Étape 1 : Créer `supervisord.conf`**

```ini
[supervisord]
nodaemon=true
logfile=/dev/stdout
logfile_maxbytes=0
loglevel=info

[program:backend]
command=gunicorn --worker-class sync -w 2 --bind 0.0.0.0:5000 --timeout 120 run:app
directory=/app/backend
user=app
autostart=true
autorestart=true
priority=100
stdout_logfile=/dev/stdout
stdout_logfile_maxbytes=0
stderr_logfile=/dev/stderr
stderr_logfile_maxbytes=0

[program:frontend]
command=npx next start -p 3001
directory=/app/frontend
user=app
environment=NODE_ENV="production"
autostart=true
autorestart=true
priority=200
stdout_logfile=/dev/stdout
stdout_logfile_maxbytes=0
stderr_logfile=/dev/stderr
stderr_logfile_maxbytes=0
```

Note : `--worker-class sync` évite la dépendance à `eventlet` (non présent dans requirements.txt). `priority` garantit que l'API démarre avant le frontend.

- [ ] **Étape 2 : Vérifier la présence de `gunicorn` dans les dépendances backend**

`gunicorn` doit être installé. Ajouter au `backend/requirements.txt` :
```
gunicorn==23.0.0
```

- [ ] **Étape 3 : Commit**

```bash
git add supervisord.conf backend/requirements.txt
git commit -m "feat(docker): supervisord backend+frontend + gunicorn"
```

---

### Task 5: Mettre à jour docker-compose (service `app`)

**Fichiers :**
- Modifier : `docker-compose.yml`

**Interfaces :**
- Produit : service `app` construit depuis la racine, port 3001:3001, healthcheck `/api/v1/health`, `init: true`, dépend de postgres (healthy) et redis (healthy).

- [ ] **Étape 1 : Remplacer le service `backend` par `app`**

Dans `docker-compose.yml`, remplacer le bloc `backend:` entier par :

```yaml
  app:
    build: .
    environment:
      APP_ENV: production
      SECRET_KEY: ${SECRET_KEY:-dev-secret-change-me}
      JWT_SECRET_KEY: ${JWT_SECRET_KEY:-dev-secret-change-me}
      DATABASE_URL: postgresql://gestboulan:gestboulan@postgres:5432/gestboulan
      REDIS_URL: redis://redis:6379/0
      CORS_ORIGINS: http://localhost:3001
      BACKEND_URL: http://localhost:5000
    ports:
      - "3001:3001"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-fs", "http://localhost:3001/api/v1/health"]
      interval: 10s
      timeout: 5s
      retries: 10
    init: true
    restart: unless-stopped
```

Conserver les services `postgres`, `redis` et le volume `pgdata` inchangés.

- [ ] **Étape 2 : Valider la configuration**

Depuis la racine :
```bash
docker compose config --quiet
```
Attendu : aucune erreur, exit 0.

- [ ] **Étape 3 : Commit**

```bash
git add docker-compose.yml
git commit -m "feat(docker): service unique app sur le port 3001"
```

---

### Task 6: Construire et vérifier le conteneur complet

**Fichiers :** aucun (vérification bout en bout)

**Interfaces :**
- Consomme : toutes les tâches précédentes.

- [ ] **Étape 1 : Arrêter les services en conflit**

⚠️ Le backend docker-compose actuel occupe le port 5002 à l'hôte et le frontend dev le port 3001. Le nouveau compose utilise le port 3001 → d'abord stopper les conteneurs actuels et le serveur dev :

```bash
cd /home/laura/GestBoulan
docker compose down
```

⚠️ Ne **pas** toucher aux processus hôte sur 3000/5000/5002 (autres applications). Si le serveur dev Next occupe 3001, l'arrêter (Ctrl+C sur son terminal) ou, s'il tourne en arrière-plan, identifier et tuer uniquement le processus `next dev` sur 3001 (PIDs 150300/150301/150312).

- [ ] **Étape 2 : Construire l'image**

```bash
cd /home/laura/GestBoulan
docker compose up --build -d
```
Attendu : image buildée (multi-stage), conteneur `gestboulan-app-1` en cours d'exécution.

- [ ] **Étape 3 : Vérifier le healthcheck**

```bash
sleep 15
docker compose ps
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:3001/api/v1/health
```
Attendu : statut `healthy` ; curl → 200.

- [ ] **Étape 4 : Tester le login correct**

```bash
curl -s -X POST http://localhost:3001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"admin","password":"Admin@123456"}' -o /dev/null -w "%{http_code}\n"
```
Attendu : 200.

- [ ] **Étape 5 : Tester le login avec mauvais mot de passe**

```bash
curl -s -X POST http://localhost:3001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"admin","password":"WRONG"}' | head -c 200
```
Attendu : HTTP 401 avec `"message":"Identifiants invalides."` (plus de `401 UNAUTHORIZED`).

- [ ] **Étape 6 : Vérifier que les autres ports hôte sont intacts**

```bash
ss -tlnp 2>/dev/null | grep -E ":3000|:5000|:5002"
```
Attendu : toujours écoutés par les autres applications (inchangés).

- [ ] **Étape 7 : Tester la navigation réelle**

Ouvrir `http://localhost:3001` → page login → se connecter avec `admin` / `Admin@123456` → tableau de bord accessible.

- [ ] **Étape 8 : Vérifier les logs**

```bash
docker compose logs app --tail=30
```
Attendu : supervisord a lancé gunicorn (liste sur 0.0.0.0:5000) et `next start` (prêt sur 0.0.0.0:3001), sans erreur.

- [ ] **Étape 9 : Commit final (rien à commiter sauf si ajustements)**

Si des ajustements ont été nécessaires, commiter ; sinon ne rien commiter.

---

## Auto-revue

**1. Couverture du spec :**
- §4 Dockerfile multi-stage → Task 3 ✓
- §5 supervisord → Task 4 ✓
- §6 rewrite `BACKEND_URL` → Task 2 ✓
- §7 correction 401 (parsing + pas de refresh sur login) → Task 1 ✓
- §8 docker-compose (service app, port 3001, healthcheck, init) → Task 5 ✓
- §10 vérification (health, login OK/échec, ports intacts, navigation) → Task 6 ✓

**2. Placeholders :** aucun — toutes les étapes contiennent du code ou des commandes exactes.

**3. Cohérence des types/noms :** `BACKEND_URL` cohérent entre Task 2 (next.config.ts) et Task 5 (compose env) ; `supervisord.conf` référencé dans le Dockerfile (Task 3) et créé en Task 4 ; gunicorn ajouté en Task 4 et utilisé dans supervisord ; port interne 5000 cohérent partout.