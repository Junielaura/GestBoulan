# Frontend - ERP GestBoulan

## Installation

```bash
# Installer les dépendances
npm install

# Lancer le serveur de développement
npm run dev

# Build pour la production
npm run build
```

## Configuration de l'API

Définir l'environnement :
```bash
export NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

## Scripts disponibles

- `npm run dev` - Lance l'application en mode développement avec Turbopack
- `npm run build` - Build de production optimisé
- `npm run start` - Lance l'application de production
- `npm run lint` - Analyse statique du code avec ESLint

## Architecture

L'application frontend utilise :
- **Next.js 16** avec App Router
- **TypeScript** pour la typage strict
- **Tailwind CSS 4** pour le styling
- **React 19** + **React DOM 19**
- **Zustand** pour la gestion d'état
- **React Router DOM** pour la navigation
- **lucide-react** pour les icônes
- ** shadcn/ui** composants UI

## Structure des modules

Chaque module de l'ERP a sa propre section dans l'application :
- `/auth` - Authentification et gestion de session
- `/accounting` - Comptabilité et rapports financiers
- `/sales` - Ventes et commandes clients
- `/stock` - Gestion des stocks et inventaires
- `/purchases` - Achats et fournisseurs
- `/production` - Production et ordres de fabrication
- `/quality` - Contrôle qualité et non-conformités
- `/references` - Référentiels (produits, matières premières, unités)
- `/references` - Référentiels

## RBAC (Role-Based Access Control)

L'accès aux pages est contrôlé par permissions :
- **ADMINISTRATEUR**: Accès complet à tous les modules
- **DIRECTEUR**: Accès aux modules de validation et clôture de période
- **COMPTABLE**: Accès aux modules comptables complets
- **COMMERCIAL**: Accès aux modules vente et client
- **MAGASINIER**: Accès aux modules stock et produit
- **RESPONSABLE_PRODUCTION**: Accès à la production et aux achats
- **RESPONSABLE_QUALITE**: Accès au contrôle qualité
- **OPERATEUR**: Accès restreint aux vues fondamentales

## Points d'entrée API

L'API frontend communique avec le backend via :
- `/api/auth/*` - Authentification (login, logout, refresh)
- `/api/accounting/*` - Endpoints comptables
- `/api/sales/*` - Endpoints vente
- `/api/billing/*` - Endpoints facturation
- `/api/stock/*` - Endpoints stock
- et les autres modules...

## Développement de nouveaux modules

Pour ajouter un nouveau module :
1. Créer les composants dans `components/[module]/`
2. Ajouter les types dans `types/`
3. Créer les services API dans `services/api/`
4. Configurer la navigation dans `components/layout/`
5. Ajouter les permissions RBAC dans `lib/rbac.ts`
6. Tester avec Vitest/RTL et Playwright
7. Mettre à jour la documentation

## Contribuer

1. Forkez le dépôt
2. Créez une branche pour votre nouvelle fonctionnalité
3. Implémentez les changements
4. Assurez-vous que `npm run build` réussit
5. Soumettez une pull request
