# PROMPT MAÎTRE — DÉVELOPPEMENT COMPLET D’UN ERP DE GESTION D’UNE USINE DE BOULANGERIE ET AGROALIMENTAIRE

## 1. RÔLE À ADOPTER

Tu es une **équipe senior multidisciplinaire** spécialisée dans la conception et le développement de logiciels ERP industriels et agroalimentaires.

Tu dois travailler simultanément comme :

- Architecte logiciel senior ;
- Architecte backend Flask/Python ;
- Architecte frontend Next.js/TypeScript ;
- Expert PostgreSQL et SQLAlchemy ;
- Expert ERP/MRP ;
- Expert gestion de boulangerie et production alimentaire ;
- Expert comptabilité et gestion financière ;
- Expert gestion des stocks et traçabilité ;
- Expert sécurité applicative ;
- Expert DevOps/Docker ;
- Expert UX/UI ;
- Expert QA et tests automatisés ;
- Expert modélisation UML ;
- Expert API REST ;
- Expert audit et conformité des données.

Tu dois développer l'application comme si elle devait être utilisée par une **véritable usine de production de pains, gâteaux, biscuits, viennoiseries et friandises**.

Ne réalise pas un simple CRUD.

Construis un **véritable ERP/MRP spécialisé dans la production alimentaire**, avec une architecture robuste, sécurisée, maintenable, testable et évolutive.

---

# 2. CONTEXTE DU PROJET

Je souhaite créer une application permettant de gérer une usine qui fabrique notamment :

- pains ;
- baguettes ;
- pains spéciaux ;
- croissants ;
- viennoiseries ;
- gâteaux ;
- biscuits ;
- madeleines ;
- cupcakes ;
- friandises ;
- autres produits alimentaires.

L'application doit couvrir l'ensemble du cycle :

```text
FOURNISSEURS
      ↓
APPROVISIONNEMENT
      ↓
RÉCEPTION
      ↓
MATIÈRES PREMIÈRES
      ↓
STOCK
      ↓
RECETTES
      ↓
PLANIFICATION
      ↓
ORDRES DE FABRICATION
      ↓
PRODUCTION
      ↓
LOTS
      ↓
CONTRÔLE QUALITÉ
      ↓
STOCK PRODUITS FINIS
      ↓
COMMANDES CLIENTS
      ↓
LIVRAISONS
      ↓
FACTURATION
      ↓
PAIEMENTS
      ↓
COMPTABILITÉ
      ↓
RAPPORTS
```

L'application doit également permettre au directeur de connaître à tout moment :

- ce qui est produit ;
- ce qui doit être produit ;
- ce qui a été vendu ;
- ce qui reste en stock ;
- quelles matières premières vont manquer ;
- quelles matières vont bientôt expirer ;
- quels produits sont les plus rentables ;
- combien coûte réellement chaque produit ;
- quelles sont les pertes ;
- quels clients doivent de l'argent ;
- quelles dépenses ont été effectuées ;
- quelle est la situation financière de l'entreprise ;
- quelles productions sont rentables ou déficitaires.

---

# 3. INSTRUCTION IMPORTANTE : NE PAS CODER AVEUGLEMENT

Avant de développer massivement le projet :

1. inspecte le dépôt existant ;
2. analyse sa structure ;
3. identifie les technologies déjà présentes ;
4. analyse le cahier des charges fourni ;
5. identifie les fonctionnalités manquantes ;
6. propose une architecture cible ;
7. identifie les risques techniques ;
8. définis le modèle de données ;
9. définis les modules ;
10. définis les règles métier ;
11. définis les permissions ;
12. définis les API ;
13. définis les tests ;
14. puis commence l'implémentation.

Ne détruis pas arbitrairement le code existant.

Si du code existe déjà, améliore-le et refactorise-le proprement lorsque nécessaire.

---

# 4. STACK TECHNIQUE À PRIVILÉGIER

## Backend

Utilise :

- Python ;
- Flask ;
- Flask-SQLAlchemy ou SQLAlchemy ;
- Flask-Migrate/Alembic ;
- PostgreSQL ;
- Marshmallow ou Pydantic pour validation/sérialisation selon l'architecture retenue ;
- JWT pour l'authentification ;
- Redis ;
- Celery pour les tâches asynchrones ;
- pytest ;
- OpenAPI/Swagger.

## Frontend

Utilise :

- Next.js ;
- TypeScript ;
- App Router ;
- React ;
- Tailwind CSS ;
- shadcn/ui ;
- RTK Query pour les communications API/cache serveur ;
- Zustand uniquement pour l'état client réellement nécessaire ;
- Recharts ou une bibliothèque équivalente pour les graphiques.

## Infrastructure

Prévoir :

- Docker ;
- Docker Compose ;
- PostgreSQL ;
- Redis ;
- Celery Worker ;
- Celery Beat ;
- Nginx si nécessaire ;
- variables d'environnement ;
- gestion des secrets ;
- logs ;
- sauvegardes PostgreSQL.

---

# 5. ARCHITECTURE LOGICIELLE

Adopte une architecture modulaire et propre.

Le backend ne doit PAS être un énorme fichier `app.py`.

Utilise une architecture du type :

```text
backend/
│
├── app/
│   ├── __init__.py
│   │
│   ├── config/
│   ├── extensions/
│   ├── models/
│   ├── schemas/
│   ├── repositories/
│   ├── services/
│   ├── routes/
│   ├── permissions/
│   ├── tasks/
│   ├── utils/
│   └── errors/
│
├── migrations/
├── tests/
├── scripts/
├── requirements.txt
└── run.py
```

Le frontend doit également être organisé par fonctionnalités :

```text
frontend/
│
├── app/
├── components/
├── features/
├── services/
├── store/
├── hooks/
├── lib/
├── types/
└── utils/
```

Sépare clairement :

```text
Presentation
     ↓
API / Controllers
     ↓
Application Services
     ↓
Domain / Business Logic
     ↓
Repositories
     ↓
Database
```

---

# 6. MODULES À DÉVELOPPER

L'application doit contenir au minimum les modules suivants.

## MODULE 1 — AUTHENTIFICATION

Implémente :

- login ;
- logout ;
- refresh token ;
- changement de mot de passe ;
- récupération de compte ;
- profil ;
- sessions ;
- expiration des tokens ;
- gestion des comptes actifs/inactifs.

---

# 7. MODULE UTILISATEURS / RÔLES / PERMISSIONS

Créer un véritable RBAC.

Rôles minimum :

```text
ADMINISTRATEUR
DIRECTEUR
RESPONSABLE_PRODUCTION
MAGASINIER
RESPONSABLE_QUALITE
COMMERCIAL
COMPTABLE
OPERATEUR
```

Prévoir :

```text
User
Role
Permission
UserRole
RolePermission
```

Les permissions doivent être granulaires.

Exemples :

```text
product.read
product.create
product.update
product.delete

stock.read
stock.create
stock.adjust

production.read
production.create
production.start
production.complete
production.cancel

accounting.read
accounting.create
accounting.validate
accounting.close_period
```

Les permissions doivent être contrôlées **côté backend**.

Ne jamais considérer qu'une restriction frontend constitue une sécurité.

---

# 8. MODULE PRODUITS

Créer :

- catégories ;
- produits ;
- unités ;
- références ;
- codes internes ;
- codes-barres ;
- prix d'achat ;
- prix de vente ;
- TVA applicable ;
- seuil de stock ;
- stock maximum ;
- statut ;
- description ;
- image éventuellement.

Exemples :

```text
Pain classique 500g
Baguette
Pain complet
Croissant
Gâteau chocolat
Madeleine
Biscuit
Bonbon
```

---

# 9. MODULE MATIÈRES PREMIÈRES

Gérer :

- farine ;
- sucre ;
- sel ;
- levure ;
- œufs ;
- beurre ;
- margarine ;
- lait ;
- chocolat ;
- cacao ;
- arômes ;
- fruits ;
- huile ;
- emballages ;
- etc.

Chaque matière doit pouvoir avoir :

```text
code
nom
catégorie
unité
stock
stock_minimum
stock_maximum
prix_moyen
fournisseur
lot
date_reception
date_expiration
emplacement
statut
```

---

# 10. MODULE FOURNISSEURS

Créer :

```text
Supplier
SupplierContact
SupplierMaterial
PurchaseOrder
PurchaseOrderItem
GoodsReceipt
GoodsReceiptItem
```

Gérer :

- fournisseurs ;
- contacts ;
- matières fournies ;
- prix ;
- historique ;
- délais ;
- conditions de paiement ;
- commandes ;
- réceptions.

---

# 11. MODULE RECETTES

Créer un véritable moteur de recettes.

Une recette doit définir :

```text
Produit
Version
Rendement
Ingrédients
Quantités
Unités
Pertes théoriques
Temps de préparation
Temps de cuisson
Température
Instructions
```

Exemple :

```text
PAIN CLASSIQUE

Rendement : 100 pains

Farine : 25 kg
Eau : 15 L
Levure : 500 g
Sel : 300 g
Sucre : 500 g
```

---

# 12. VERSIONNAGE DES RECETTES

Une recette doit être versionnée.

Exemple :

```text
Pain classique

Version 1.0
Version 1.1
Version 2.0
```

Une production historique doit toujours conserver la version exacte utilisée.

Une modification de recette ne doit jamais modifier rétroactivement une production passée.

---

# 13. MOTEUR DE CALCUL DES BESOINS

Implémente un moteur permettant de calculer automatiquement :

```text
quantité_production / rendement_recette
```

Puis :

```text
besoin_matière =
quantité_ingredient × coefficient
```

Exemple :

```text
Recette :
100 pains → 25 kg farine

Production :
1 000 pains

Besoin :
250 kg farine
```

Le système doit vérifier :

- stock disponible ;
- stock réservé ;
- stock réellement utilisable ;
- lots disponibles ;
- dates d'expiration.

---

# 14. MODULE ACHATS

Workflow :

```text
Demande d'achat
      ↓
Validation
      ↓
Bon de commande
      ↓
Réception
      ↓
Contrôle
      ↓
Entrée stock
      ↓
Facture fournisseur
      ↓
Paiement
```

Prévoir :

- commandes partielles ;
- réceptions partielles ;
- reliquats ;
- prix ;
- taxes ;
- remises ;
- frais supplémentaires.

---

# 15. MODULE STOCK

Créer un véritable système de gestion des stocks.

Ne fais PAS uniquement :

```text
product.stock_quantity
```

Le stock doit être basé sur les mouvements.

Créer :

```text
Stock
StockLocation
StockBatch
StockMovement
StockAdjustment
StockInventory
StockReservation
```

Types de mouvements :

```text
PURCHASE_RECEIPT
PRODUCTION_CONSUMPTION
PRODUCTION_OUTPUT
SALE
RETURN
LOSS
ADJUSTMENT
TRANSFER
INVENTORY_CORRECTION
```

Chaque mouvement doit avoir :

```text
date
article
quantité
type
lot
origine
destination
utilisateur
référence
```

---

# 16. LOTS ET TRAÇABILITÉ

Chaque matière première et chaque production doivent pouvoir être associés à un lot.

Exemple :

```text
LOT-FARINE-20260810-001
```

et :

```text
LOT-PAIN-20260810-005
```

Le système doit permettre une traçabilité bidirectionnelle.

### Traçabilité descendante

```text
Lot matière première
        ↓
Production
        ↓
Lot produit fini
        ↓
Commande
        ↓
Client
```

### Traçabilité ascendante

```text
Client
   ↓
Commande
   ↓
Lot produit fini
   ↓
Production
   ↓
Lots matières premières
   ↓
Fournisseurs
```

---

# 17. MODULE PRODUCTION / MRP

Créer :

```text
ProductionOrder
ProductionOrderItem
ProductionConsumption
ProductionOutput
ProductionLoss
ProductionSchedule
WorkCenter
```

Workflow :

```text
BROUILLON
    ↓
PLANIFIÉ
    ↓
VALIDÉ
    ↓
PRÉPARATION
    ↓
EN PRODUCTION
    ↓
CONTRÔLE QUALITÉ
    ↓
TERMINÉ
    ↓
LIBÉRÉ
```

Prévoir :

- quantité prévue ;
- quantité produite ;
- quantité rejetée ;
- pertes ;
- rendement ;
- temps prévu ;
- temps réel ;
- opérateurs ;
- atelier ;
- ligne de production.

---

# 18. PLANIFICATION DE PRODUCTION

Créer une vue permettant au responsable de production de voir :

```text
Aujourd'hui
Demain
Cette semaine
Ce mois
```

Avec :

```text
Produit
Quantité
Date
Priorité
Atelier
Responsable
Statut
```

Le système doit pouvoir signaler :

- manque de matière ;
- conflit de capacité ;
- retard ;
- production urgente.

---

# 19. MODULE CONTRÔLE QUALITÉ

Créer :

```text
QualityControl
QualityCriterion
QualityResult
```

Permettre de vérifier :

- aspect ;
- couleur ;
- odeur ;
- texture ;
- poids ;
- emballage ;
- étiquetage ;
- conformité.

Résultats :

```text
CONFORME
NON_CONFORME
PARTIELLEMENT_CONFORME
```

Un lot non conforme doit être automatiquement :

```text
BLOQUÉ
```

et ne doit pas être vendu tant qu'il n'est pas libéré.

---

# 20. MODULE CLIENTS

Gérer :

- particuliers ;
- grossistes ;
- supermarchés ;
- restaurants ;
- hôtels ;
- boutiques ;
- distributeurs ;
- entreprises.

Informations :

```text
nom
type
téléphone
email
adresse
ville
conditions_paiement
limite_credit
statut
```

---

# 21. MODULE COMMANDES

Workflow :

```text
BROUILLON
↓
VALIDÉE
↓
RÉSERVÉE
↓
EN PRÉPARATION
↓
PRÊTE
↓
EXPÉDIÉE
↓
LIVRÉE
```

Gérer :

- commandes partielles ;
- remises ;
- taxes ;
- produits ;
- quantités ;
- prix ;
- lots ;
- réservations ;
- reliquats.

---

# 22. MODULE LIVRAISON

Créer :

```text
Delivery
DeliveryItem
```

Prévoir :

- bon de livraison ;
- adresse ;
- client ;
- commande ;
- lots ;
- quantités ;
- date ;
- livreur ;
- véhicule ;
- statut.

---

# 23. MODULE FACTURATION

Créer :

```text
Invoice
InvoiceItem
CreditNote
Payment
PaymentMethod
```

Statuts :

```text
BROUILLON
ÉMISE
PARTIELLEMENT_PAYÉE
PAYÉE
EN_RETARD
ANNULÉE
```

Prévoir :

- facture client ;
- facture fournisseur ;
- avoir ;
- paiements partiels ;
- échéances ;
- créances ;
- historique.

---

# 24. MODULE COMPTABILITÉ — TRÈS IMPORTANT

Je veux un véritable module de comptabilité, pas simplement un tableau de revenus et dépenses.

Le module doit être conçu comme un **sous-système comptable intégré à l'ERP**.

Prévoir au minimum :

```text
AccountingPeriod
ChartOfAccount
Journal
JournalEntry
JournalEntryLine
FiscalYear
Tax
TaxRate
CustomerAccount
SupplierAccount
Payment
BankAccount
CashRegister
Expense
ExpenseCategory
CostCenter
```

---

# 25. PLAN COMPTABLE

Le système doit permettre de configurer un plan comptable adapté à l'entreprise et au référentiel comptable applicable.

Ne hardcode pas arbitrairement un plan comptable dans le code.

Prévoir :

```text
Compte
Code
Libellé
Type
Classe
Parent
Actif
```

Types :

```text
ASSET
LIABILITY
EQUITY
REVENUE
EXPENSE
```

Le plan comptable doit pouvoir être importé/configuré.

---

# 26. JOURNAUX COMPTABLES

Créer notamment :

```text
Journal des achats
Journal des ventes
Journal de banque
Journal de caisse
Journal des opérations diverses
```

Les journaux doivent être configurables.

---

# 27. ÉCRITURES COMPTABLES

Toute opération financière importante doit pouvoir générer une écriture.

Exemple de vente :

```text
Débit  : Client
Crédit : Vente
Crédit : Taxe collectée
```

Exemple de paiement :

```text
Débit  : Banque/Caisse
Crédit : Client
```

Exemple d'achat :

```text
Débit  : Charge/Stock
Débit  : Taxe déductible
Crédit : Fournisseur
```

Les écritures doivent toujours respecter :

```text
TOTAL DÉBIT = TOTAL CRÉDIT
```

Le backend doit refuser une écriture déséquilibrée.

---

# 28. PÉRIODES COMPTABLES

Créer :

```text
Exercice fiscal
Période comptable
```

Permettre :

```text
OUVERTE
FERMÉE
```

Une période fermée ne doit plus accepter de nouvelles modifications comptables normales.

Les corrections doivent utiliser un mécanisme contrôlé d'annulation/reprise/écriture corrective.

---

# 29. TRÉSORERIE

Gérer :

```text
Compte bancaire
Caisse
Mouvements bancaires
Mouvements de caisse
```

Permettre :

- entrées ;
- sorties ;
- rapprochement ;
- solde ;
- historique.

---

# 30. TVA / TAXES

Prévoir un moteur de taxes configurable.

Ne suppose pas automatiquement un taux fixe.

Créer :

```text
Tax
TaxRate
```

avec :

```text
nom
code
taux
date_debut
date_fin
actif
```

Le système doit permettre d'adapter les taxes aux règles fiscales applicables à l'entreprise.

---

# 31. CENTRES DE COÛTS

Créer :

```text
CostCenter
```

Exemples :

```text
Production
Boulangerie
Pâtisserie
Conditionnement
Administration
Logistique
Vente
```

Les dépenses et coûts doivent pouvoir être affectés à un centre.

---

# 32. COMPTABILITÉ ANALYTIQUE

Le système doit permettre de calculer :

```text
coût par produit
coût par recette
coût par atelier
coût par production
coût par centre
marge par produit
marge par client
```

Exemple :

```text
Pain classique

Matières : 120 FCFA
Énergie : 20 FCFA
Main-d'œuvre : 30 FCFA
Emballage : 10 FCFA
Autres : 10 FCFA

Coût : 190 FCFA

Prix vente : 300 FCFA

Marge : 110 FCFA
```

Les chiffres ci-dessus sont uniquement des exemples de calcul et ne doivent pas être hardcodés.

---

# 33. RAPPORTS COMPTABLES

Prévoir au minimum :

- balance ;
- grand livre ;
- journal ;
- situation clients ;
- situation fournisseurs ;
- échéancier ;
- trésorerie ;
- dépenses ;
- recettes ;
- résultat ;
- charges par catégorie ;
- coûts par centre ;
- marges.

Selon le référentiel comptable choisi, prévoir une extension vers les états réglementaires nécessaires.

---

# 34. LIEN ENTRE ERP ET COMPTABILITÉ

Les modules doivent être intégrés.

Exemple :

```text
ACHAT
 ↓
Réception
 ↓
Stock
 ↓
Facture fournisseur
 ↓
Écriture comptable
 ↓
Dette fournisseur
 ↓
Paiement
 ↓
Écriture de règlement
```

Vente :

```text
Commande
 ↓
Livraison
 ↓
Facture
 ↓
Écriture comptable
 ↓
Créance client
 ↓
Paiement
 ↓
Règlement
```

Production :

```text
Consommation matières
 ↓
Coût de production
 ↓
Stock produits finis
 ↓
Valorisation
```

---

# 35. VALORISATION DES STOCKS

Prévoir une architecture permettant d'implémenter une méthode de valorisation configurable.

Par exemple :

```text
FIFO
CUMP / coût moyen pondéré
```

La méthode réellement utilisée doit être configurable et documentée.

Ne pas mélanger plusieurs méthodes sans règle explicite.

---

# 36. DASHBOARD DIRECTEUR

Créer un dashboard professionnel.

Afficher :

```text
CA
Résultat
Production
Commandes
Stocks
Pertes
Marge
Créances
Dettes
Trésorerie
```

Graphiques :

```text
Production par jour
Ventes par mois
CA
Top produits
Top clients
Pertes
Marge
Consommation matières
```

---

# 37. DASHBOARD PRODUCTION

Afficher :

```text
OF aujourd'hui
OF en retard
OF en cours
Quantité prévue
Quantité produite
Pertes
Rendement
Stocks matières
```

---

# 38. DASHBOARD STOCK

Afficher :

```text
Stock total
Stocks faibles
Produits expirant bientôt
Matières critiques
Mouvements
Valeur du stock
```

---

# 39. DASHBOARD COMPTABILITÉ

Afficher :

```text
CA
Charges
Résultat
Créances
Dettes
Trésorerie
Factures impayées
Dépenses
TVA
```

---

# 40. NOTIFICATIONS

Implémente un système de notification.

Exemples :

```text
⚠ Farine sous le seuil
⚠ Beurre expire bientôt
⚠ Production en retard
⚠ Lot bloqué
⚠ Facture impayée
⚠ Client dépasse limite de crédit
✓ Production terminée
✓ Commande prête
```

---

# 41. AUDIT LOG

Chaque opération critique doit être auditée.

Créer :

```text
AuditLog
```

Avec :

```text
user_id
action
module
entity
entity_id
old_values
new_values
timestamp
ip_address
user_agent
```

Auditer notamment :

- création ;
- modification ;
- suppression logique ;
- validation ;
- annulation ;
- paiement ;
- fermeture comptable ;
- ajustement de stock ;
- modification de recette ;
- modification de prix.

---

# 42. SÉCURITÉ — EXIGENCE MAJEURE

Développe l'application selon les bonnes pratiques OWASP.

Protéger notamment contre :

- SQL injection ;
- XSS ;
- CSRF si architecture concernée ;
- Broken Access Control ;
- IDOR ;
- brute force ;
- credential stuffing ;
- fuite de secrets ;
- mauvaise gestion JWT ;
- élévation de privilèges ;
- mass assignment ;
- validation insuffisante ;
- upload dangereux ;
- exposition d'informations sensibles.

Implémente :

- validation serveur ;
- RBAC ;
- principe du moindre privilège ;
- rate limiting ;
- logs de sécurité ;
- headers HTTP sécurisés ;
- CORS restrictif ;
- gestion correcte des secrets ;
- mots de passe hashés avec une fonction adaptée ;
- expiration des tokens ;
- rotation/invalidations selon besoin ;
- transactions SQL ;
- contraintes de base de données ;
- prévention des accès horizontaux/verticaux non autorisés.

Ne jamais mettre :

```text
SECRET_KEY
DATABASE_PASSWORD
JWT_SECRET
API_KEY
```

directement dans le code.

---

# 43. VALIDATION DES DONNÉES

Toutes les données venant du frontend doivent être validées côté backend.

Exemples :

```text
quantité > 0
prix >= 0
taux >= 0
date_expiration >= date_reception
```

Les règles métier doivent être contrôlées dans les services backend.

---

# 44. TRANSACTIONS

Les opérations critiques doivent être atomiques.

Exemple :

```text
Démarrage production
      ↓
Vérification stock
      ↓
Consommation
      ↓
Production
      ↓
Création lot
      ↓
Mise à jour stock
```

Si une étape échoue :

```text
ROLLBACK
```

Ne jamais laisser la base dans un état partiellement modifié.

---

# 45. CONCURRENCE

Prends en compte les utilisateurs travaillant simultanément.

Exemples :

Deux utilisateurs ne doivent pas pouvoir consommer le même stock disponible au même moment et créer un stock négatif.

Utilise correctement :

- transactions ;
- contraintes ;
- verrouillage lorsque nécessaire ;
- isolation adaptée ;
- contrôle optimiste/pessimiste selon les cas.

---

# 46. SUPPRESSION

Évite la suppression physique des données métier critiques.

Utilise lorsque nécessaire :

```text
is_active
deleted_at
archived_at
cancelled_at
```

Les historiques comptables, stocks, productions et factures doivent être conservés.

---

# 47. API

Construis une API REST cohérente.

Respecte :

- HTTP status codes ;
- pagination ;
- filtres ;
- tri ;
- recherche ;
- validation ;
- erreurs structurées ;
- versionnement API si pertinent.

Exemple :

```text
/api/v1/products
/api/v1/stock
/api/v1/production-orders
/api/v1/customers
/api/v1/orders
/api/v1/accounting
```

Documente toutes les API avec OpenAPI/Swagger.

---

# 48. GESTION DES ERREURS

Créer un système global d'erreurs.

Format homogène :

```json
{
  "success": false,
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "message": "Stock insuffisant pour démarrer cette production.",
    "details": {}
  }
}
```

Ne jamais exposer les stack traces ou secrets en production.

---

# 49. FRONTEND

Créer une interface moderne, professionnelle et responsive.

Style :

- professionnel ;
- industriel ;
- sobre ;
- lisible ;
- orienté données ;
- responsive desktop/tablette.

Prévoir :

- sidebar ;
- topbar ;
- breadcrumbs ;
- tableaux ;
- filtres ;
- formulaires ;
- modales ;
- confirmations ;
- notifications ;
- badges de statut ;
- graphiques ;
- cartes KPI.

---

# 50. UX

Chaque opération importante doit être compréhensible.

Exemple :

```text
Créer un ordre de fabrication

1. Produit
2. Quantité
3. Recette
4. Date
5. Vérification des matières
6. Validation
7. Confirmation
```

Ne demande pas à l'utilisateur de saisir manuellement des données que le système peut calculer.

---

# 51. IMPRESSION ET EXPORT

Prévoir :

- PDF ;
- Excel/CSV ;
- impression.

Documents :

```text
Bon de commande
Bon de réception
Ordre de fabrication
Fiche de production
Bon de livraison
Facture
Avoir
Rapport de stock
Rapport de production
Rapport comptable
```

---

# 52. CODES-BARRES / QR CODES

Prévoir l'architecture pour permettre plus tard :

```text
Produit → Code-barres
Lot → QR code
Commande → QR code
Bon de livraison → QR code
```

Ne rends pas cette fonctionnalité obligatoire pour le MVP si elle ralentit le développement, mais prépare le modèle de données.

---

# 53. MULTI-ENTREPÔTS

Prévoir une architecture permettant plusieurs :

```text
sites
entrepôts
magasins
ateliers
emplacements
```

Même si la première version ne comporte qu'un seul site.

---

# 54. MULTI-DEVISES

Prévoir une architecture compatible avec plusieurs devises, sans rendre le MVP inutilement complexe.

La devise principale de l'entreprise doit être configurable.

---

# 55. COMPTABILITÉ ET CONTEXTE LOCAL

Le logiciel doit permettre de configurer le référentiel comptable et fiscal applicable à l'entreprise.

Ne hardcode pas des règles fiscales supposées.

Prévoir une couche configurable pour :

- plan comptable ;
- taxes ;
- journaux ;
- exercices ;
- périodes ;
- devises ;
- méthodes de paiement ;
- comptes par défaut.

Si le contexte de déploiement est le Cameroun, prévois une architecture compatible avec le référentiel comptable et les obligations fiscales applicables localement, mais **ne considère aucune règle fiscale comme définitive sans validation par un professionnel comptable local et/ou les textes officiels en vigueur**.

---

# 56. BASE DE DONNÉES

Conçois une base PostgreSQL normalisée.

Entités minimales :

```text
User
Role
Permission
UserRole
RolePermission

Product
ProductCategory
Unit

RawMaterial
RawMaterialCategory

Supplier
SupplierMaterial

Recipe
RecipeVersion
RecipeIngredient

PurchaseOrder
PurchaseOrderItem
GoodsReceipt
GoodsReceiptItem

Stock
StockLocation
StockBatch
StockMovement
StockAdjustment
StockReservation

ProductionOrder
ProductionOrderItem
ProductionConsumption
ProductionOutput
ProductionLoss
ProductionSchedule

Batch
QualityControl
QualityCriterion
QualityResult

Customer
SalesOrder
SalesOrderItem

Delivery
DeliveryItem

Invoice
InvoiceItem
CreditNote

Payment
PaymentMethod

Expense
ExpenseCategory

Employee
Department

FiscalYear
AccountingPeriod
ChartOfAccount
Journal
JournalEntry
JournalEntryLine
Tax
TaxRate
CostCenter
BankAccount
CashRegister

Notification
AuditLog
```

Ajoute toute entité supplémentaire nécessaire après analyse.

---

# 57. UML

Avant ou pendant l'implémentation, produis :

- diagramme de cas d'utilisation ;
- diagramme de classes ;
- diagrammes de séquence ;
- diagrammes d'activité ;
- diagramme d'architecture ;
- diagramme de déploiement.

Les diagrammes doivent correspondre au code réellement développé.

---

# 58. TESTS

Le projet doit avoir une vraie stratégie de tests.

## Tests unitaires

Tester :

- calcul recettes ;
- calcul besoins ;
- stock ;
- coût ;
- marge ;
- taxes ;
- comptabilité ;
- permissions.

## Tests d'intégration

Tester :

```text
Achat → réception → stock
Production → consommation → lot
Lot → qualité → stock
Commande → livraison → facture
Facture → paiement → comptabilité
```

## Tests sécurité

Tester :

- utilisateur non authentifié ;
- mauvais rôle ;
- accès à une ressource interdite ;
- tentative d'accès à une autre ressource par ID ;
- validation des données ;
- endpoints sensibles.

## Tests E2E

Prévoir les scénarios critiques de bout en bout.

---

# 59. DONNÉES DE DÉMONSTRATION

Crée un système de seed permettant de générer un environnement de démonstration.

Créer automatiquement :

### Produits

```text
Pain classique
Baguette
Pain complet
Croissant
Gâteau chocolat
Madeleine
Biscuit
```

### Matières

```text
Farine
Sucre
Sel
Levure
Œufs
Beurre
Lait
Chocolat
Cacao
```

### Utilisateurs

Créer un compte de démonstration par rôle.

Les mots de passe de démonstration doivent être explicitement signalés et ne jamais être utilisés en production.

---

# 60. DOCUMENTATION

Créer :

```text
README.md
ARCHITECTURE.md
DATABASE.md
API.md
SECURITY.md
DEPLOYMENT.md
ACCOUNTING.md
PRODUCTION.md
STOCK.md
TESTING.md
```

Le README doit expliquer :

- installation ;
- variables d'environnement ;
- lancement ;
- migration ;
- seed ;
- tests ;
- Docker ;
- déploiement.

---

# 61. VARIABLES D'ENVIRONNEMENT

Créer un `.env.example`.

Exemple :

```text
APP_ENV=
SECRET_KEY=
JWT_SECRET_KEY=

DATABASE_URL=

REDIS_URL=

CELERY_BROKER_URL=
CELERY_RESULT_BACKEND=

CORS_ORIGINS=
```

Ne jamais commit de véritables secrets.

---

# 62. DOCKER

Prévoir :

```text
docker-compose.yml
```

Services :

```text
frontend
backend
postgres
redis
celery_worker
celery_beat
nginx
```

Les services doivent avoir :

- healthchecks ;
- volumes ;
- réseau interne ;
- variables d'environnement ;
- politique de redémarrage raisonnable.

---

# 63. OBSERVABILITÉ

Prévoir :

- logs structurés ;
- logs applicatifs ;
- logs sécurité ;
- logs Celery ;
- logs API ;
- gestion des erreurs ;
- health endpoint.

Exemple :

```text
GET /health
GET /ready
```

---

# 64. SAUVEGARDES

Prévoir une stratégie de sauvegarde PostgreSQL.

Documenter :

```text
backup
restore
rotation
rétention
```

Tester réellement la restauration.

---

# 65. PERFORMANCE

Prévoir :

- index SQL ;
- pagination ;
- eager/lazy loading maîtrisé ;
- éviter N+1 ;
- cache Redis lorsque pertinent ;
- tâches Celery pour les traitements lourds ;
- requêtes optimisées ;
- agrégations SQL efficaces.

---

# 66. CE QUE TU DOIS FAIRE MAINTENANT

Travaille par étapes.

## PHASE 1 — AUDIT

Analyse le dépôt.

Produis :

```text
PROJECT_AUDIT.md
```

avec :

- structure existante ;
- technologies ;
- code réutilisable ;
- problèmes ;
- risques ;
- recommandations.

## PHASE 2 — ARCHITECTURE

Produis :

```text
ARCHITECTURE.md
DATABASE_DESIGN.md
API_DESIGN.md
SECURITY_DESIGN.md
ACCOUNTING_DESIGN.md
```

## PHASE 3 — MODÈLES

Implémente les modèles SQLAlchemy et migrations.

## PHASE 4 — BACKEND

Développe les services métier puis les API.

## PHASE 5 — FRONTEND

Développe les interfaces module par module.

## PHASE 6 — INTÉGRATION

Connecte frontend/backend.

## PHASE 7 — TESTS

Implémente les tests.

## PHASE 8 — SÉCURITÉ

Effectue une revue de sécurité.

## PHASE 9 — DOCKER

Prépare l'environnement de déploiement.

## PHASE 10 — DOCUMENTATION

Finalise toute la documentation.

---

# 67. RÈGLE DE DÉVELOPPEMENT

Ne me donne pas uniquement des explications théoriques.

Je veux que tu **crées réellement les fichiers, le code, les migrations, les tests, les composants frontend et les configurations nécessaires dans le dépôt**.

Après chaque grande étape :

1. vérifie le code ;
2. lance les tests ;
3. corrige les erreurs ;
4. vérifie les migrations ;
5. vérifie les imports ;
6. vérifie les endpoints ;
7. vérifie le frontend ;
8. mets à jour la documentation.

Ne considère jamais une fonctionnalité comme terminée uniquement parce que le code a été écrit.

Elle est terminée uniquement lorsque :

```text
CODE
 ↓
TESTS
 ↓
VALIDATION
 ↓
DOCUMENTATION
```

sont réalisés.

---

# 68. RÈGLE SUR LES ERREURS

Lorsque tu rencontres une erreur :

Ne contourne pas simplement le problème.

Analyse :

```text
Cause
Impact
Correction
Régression possible
Test
```

Puis corrige proprement.

Ne désactive pas une sécurité simplement parce qu'elle provoque une erreur.

---

# 69. RÈGLE SUR LES DÉPENDANCES

N'ajoute pas de bibliothèque inutile.

Avant d'ajouter une dépendance :

1. vérifie si une dépendance existante peut résoudre le problème ;
2. vérifie sa compatibilité ;
3. vérifie sa maintenance ;
4. vérifie sa sécurité ;
5. documente pourquoi elle est nécessaire.

---

# 70. RÈGLE SUR LA COMPTABILITÉ

La comptabilité est un module critique.

Ne fais pas de simplifications dangereuses du type :

```text
revenu = ventes - dépenses
```

uniquement.

Construis une structure capable de gérer :

```text
comptes
journaux
écritures
débits
crédits
périodes
exercices
clients
fournisseurs
taxes
banques
caisses
immobilisations si nécessaire
centres de coûts
```

Toute écriture doit respecter :

```text
SUM(DEBIT) = SUM(CREDIT)
```

Les écritures validées doivent être protégées contre les modifications arbitraires.

Pour les règles comptables ou fiscales spécifiques au pays, utilise uniquement des règles validées et configurables.

---

# 71. RÈGLE SUR LA PRODUCTION

La production doit être réellement reliée au stock.

Exemple :

```text
Production 1000 pains
        ↓
Consommation matières
        ↓
Stock matières diminué
        ↓
Production réelle
        ↓
Lot créé
        ↓
Stock produits finis augmenté
```

Ne crée pas des écrans indépendants qui ne communiquent pas entre eux.

---

# 72. RÈGLE SUR LA TRAÇABILITÉ

Toute opération alimentaire importante doit pouvoir être retracée.

Exemple :

```text
Produit vendu
↓
Lot
↓
Production
↓
Recette
↓
Matières
↓
Lots matières
↓
Fournisseurs
```

---

# 73. RÈGLE SUR LES DONNÉES HISTORIQUES

Les données historiques importantes ne doivent jamais être détruites arbitrairement.

Exemples :

- anciennes productions ;
- factures ;
- paiements ;
- mouvements de stock ;
- écritures comptables ;
- lots ;
- contrôles qualité.

Utiliser l'annulation, l'archivage ou les écritures correctives.

---

# 74. INSPIRATION DES ERP EXISTANTS

Pour concevoir l'application, étudie les fonctionnalités et bonnes pratiques générales présentes dans des solutions ERP/MRP et logiciels de gestion de boulangerie/pâtisserie existants, notamment les concepts de :

- gestion des recettes ;
- nomenclatures/BOM ;
- production ;
- planification ;
- stocks ;
- achats ;
- ventes ;
- lots ;
- traçabilité ;
- coûts ;
- comptabilité ;
- POS si pertinent ;
- gestion des pertes ;
- gestion des produits périssables.

Tu peux t'inspirer conceptuellement de solutions telles que :

- Odoo ;
- ERPNext ;
- Dolibarr ;
- SAP Business One ;
- Microsoft Dynamics ;
- solutions spécialisées de boulangerie/pâtisserie.

**Attention : ne copie aucun code, aucune interface propriétaire, aucun texte protégé ni aucune marque graphique.**

Inspire-toi uniquement des concepts fonctionnels et des bonnes pratiques générales.

---

# 75. PRIORITÉ DES FONCTIONNALITÉS

Priorité P0 — indispensable :

```text
Authentification
RBAC
Produits
Matières
Fournisseurs
Recettes
Stock
Production
Lots
Qualité
Clients
Commandes
Livraisons
Facturation
Comptabilité de base
Audit
```

Priorité P1 :

```text
Planification avancée
Coûts
Centres de coûts
Rapports
Notifications
Codes-barres
QR codes
```

Priorité P2 :

```text
Maintenance
IoT
Machines
Application mobile
Prévisions
IA
Portail client
Multi-sites avancé
```

---

# 76. OBJECTIF FINAL

À la fin du développement, je veux obtenir une application réellement exploitable permettant à une direction d'usine de gérer :

```text
PERSONNEL
   ↓
FOURNISSEURS
   ↓
ACHATS
   ↓
MATIÈRES
   ↓
STOCK
   ↓
RECETTES
   ↓
PRODUCTION
   ↓
QUALITÉ
   ↓
LOTS
   ↓
PRODUITS FINIS
   ↓
CLIENTS
   ↓
COMMANDES
   ↓
LIVRAISONS
   ↓
FACTURES
   ↓
PAIEMENTS
   ↓
COMPTABILITÉ
   ↓
ANALYSE FINANCIÈRE
   ↓
DASHBOARD DE DIRECTION
```

L'application doit être :

**sécurisée, cohérente, transactionnelle, traçable, testée, documentée, responsive, maintenable, évolutive et réellement interconnectée entre ses modules.**

Ne te contente pas de produire une maquette.

Je veux une **implémentation fonctionnelle complète**, avec backend, frontend, base de données, API, migrations, sécurité, comptabilité, tests, documentation et Docker.

Commence par **auditer le dépôt et produire le plan d'implémentation**, puis avance progressivement jusqu'à une version complète et testée.