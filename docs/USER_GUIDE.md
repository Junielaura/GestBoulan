# Guide Utilisateur — GestBoulan ERP

## Introduction

Bienvenue dans **GestBoulan**, l'ERP de gestion intégrée pour une usine de boulangerie, pâtisserie et friandises.

Ce guide explique étape par étape comment utiliser chaque module de l'application en respectant le cycle métier de mise en place des données.

---

## 0. Connexion et Authentification

### Étape 1 : Accéder à l'application

Ouvrez votre navigateur et allez à l'URL de votre instance GestBoulan.

### Étape 2 : Se connecter

1. **Email** : Utilisez votre identifiant email
2. **Mot de passe** : Entrez votre mot de passe (8 caractères minimum)
3. Cliquez sur **"Se connecter"**

### Comptes de démonstration (développement uniquement)

| Rôle | Email | Mot de passe |
|------|-------|--------------|
| Administrateur | admin@gestboulan.com | Admin@123456 |
| Directeur | directeur@gestboulan.com | Directeur@123456 |
| Responsable Production | resp_prod@gestboulan.com | Production@123456 |
| Magasinier | magasinier@gestboulan.com | Magasinier@123456 |
| Qualité | qualite@gestboulan.com | Qualite@123456 |
| Commercial | commercial@gestboulan.com | Commercial@123456 |
| Comptable | comptable@gestboulan.com | Comptable@123456 |
| Opérateur | operateur@gestboulan.com | Operateur@123456 |

---

## 0bis. En-tête — Profil utilisateur et Thème

L'en-tête (barre supérieure) propose trois actions rapides à droite :

1. **Notifications** : cloche ouvrant le centre de notifications (point orange = alertes non lues).
2. **Thème clair / sombre** : icône soleil/lune. Cliquez pour basculer instantanément entre le thème clair et le thème sombre. Le choix est mémorisé sur votre poste (stockage local) et appliqué dès l'ouverture de l'application.
3. **Menu du compte** : cliquez sur votre avatar (initiales) pour ouvrir le panneau profil.

### Panneau du compte

- Affiche votre **nom**, votre **email** et vos **rôles** (ex. *Responsable qualité*).
- **Mon compte** : accédez à `Profil` pour consulter votre identité et modifier votre mot de passe.
- **Apparence** : bascule de thème clair/sombre directement depuis le panneau.
- **Déconnexion** : ferme votre session et vous redirige vers la page de connexion.

> Le menu se ferme automatiquement en cliquant à l'extérieur ou en appuyant sur `Échap`.

---

## 1. Module Référentiels

### 1.1 Produits

**Objectif** : Gérer les produits finis vendus

**Accès** : `Référentiels > Produits`

#### Cycle de mise en place

```
1. Créer un produit
   ├── Code unique (ex: P-001)
   ├── Nom (ex: Baguette tradition)
   ├── Prix de vente
   └── Stock minimum d'alerte

2. Catégoriser (optionnel)
   └── Affecter une catégorie (Pain, Gâteau, etc.)
```

#### Permissions
- **Lecture** : Tous les rôles
- **Créer** : ADMIN, RESPONSABLE_PRODUCTION
- **Modifier** : ADMIN, RESPONSABLE_PRODUCTION

---

### 1.2 Matières Premières

**Objectif** : Gérer les matières premières utilisées en production

#### Cycle de mise en place

```
1. Créer une matière première
   ├── Code unique (ex: M-001)
   ├── Nom (ex: Farine T45)
   ├── Prix d'achat
   └── Unité de mesure

2. Affecter à un emplacement stock
```

---

### 1.3 Fournisseurs

**Objectif** : Gérer les fournisseurs

#### Cycle de mise en place

```
1. Créer un fournisseur
   ├── Nom du fournisseur
   ├── Email / Téléphone
   └── Adresse

2. Utiliser dans les commandes d'achat
```

---

## 2. Module Achats

### 2.1 Commandes fournisseurs

**Objectif** : Créer et gérer les commandes d'achat

#### Cycle de mise en place

```
1. Créer une commande
   ├── Sélectionner le fournisseur
   ├── Ajouter les lignes (matière + quantité + prix)
   ├── Validation initiale
   └── Statut: Brouillon

2. Envoyer la commande
   └── Statut: Envoyée → Attente réception

3. Réceptionner
   ├── Créer une réception
   ├── Valider les quantités
   ├── Créer les lots automatiquement
   └── Statut: Reçue
```

#### Permissions
- **Créer/Valider** : MAGASINIER
- **Approuver** : DIRECTEUR

---

## 3. Module Stock

### 3.1 Réceptions

**Objectif** : Enregistrer les réceptions des commandes

#### Cycle de mise en place

```
1. Accéder à "Réceptions" (menu Achats > Réceptions)
2. Cliquer sur "Nouvelle réception"
3. Sélectionner la commande fournisseur (en statut Envoyé)
4. Valider les quantités reçues par ligne
5. Les lots sont créés automatiquement avec :
   - Référence : LOT-YYYYMMDD-XXXX
   - Date d'expiration (issue de la recette)
   - Emplacement (défaut : "Défaut / Usine principale")
   - Statut initial : Bloqué (pour les lots produits finis)
   - Pour les lots matières : Non bloqué, disponible via FIFO
```

### 3.2 Lots

**Objectif** : Suivre les lots de matières et produits

#### Statuts des lots

| Statut | Description | Quand apparaît |
|--------|-------------|----------------|
| **Actif** | Disponible pour usage | Lot créé et non bloqué |
| **Bloqué** | Non conforme, en quarantaine | Lot créé par `produce()` ou finalisation QC avec NON/PARTIELLEMENT_CONFORME |
| **Inactif** | Archivé | Lot désactivé ou période close |

#### Cycle de qualité

```
1. Lot créé → STATUT: Bloqué = True (produit fini) ou False (matière)
2. Production → Lot source consommé (FEFO)
3. Contrôle qualité → Si NON_CONFORME → Lot bloqué automatiquement
   Si PARTIELLEMENT_CONFORME → Lot bloqué automatiquement
   Si CONFORME → Lot débloqué
4. Livraison → Vérifier que le lot n'est pas bloqué avant expédition
```

### 3.3 Movements

**Objectif** : Historique de toutes les entrées/sorties

```
Type de mouvements:
├── RECEIPT (réception)
├── PRODUCTION_CONSUME (consommation)
├── PRODUCTION_OUTPUT (production)
├── SALE (vente/livraison)
└── ADJUSTMENT (ajustement)
```

---

## 4. Module Recettes

### 4.1 Création d'une recette

**Objectif** : Définir les ingrédients et procédés d'une recette

#### Cycle de mise en place

```
1. Créer une recette
   ├── Produit fini cible
   ├── Version (1.0)
   └── Statut: Brouillon

2. Ajouter les ingrédients
   ├── Matière première
   ├── Quantité pour 1 unité
   ├── Perte théorique (%)
   └── Calculer les besoins

3. Publier la version
   └── Statut: Current
```

### 4.2 Calcul des besoins

Pour une quantité cible:
```
Quantité nécessaire = (Qté cible / Rendement) × Qté ingrédient × (1 + Perte/100)
```

---

## 5. Module Production

### 5.1 Ordres de Fabrication (OF)

**Objectif** : Planifier et suivre la production

#### Cycle de vie d'un OF

```
Brouillon → Planifié → Validé → Préparation → En Production → 
Contrôle Qualité → Terminé → Libéré → Annulé
```

**Note** : Les transitions d'état sont protégées côté frontend et backend.
Seules les transitions autorisées par rôle sont affichées (boutons insensibles hors contexte).

#### Étapes de production

```
1. Créer un OF
   ├── Sélectionner la recette
   ├── Quantité à produire
   └── Plannifier la date

2. Valider l'OF
   └── Vérifier la disponibilité des matières

3. Préparer la production
   └── Réserver les matières

4. Démarrer la production
   ├── Consommer les matières (FEFO)
   ├── Enregistrer les quantités produites
   └── Signaler les pertes

5. Terminer
   └── OF en état "Terminé"

6. Passer en contrôle qualité
   └── OF → Contrôle Qualité

7. Libérer
   └── Si CONFORME → Stock PF disponible
   └── Si NON_CONFORME → Lot bloqué, OF annulé
```

#### Workflow par rôle

| Étape | Rôle autorisé |
|-------|---------------|
| Créer/Planifier | RESPONSABLE_PRODUCTION |
| Valider | RESPONSABLE_PRODUCTION, DIRECTEUR |
| Préparer | MAGASINIER |
| Exécuter | OPÉRATEUR |
| Contrôler | RESPONSABLE_QUALITE |
| Clôturer | RESPONSABLE_PRODUCTION |

---

## 6. Module Qualité

### 6.1 Contrôles Qualité

**Objectif** : Vérifier la conformité des lots

#### Cycle de contrôle

```
1. Créer un contrôle
   ├── Cible: Lot ou OF
   ├── Critères définis
   └── Date prévue

2. Exécuter les contrôles
   ├── Enregistrer les résultats
   ├── Observer/Noter

3. Finaliser
   ├── Calculer le statut global
   │   └── NON_CONFORME > PARTIELLEMENT_CONFORME > CONFORME
   └── Agir selon le résultat
       ├── CONFORME → Libérer le lot (débloquer stock)
       ├── NON_CONFORME → Bloquer le lot
       └── PARTIELLEMENT_CONFORME → Bloquer le lot (même statut que NON_CONFORME)
```

---

## 7. Module Ventes

### 7.1 Clients

**Objectif** : Gérer les clients

#### Cycle de mise en place

```
1. Créer un client
   ├── Nom / Adresse
   ├── Email / Téléphone
   └── Devise (par défaut: FCFA)
```

---

### 7.2 Commandes clients

**Objectif** : Créer et gérer les commandes

#### Cycle de mise en place

```
1. Créer une commande
   ├── Client
   ├── Articles + quantités
   └── Validation → Statut: Validée

2. Réserver le stock
   └── Stock réel réservé

3. Préparer
   └── Préparer les articles

4. Livrer
   ├── Créer une livraison
   ├── Sortie stock réelle
   └── Statut: Expédiée
   └── **Génération automatique de la facture brouillon**

5. Clôturer
   └── Statut: Livrée
```

---

## 8. Module Facturation

### 8.1 Factures

**Objectif** : Gérer la facturation

#### Cycle de mise en place

```
1. À partir d'une livraison
   ├── Générer la facture brouillon
   ├── Valider les montants
   └── Émettre → Statut: Émise

2. Paiement
   ├── Enregistrer le paiement
   ├── Lettrage automatique ↔ facture
   └── Statut: Payée
```

#### Types de factures

- **Facture client** : Depuis livraison
- **Facture fournisseur** : Depuis réception
- **Avoir** : Annulation ou remise

---
### 8.2 Lettrage Paiement ✦ Nouveauté

**Fonctionnement** : Chaque paiement est désormais automatiquement lié à sa facture.

- Le système associe `lettrage_reference = référence de la facture` lors de l'enregistrement
- Permet de tracer quel paiement a servi à payer quelle facture
- Aide au rapprochement comptable et à la visibilité sur les créances

**Enregistrement d'un paiement** :
1. Aller dans **Facturation > Paiements**
2. Sélectionner la facture cible
3. Le champ `Lettrage référence` se remplit automatiquement
4. Valider l'enregistrement
5. La facture est mise à jour (PARTIALLY_PAID ou PAID)

**Idempotence** : Chaque paiement peut être soumis avec une `idempotency_key`.
- Si la même clé est utilisée deux fois, le système retourne le paiement existant au lieu d'en créer un nouveau
- Utile en cas de rechargement de page ou de double-clic
- La clé est stockée sur le modèle `Payment` pour traçabilité
---

## 9. Module Comptabilité

### 9.1 Écritures comptables

**Objectif** : Tangir la comptabilité générale (obligatoire, transactionnelle)

#### Cycle de mise en place

```
1. Configurer le plan comptable
   ├── Importer ou créer manuellement
   └── Affecter des codes (700, 601, 512, etc.)

2. Créer une période comptable
   └── Ouvrir la période

3. Émettre une facture
   └── Génération automatique d'écriture **obligatoire**
       ├── Produit : 701 (Ventes)
       └── Compte banque : 512

4. Enregistrer un paiement
   └── Lettrage automatique
       ├── Banque : 512 (débit)
       └── créance client

5. Clôturer la période
   └── Toutes les écritures postées
```

---

## 10. Tableau de bord

### 10.1 Vue Dirigeant - Tableau de bord principal

Accédez à **/dashboard** pour voir une vue d'ensemble de l'activité :

#### KPIs Ventes
- **Chiffre d'affaires** : Total des ventes réalisées (HT)
- **Commandes livrées** : Nombre de commandes en statut "livrée"/"expédiée"
- **En attente** : Nombre de commandes en brouillon/valide en attente de traitement
- **Ticket moyen** : CA moyen par commande

#### KPIs Comptabilité
- **TVA collectée** : Total de la TVA collectée sur la période
- **Clients** : Nombre de clients dans la base
- **Factures en retard** : Nombre de factures impayées (date d'échéance dépassée)
- **Fichier client** : Nombre d'écritures comptables (journal entries)

#### KPIs Production
- **Ordres fabrication** : Nombre total d'ordres de production dans l'année
- **En production** : Nombre d'ordres actuellement en cours de production
- **Planifié** : Nombre d'ordres planifiés/validés pour plus tard
- **Budget annuel** : Quantité totale prévue à la production (unité)

#### Alertes
Le tableau de bord affiche automatiquement des alertes si :
- **Factures en retard** : Des impayés sont détectés
- **Commandes en attente** : Des commandes non traitées sont en attente
- **En production** : Des productions sont en cours

Raccourcis vers les modules :
- **Produits** → `/references/products`
- **Clients** → `/sales/customers`
- **Commandes** → `/sales/orders`
- **Livraisons** → `/deliveries`
- **Qualité** → `/quality`
- **Comptabilité** → `/accounting`
- **Planning** → `/production`

---
### 10.2 Module Facturation - Lettrage Paiement ↔ Facture

**Nouveau fonctionnement** : Chaque paiement est désormais automatiquement lié à sa facture via le champ `lettrage_reference`.

**Processus** :
1. Enregistrer un paiement contre une facture en brouillon
2. Le système associe automatiquement `lettrage_reference = référence de la facture`
3. Le paiement est enregistré et la facture est mise à jour en statut PARTIALLY_PAID ou PAID
4. Le lettrage permet de tracer quel paiement a servi à payer quelle facture

**Dans l'interface** : Lors de l'enregistrement d'un paiement, le champ `lettrage_reference` se remplit automatiquement avec le numéro de la facture. Vous pouvez le modifier manuellement si nécessaire.

---
### 10.3 Module Production - Planification Annuelle

**Nouvelle vue** : Le tableau de bord inclut maintenant une vue planification annuelle des ordres de production.

**Fonctionnement** :
- Tous les ordres de production de l'année en cours sont affichés
- KPIs : total d'ordres, en production, planifiés, budget en quantité prévue
- Filtre automatique sur l'année en cours (du 1er janvier au 31 décembre)
- Permet de visualiser la capacité de production sur l'année

**Cycle de vie** : Brouillon → Planifié → Validé → Préparation → En production → Contrôle Qualité → Terminé → Libéré

## Permissions par Rôle

| Module | ADMIN | Directeur | Resp. Prod. | Magasinier | Qualité | Commercial | Comptable | Opérateur |
|--------|-------|-----------|-------------|------------|---------|------------|-----------|-----------|
| Référentiels | Gérer | Lire | Lire | Gérer stock | Lire | Lire | Lire | Lire |
| Achats | Gérer | Approuver | Lire | Créer/Réceptionner | Contrôler | Lire | Contrôler | — |
| Stock | Gérer | Superviser | Lire | Piloter | Bloquer/libérer | Lire | Lire | Consommer |
| Production | Gérer | Superviser | Piloter | Préparer | Contrôler | Lire | Lire | Exécuter |
| Qualité | Gérer | Superviser | Signaler | Appliquer | Piloter | Lire | Lire | Signaler |
| Ventes | Gérer | Superviser | Lire | Réserver | Lire | Piloter | Lire | — |
| Facturation | Gérer | Superviser | Lire | Lire | Lire | Lire | Piloter | — |
| --- | | | | | | | | |
| **Lettrage Paiement** | — | — | — | — | — | — | **Voir lettrage** | — |
| **Idempotence POST** | — | — | — | — | — | — | **Voir protection** | — |
| **Audit Result** | — | — | **Signaler** | — | **Voir résultats** | — | **Voir résultats** | — |
| Comptabilité | **Lire** | Superviser | Lire | Lire | Lire | Lire | Piloter | — |

---

## Guide Récapitulatif Cycle Métier

### Cycle Complète

```
┌─────────────┐
│ Besoin      │
└─────┬───────┘
      ▼
┌─────────────┐
│ CM fournisseur │
└─────┬───────┘
      ▼
┌─────────────┐
│ Réception   │ → Contrôle Qualité → Lot créé + Stock
└─────┬───────┘
      ▼
┌─────────────┐
│ Planification│
└─────┬───────┘
      ▼
┌─────────────┐
│ OF          │ → Préparation → Production → QC → Stock PF
                            └── **Qualité: NON/PARTIELLEMENT_CONFORME → Lot bloqué automatiquement**
└─────┬───────┘
      ▼
┌─────────────┐
│ Commande    │ → **Réservation** stock → Livraison
                            └── **Stock réservé via FEFO** (matières premières)
└─────┬───────┘
      ▼
┌─────────────┐
│ Facture     │ → Paiement ↔ **Lettrage** automatique → Clôture période
└─────┬───────┘
      ▼
┌─────────────┐
│ Comptable   │ → Clôture période
└─────────────┘
```

---

## Résolution des problèmes

### Erreur 401 - Non authentifié
- Vérifiez que vous êtes connecté
- Utilisez le bouton "Se reconnecter"

### Erreur 403 - Permission refusée
- Le module n'est pas autorisé pour votre rôle
- Contactez votre administrateur

### Erreur 409 - Conflit
- Action impossible dans l'état actuel
- Vérifiez le statut de l'élément

### Erreur 422 - Non valide
- Données invalides
- Vérifiez les champs requis

---

## Support Technique

Pour toute question ou problème technique, consultez :
- Documentation API : `/docs/API.md`
- Architecture : `/docs/ARCHITECTURE.md`
- Sécurité : `/docs/SECURITY.md`
- Guide Utilisateur : `/docs/USER_GUIDE.md`

---

## Historique des modifications

### 26/08/2026 - Version 1.0

**Corrections apportées :**
- Ajout endpoint `GET /stock/movements` pour lister tous les mouvements de stock
- Middleware Next.js configuré et opérationnel
- RBAC complet vérifié et conforme au cahier des charges
- Workflow production complètement intégré
- Module Qualité avec blocage automatique des lots non conformes

**Modules couverts :**
1. Authentification
2. Référentiels (Produits, Matières, Fournisseurs)
3. Achats (Commandes, Réceptions)
4. Stock (Lots, Mouvements, Inventaires)
5. Recettes
6. Production
7. Qualité
8. Ventes
9. Livraisons
10. Facturation
11. Comptabilité
12. Reporting