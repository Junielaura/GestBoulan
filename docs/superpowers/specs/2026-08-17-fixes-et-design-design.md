# Spec — Audit, corrections & design de l'interface (GestBoulan)

**Date :** 2026-08-17
**Auteur :** Équipe GestBoulan (brainstorming + audit agents)
**Statut :** Approuvé en brainstorming le 2026-08-17
**Portée :** corrections backend + frontend, puis refonte du design system et des interfaces, sur la base du cahier des charges et du prompt maître.

---

## 1. Contexte

GestBoulan est un ERP/MRP pour une usine de boulangerie/pâtisserie industrielle
(pains, gâteaux, biscuits, viennoiseries, friandises). Deux audits approfondis
(backend Flask/SQLAlchemy et frontend Next.js/TypeScript) ont révélé :

- **Backend** : 10 bugs confirmés (mismatch d'enums, fonctions manquantes,
  collision de clés advisory-lock, commit intempestif dans l'audit, imports
  incomplets, etc.), certaines zones non testées (ventes, facturation,
  comptabilité, qualité).
- **Frontend** : bugs critiques bloquant l'usage réel (désérialisation de listes
  paginées, préfixes d'API erronés, flux de refresh token cassé, permissions
  vides après login, design system Tailwind v4 non fonctionnel), 3 erreurs TS,
  18 erreurs ESLint, 7 routes du sidebar inexistantes, dashboard à données
  factices, pages listes en lecture seule.

Décisions de brainstorming (validées par l'utilisateur) :

1. **Ordre** : Backend → Frontend → Design.
2. **Direction visuelle** : construire sur l'identité existante **teal + ambre**.
3. **Périmètre** : toutes les pages (P0/P1 du prompt maître), pas seulement les
   pages existantes.

---

## 2. Identité visuelle — design system

### 2.1 Principe

Design system complet, sobre, industriel et orienté données, construit autour de
l'identité existante de boulangerie industrielle.

### 2.2 Palette (tokens)

| Rôle | Valeur | Usage |
|---|---|---|
| `brand` | `#0E8C8C` (teal profond) | Sidebar, actions primaires, liens, focus |
| `brand-hover` | `#0D7A7A` | États de survol brand |
| `brand-deep` | `#0A5C5C` | Marquage, fonds sombres |
| `harvest` | `#D97706` (ambre/blé) | Accent chaud : alertes, lots bloqués, urgence |
| `harvest-soft` | `#F5E6C8` | Fonds de badges ambre |
| `background` | ardoise très claire | Fond général |
| `foreground` | ardoise foncée | Texte principal |
| `muted` / `muted-foreground` | gris ardoise | Texte secondaire |
| `success` / `warning` / `destructive` | vert / ambre / rouge | Statuts |

Statuts de couleur (badges) :

- `CONFORME` / `COMPLETED` / `PAYÉE` → vert
- `PARTIELLEMENT_CONFORME` / `EN_COURS` / `BROUILLON` → ardoise/bleu
- `NON_CONFORME` / `BLOQUÉ` / `ANNULÉE` / `EN_RETARD` → rouge
- `INSUFFISANT` / péremption proche → ambre

### 2.3 Typographie

- **Display** : Fraunces (`--font-fraunces`) — titres de page et chiffres KPI, usage restreint.
- **Corps** : Geist Sans (`--font-geist-sans`) — textes, tableaux, formulaires.
- **Monospace** : Geist Mono (`--font-geist-mono`) — références, codes, lots.

### 2.4 Layout & signature

- **Sidebar** repliable (icônes lucide + libellés), filtrée par RBAC (`stock.read`
  et non `inventory.read`), entrées : Dashboard, Référentiels, Achats, Stock,
  Recettes, Production, Traçabilité, Qualité, Ventes, Facturation, Comptabilité,
  Profil, Paramètres.
- **Topbar** : recherche globale, notifications, profil.
- **Breadcrumbs** auto depuis le segment de route.
- **Signature** : le « flux du pain » — le dashboard illustre le cycle
  matières → production → vente → trésorerie (cartes KPI + graphiques), et les
  badges de statut très lisibles animent les tableaux.

### 2.5 Composants partagés (stylés par le design system)

`DataTable` (pagination serveur + tri), `PageHeader`, `StatusBadge`,
`FilterBar`, `ConfirmDialog`, `KpiCard`, `EmptyState`, `ErrorState`.

---

## 3. Backend — corrections (fondation)

1. **Enums (critique)** : les modèles utilisent des `PyEnum` simples ; SQLAlchemy
   stocke les **noms** de membres (MAJUSCULES) alors que les migrations
   `f9e8d7c6b5a4_stock.py` et `c5a7b8e9_user_suppliers_achats.py` ont créé des
   labels **minuscules**. Conséquence : tout INSERT dans stock_movements,
   stock_adjustments, stock_inventories, purchase_orders échoue sur la DB
   migrée.
   - Corriger les deux migrations (labels en MAJUSCULES).
   - Ajouter une migration de données `ALTER TYPE ... RENAME VALUE 'in' → 'IN'`,
     etc., pour la DB existante (tables vides : sans risque).
2. **`reference_service.generate_reference(prefix)`** : implémenter (références
   `SO`, `LIV`, `FAC`, `PAI`, `AVO`, `FACF`, `ACH`, `REC`, `LOT`...) et l'utiliser
   dans `sales_service` et `billing_service` qui l'appellent sans qu'il existe
   (`AttributeError` à chaque création de facture/paiement/avoir).
3. **`sales_service.list_order_deliveries(order_id)`** : implémenter (endpoint
   `GET /sales/orders/<id>/deliveries` déjà déclaré).
4. Nettoyage :
   - Purger les `.pyc` orphelins (`__pycache__` sans source).
   - `extensions/__init__.py:14` : `redis_client = Redis` (classe) → instance.
   - `models/quality.py:51` : typo de nom d'enum `qualitycriterontype` →
     `qualitycriteriontype` (avec migration si nécessaire).
   - Collision advisory-lock `_REF_LOCK_ORDERS = 44` vs `_REF_LOCK_KEY = 44`
     dans `production_service` / `quality_service` → clés distinctes.
   - `models/__init__.py` : importer `production`, `sales`, `billing`.
   - `utils/audit.py` : `audit()` ne doit **plus** `commit` en interne (chaque
     site d'appel commit) et ne doit pas dépendre de `request` hors contexte.
5. **DB prod** : appliquer la migration `a722c0d5f000_user_password_reset`
   (non appliquée) + rebuild image Docker backend (crash-loop image obsolète).
6. **Tests manquants** : ajouter des tests pour ventes, facturation, qualité
   (les bugs y sont non couverts) et un test de référence auto.

---

## 4. Frontend — corrections de bugs

1. `lib/http.ts:64` : désérialiser `{items, total, page, limit}` → `.items` pour
   les réponses paginées (6 pages cassées au runtime : `products.map is not a
   function`).
2. `services/api/purchasingApi.ts` : retirer le préfixe `/purchasing`
   (endpoints réels `/suppliers`, `/purchase-orders`, `/goods-receipts`).
3. `lib/http.ts` `doRefresh` : envoyer le refresh token en header
   `Authorization: Bearer <refresh>` (le backend lit le header), non dans le body.
4. Logout : envoyer le refresh token (le backend exige `refresh=True`).
5. Login : après login, appeler `/auth/me` (ou lire `user.roles`) pour remplir
   `permissions` — sinon toutes les gardes redirigent vers `/dashboard`.
6. `configApi.ts:21` : appeler `/config/public` (sans `/v1` — évite le double
   préfixe et le 404 silencieusement masqué).
7. Dashboard : corriger les liens (`/products` → `/references/products`, etc.)
   et brancher les KPI sur l'API réelle.
8. Sidebar : créer les routes manquantes + corriger `inventory.read` → `stock.read`.
9. Endpoints frontend inexistants côté backend : `getCategories`,
   `getNonConformances`, `getAlerts`, `GET /accounting/journal-entries`
   (le backend n'a que POST) → corriger ou retirer.
10. `lib/format.ts` : `formatDate` (passer une vraie chaîne de format date-fns),
    `formatCurrency` (devise XOF, gérer null).
11. Erreurs TS (`app/sales/orders/page.tsx:59,97`) : typer `status`, remplacer le
    hack `${ {getStatusClass}(o.status) }...replace()` par
    `${getStatusClass(o.status)}`.
12. 18 erreurs ESLint : hooks immutabilité (loader avant effet / `useCallback`),
    apostrophes non échappées, `any`, unused vars.
13. Composants morts à corriger : `KpiCard` (template literal dans className),
    `ConfirmDialog` (classes invalides), `Breadcrumbs` (boucle dupliquée),
    `NavItem` (permissions hardcodées), `lib/error.ts` (import react-router-dom
    en Next.js), `use-public-config.applyTheme` (vars inutilisées).

---

## 5. Frontend — design system & pages

### 5.1 Réparer la fondation Tailwind v4

- `globals.css` : remplacer `@tailwind base/components/utilities` par
  `@import "tailwindcss"` + `@config "../tailwind.config.ts"`, et mapper les
  variables shadcn (`--background`, `--primary`, etc.) dans `@theme` pour que
  `bg-primary`, `text-foreground`, `bg-brand`... soient émis.
- Corriger les `%` manquants (`--background: 0 0% 100` → `0 0% 100%`).
- `tailwind.config.ts` : corriger `content` (chemin `./components/ui/**/*`).

### 5.2 Pages

Périmètre complet (P0 + P1) :

- **Dashboard** : KPI réels (CA, production, commandes, stock, pertes, marges,
  créances, trésorerie) + graphiques Recharts.
- **Référentiels** : produits, matières premières, catégories, unités.
- **Achats** : fournisseurs, bons de commande (send/cancel), réceptions.
- **Stock** : emplacements, lots (+mouvements), matières (solde), ajustements,
  inventaires, FEFO.
- **Recettes** : liste, détail/édition versionnée, moteur de besoins/disponibilité.
- **Production** : ordres de fabrication (création wizard), planning.
- **Traçabilité** : historique lots, mouvements.
- **Qualité** : contrôles, non-conformités, alertes.
- **Ventes** : clients, commandes, livraisons.
- **Facturation** : factures, avoirs, paiements.
- **Comptabilité** : journal, trésorerie, rapports.
- **Profil** (+ changement mot de passe) et **Paramètres**.

Note d'ampleur : la refonte complète de toutes les pages (CRUD, formulaires,
modales) s'étale sur plusieurs passes. Cette passe livre la fondation
(backend fixé + frontend fixé + design system + layout + composants partagés)
puis les pages par vagues itératives, chacune vérifiée (`tsc`, `eslint`,
`next build`).

---

## 6. Vérification

- **Backend** : `python -m pytest` (backend/), `compileall`, migration appliquée.
- **Frontend** : `npx tsc --noEmit`, `npm run lint`, `next build`.
- Vérification manuelle des flux : login → permissions → pages listes → CRUD
  produit → OF production.

---

## 7. Hors périmètre de cette passe

- Application mobile, reporting avancé/BI, codes-barres/QR, IoT, IA, portail
  client (P2 du prompt maître).
- Règles fiscales locales (nécessitent validation par un professionnel
  comptable local).