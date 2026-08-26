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
1. Accéder à "Réceptions"
2. Cliquer sur "Nouvelle réception"
3. Sélectionner la commande fournisseur
4. Valider les quantités reçues
5. Créer les lots automatiquement avec:
   - Référence : LOT-YYYYMMDD-XXXX
   - Date d'expiration
   - Emplacement
```

### 3.2 Lots

**Objectif** : Suivre les lots de matières et produits

#### Statuts des lots

| Statut | Description |
|--------|-------------|
| Actif | Disponible pour usage |
| Bloqué | Non conforme, en quarantaine |
| Inactif | Archivé |

#### Cycle de qualité

```
1. Lot créé → STATUT: Bloqué = False
2. Production → Lot source
3. Contrôle qualité → Si NON_CONFORME → Lot bloqué
4. Livraison → Vérifier que le lot n'est pas bloqué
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
       ├── CONFORME → Libérer le lot
       └── NON_CONFORME → Bloquer le lot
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
   ├── Valider lesmontants
   └── Émettre → Statut: Émise

2. Paiement
   ├── Enregistrer le paiement
   ├── Rapprocher
   └── Statut: Payée
```

#### Types de factures

- **Facture client** : Depuis livraison
- **Facture fournisseur** : Depuis réception
- **Avoir** : Annulation ou remise

---

## 9. Module Comptabilité

### 9.1 Écritures comptables

**Objectif** : Tangir la comptabilité générale

#### Cycle de mise en place

```
1. Configurer le plan comptable
   ├── Importer ou créer manuellement
   └── Affecter des codes (700, 601, 512, etc.)

2. Créer une période comptable
   └── Ouvrir la période

3. Émettre une facture
   └── Génération automatique d'écriture
       ├── Produit : 701 (Ventes)
       └── Compte banque : 512

4. Enregistrer un paiement
   └── Lettrage automatique
       ├── Banque : 512 (débit)
       └── créance client

5. Clôturer la période
   └── Beaucoup d'écritures postées
```

---

## 10. Tableau de bord

### 10.1 Vue Directeur

Accédez à **/dashboard** pour voir :

1. **Alertes** : Problèmes importants à régler
2. **KPI Production** : Taux de réalisation, rendements
3. **KPI Stocks** : Valeur, rotations, ruptures
4. **KPI Ventes** : CA, impayés
5. **KPI Finance** : Trésorerie, dettes

---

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
| Comptabilité | Technique | Superviser | Lire | Lire | Lire | Lire | Piloter | — |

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
└─────┬───────┘
      ▼
┌─────────────┐
│ Commande    │ → Réservation → Livraison
└─────┬───────┘
      ▼
┌─────────────┐
│ Facture     │ → Paiement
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