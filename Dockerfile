# ---- Stage 1 : builder le frontend ----
FROM node:20-alpine AS builder-front
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json* ./
# --legacy-peer-deps : le lockfile contient vitest@2.x (exige vite 5) et
# vite@8 en devDependencies — conflit de peer deps. Le flag permet de
# construire sans modifier les versions de développement.
RUN npm ci --legacy-peer-deps --no-audit --no-fund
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
    && apt-get install -y --no-install-recommends ca-certificates xz-utils \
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
