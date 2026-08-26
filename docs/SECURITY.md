# Sécurité

## Authentification

- **Mots de passe** : hashés avec Werkzeug `generate_password_hash` (PBKDF2).
- **JWT** : Flask-JWT-Extended.
  - Access token : **15 minutes** (`JWT_ACCESS_TOKEN_EXPIRES`, exposé au client via `expires_in` dans `auth_service`).
  - Refresh token : **7 jours**, stocké en base (`RefreshToken` avec `jti` + `revoked` + `expires_at`) pour permettre la révocation et la rotation.
- **Reset de mot de passe** : `forgot-password` ne renvoie **jamais** le token (anti-fuite). Le token doit être transmis par email côté production ; `reset-password` consomme le token hashé.

## Autorisation (RBAC)

- 8 rôles définis (`ROLE_DEFAULT_PERMISSIONS` dans `app/permissions/rbac.py`) : admin, directeur, responsable production, magasinier, qualité, commercial, comptable, opérateur.
- ~70 codes de permission (ex. `sales.read`, `invoice.create`, `production.validate`).
- Contrôle **côté serveur** (jamais frontend seul) via le décorateur `@require_permission` ; le frontend ajoute `useRouteGuard` pour l'UX mais ne remplace pas le contrôle serveur.
- `User.has_permission(code)` croise `user_roles` → `role_permissions`.

## Protections

- **CORS** : restrictif, configuré par `CORS_ORIGINS` (liste d'origines).
- **Rate limiting** : Flask-Limiter. Limite par défaut `RATELIMIT_DEFAULT` (ex. `120 per minute`). Les routes d'auth ont des limites plus strictes. Stockage configurable (`RATELIMIT_STORAGE_URI`).
- **Secrets** : via variables d'environnement (jamais en clair dans le code). `SECRET_KEY` et `DATABASE_URL` sont obligatoires en production (`APP_ENV=production` lève une erreur sinon).
- **Transactions** : les opérations critiques (stock, compta, réservations) sont enveloppées dans des transactions SQL ; les lectures de stock concurrentes utilisent `SELECT ... FOR UPDATE`.
- **Audit** : chaque action sensible est tracée dans `audit_log` (`app/utils/audit.py`).

## Bonnes pratiques

- Ne jamais logger de mot de passe ou de token.
- Valider les entrées côté serveur (schémas Marshmallow) en plus du frontend.
- Révoquer le refresh token au logout / changement de mot de passe.
