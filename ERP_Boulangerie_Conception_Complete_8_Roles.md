# ERP de gestion d'une usine de boulangerie, pâtisserie et friandises
## Document de conception fonctionnelle — acteurs, workflows, permissions, modules et interactions

**Version : 2.0 — Référence des rôles : 8 comptes**

### 1. Contexte

L'application est un ERP métier destiné à une usine qui fabrique et commercialise notamment du pain, des gâteaux, des viennoiseries et diverses friandises.

Le système couvre le cycle complet :

**Approvisionnement → Réception → Stock/Lots → Recettes → Planification → Production → Qualité → Vente → Livraison → Facturation → Paiement → Comptabilité → Pilotage.**

L'objectif est d'éviter une succession d'interfaces CRUD indépendantes. Chaque opération doit produire les effets métier attendus dans les autres modules, être contrôlée par les permissions et rester traçable.

### 2. Acteurs officiels

Le modèle de référence est volontairement limité à **8 rôles système** :

| Username | Rôle | Mission |
|---|---|---|
| `admin` | Administrateur | Sécurité, utilisateurs, rôles, permissions, paramètres techniques et audit technique |
| `directeur` | Directeur | Pilotage, validations, supervision, KPI, rapports et décisions |
| `resp_prod` | Responsable production | Recettes, planification, ordres de fabrication, suivi de production et rendement |
| `magasinier` | Magasinier | Approvisionnements, réceptions, stock, lots, inventaires et préparation |
| `qualite` | Responsable qualité | Contrôles, quarantaine, libération/blocage des lots et non-conformités |
| `commercial` | Commercial | Clients, commandes, ventes et suivi des livraisons |
| `comptable` | Comptable | Facturation, paiements, caisse/banque, comptabilité et clôture |
| `operateur` | Opérateur production | Exécution des ordres de fabrication et déclaration des résultats |

**Règle importante :** Achats, logistique, caisse et audit sont des **fonctions/modules**, pas de nouveaux rôles obligatoires. Ils sont répartis entre les 8 rôles ci-dessus.

### 3. Modules et pilote

| Module | Pilote | Supervision |
|---|---|---|
| Administration & sécurité | `admin` | `directeur` |
| Référentiels | `admin` | `directeur` |
| Approvisionnement & achats | `magasinier` | `directeur` |
| Réceptions | `magasinier` | `directeur` |
| Stock & lots | `magasinier` | `directeur` |
| Recettes | `resp_prod` | `qualite` / `directeur` |
| Planification & production | `resp_prod` | `directeur` |
| Contrôle qualité | `qualite` | `directeur` |
| Clients & ventes | `commercial` | `directeur` |
| Livraisons | `commercial` | `directeur` |
| Facturation & paiements | `comptable` | `directeur` |
| Comptabilité | `comptable` | `directeur` |
| Rapports & pilotage | `directeur` | `directeur` |
| Audit technique | `admin` | `directeur` |

### 4. Modèle de permissions

Le système utilise un **RBAC** (Role-Based Access Control). Les permissions sont contrôlées côté backend.

Actions principales :

- `view` : consulter
- `create` : créer
- `update` : modifier
- `archive` : archiver
- `delete` : supprimer lorsque le métier l'autorise
- `validate` : valider
- `approve` : approuver
- `cancel` : annuler
- `execute` : exécuter
- `export` : exporter
- `manage` : administrer

Les actions sensibles dépendent également de l'état du document.

### 5. Matrice synthétique des permissions

| Domaine | admin | directeur | resp_prod | magasinier | qualite | commercial | comptable | operateur |
|---|---|---|---|---|---|---|---|---|
| Utilisateurs/rôles | Gérer | Lire | — | — | — | — | — | — |
| Produits/matières | Gérer | Lire/valider | Lire | Gérer stock | Lire | Lire | Lire | Lire |
| Achats/réceptions | Gérer | Approuver/superviser | Lire | Créer/réceptionner | Contrôler | Lire | Contrôler factures | — |
| Stock/lots | Gérer | Superviser | Lire | Piloter | Bloquer/libérer | Lire | Lire | Consommer/déclarer |
| Production | Gérer | Superviser | Piloter | Préparer | Contrôler | Lire | Lire | Exécuter |
| Qualité | Gérer | Superviser | Signaler | Appliquer blocage | Piloter | Lire | Lire | Signaler |
| Ventes/commandes | Gérer | Superviser | Lire | Réserver/préparer | Lire | Piloter | Lire | — |
| Livraisons | Gérer | Superviser | Lire | Préparer | Lire | Piloter | Lire | — |
| Facturation/paiements | Gérer | Superviser | Lire | Lire | Lire | Lire | Piloter | — |
| Comptabilité | Gérer techniquement | Superviser | Lire | Lire | Lire | Lire | Piloter | — |
| Clôture | Technique | Approuver | Lire | — | — | — | Piloter | — |

### 6. Workflow global

```text
BESOIN / PRÉVISION
       ↓
APPROVISIONNEMENT
       ↓
COMMANDE FOURNISSEUR
       ↓
RÉCEPTION → CONTRÔLE → LOTS → STOCK
                              ↓
                        PLANIFICATION
                              ↓
                       ORDRE DE FABRICATION
                              ↓
                 PRÉPARATION DES MATIÈRES
                              ↓
                         PRODUCTION
                              ↓
                    CONTRÔLE QUALITÉ
                       ↓             ↓
                  CONFORME       NON CONFORME
                       ↓             ↓
                STOCK PF       QUARANTAINE/BLOCAGE
                       ↓
                  COMMANDE CLIENT
                       ↓
                    PRÉPARATION
                       ↓
                    LIVRAISON
                       ↓
                   FACTURATION
                       ↓
                     PAIEMENT
                       ↓
                 COMPTABILITÉ
                       ↓
              RAPPORTS / PILOTAGE
```

### 7. Workflow de `admin`

**Objectif :** administrer la plateforme sans intervenir dans les décisions métier.

```text
Créer utilisateur
→ attribuer un rôle
→ activer le compte
→ gérer permissions
→ contrôler sessions
→ consulter audit
→ désactiver si nécessaire
```

Responsabilités :
- utilisateurs ;
- rôles et permissions ;
- paramètres techniques ;
- sécurité ;
- journaux techniques ;
- configuration autorisée.

L'admin ne doit pas obtenir automatiquement le pouvoir de modifier les écritures comptables ou de valider les opérations métier sensibles.

### 8. Workflow de `directeur`

Le directeur supervise toute l'entreprise.

```text
Dashboard
→ alertes
→ KPI
→ validations nécessaires
→ analyse ventes
→ analyse production
→ analyse stocks
→ analyse qualité
→ analyse trésorerie
→ rapports
→ décisions
```

Il peut notamment :
- approuver les opérations soumises à seuil ;
- consulter tous les modules ;
- superviser les stocks ;
- suivre la rentabilité ;
- surveiller les impayés ;
- contrôler les performances de production ;
- consulter les audits.

### 9. Workflow de `magasinier`

Le magasinier pilote le cycle physique des matières et produits.

#### Approvisionnement

```text
Besoin
→ demande/identification du besoin
→ fournisseur
→ commande
→ suivi
→ réception
```

#### Réception

```text
Commande fournisseur
→ arrivée
→ vérification document
→ comptage
→ lots
→ expiration si applicable
→ contrôle
→ réception validée
→ entrée stock
```

#### Stock

```text
Réception → entrée
Production → sortie matières
Transfert → sortie A / entrée B
Livraison → sortie produits finis
Inventaire → comptage → écart → approbation → ajustement
```

Le magasinier ne doit pas modifier directement une quantité sans mouvement justifié.

### 10. Workflow de `resp_prod`

```text
Prévisions
→ planification
→ sélection recette/version
→ création OF
→ calcul besoins
→ vérification stock
→ réservation/préparation
→ validation OF
→ lancement
→ suivi
→ contrôle des résultats
→ clôture OF
```

Le responsable production gère :
- recettes ;
- versions ;
- rendement théorique ;
- ordres de fabrication ;
- planification ;
- consommations ;
- quantités produites ;
- pertes ;
- analyse du rendement.

### 11. Workflow de `operateur`

L'opérateur exécute, il ne pilote pas les paramètres globaux.

```text
Consulter OF
→ vérifier instructions
→ démarrer
→ réaliser opérations
→ déclarer consommations
→ déclarer quantité produite
→ déclarer pertes
→ signaler anomalie
→ terminer étape
```

Il ne peut pas :
- modifier une recette validée ;
- modifier les coûts ;
- libérer un lot qualité ;
- clôturer une période comptable ;
- attribuer des permissions.

### 12. Workflow de `qualite`

```text
Lot soumis
→ plan de contrôle
→ contrôles/observations
→ décision
   ├── Conforme → Libération
   ├── Quarantaine → Analyse → Recontrôle
   └── Non conforme → Blocage → Action corrective → Décision
```

Un lot bloqué ne doit pas pouvoir être utilisé en production ou vendu lorsque les règles métier l'interdisent.

### 13. Workflow de `commercial`

```text
Client
→ commande
→ vérification conditions
→ validation
→ vérification/réservation stock
→ préparation
→ livraison
→ transmission facturation
→ suivi client
```

Fonctions :
- clients ;
- commandes ;
- tarifs ;
- remises selon permissions ;
- disponibilité ;
- suivi des livraisons ;
- retours et réclamations.

### 14. Workflow de `comptable`

```text
Livraison/événement
→ facture
→ contrôle
→ émission
→ créance
→ paiement
→ rapprochement
→ écriture comptable
→ contrôle
→ clôture
```

Le comptable gère :
- factures ;
- avoirs ;
- paiements ;
- caisse ;
- banque ;
- créances ;
- dettes ;
- journaux ;
- écritures ;
- rapprochements ;
- périodes comptables ;
- clôture.

### 15. Achats → stock → comptabilité

```text
Besoin
→ commande fournisseur
→ réception
→ lot/matière
→ stock
→ facture fournisseur
→ dette fournisseur
→ paiement
→ comptabilité
```

La réception physique et la facture financière doivent rester liées mais peuvent arriver à des moments différents.

### 16. Production → qualité → stock

```text
OF
→ réservation matières
→ consommation
→ fabrication
→ quantité produite
→ lot produit fini
→ contrôle qualité
→ libération
→ stock produits finis
```

Une production non conforme ne doit pas devenir automatiquement disponible à la vente.

### 17. Vente → livraison → facturation → comptabilité

```text
Commande client
→ validation
→ réservation
→ préparation
→ sélection lots
→ livraison
→ sortie stock
→ facture
→ créance
→ paiement
→ lettrage/comptabilité
```

### 18. Comptabilité intégrée

La comptabilité doit être alimentée par les événements métiers plutôt que par une ressaisie systématique.

Exemples :

| Événement | Impact |
|---|---|
| Vente facturée | Créance client + produit + taxes |
| Achat facturé | Dette fournisseur + charge/stock + taxes |
| Paiement client | Banque/caisse + diminution créance |
| Paiement fournisseur | Banque/caisse + diminution dette |
| Dépense | Charge + banque/caisse/dette |
| Ajustement stock | Variation de stock selon règles retenues |

Les comptes, taxes et règles doivent être configurables selon le référentiel comptable et fiscal réellement retenu par l'entreprise.

### 19. États métier

| Objet | Cycle |
|---|---|
| Demande | Brouillon → Soumise → Approuvée/Rejetée |
| Commande achat | Brouillon → Validée → Envoyée → Partielle → Reçue/Annulée |
| Réception | Brouillon → Contrôle → Validée |
| OF | Brouillon → Planifié → Validé → En cours → Terminé |
| Lot qualité | Quarantaine → Libéré/Bloqué |
| Commande client | Brouillon → Validée → Réservée → Préparée → Livrée → Clôturée |
| Livraison | Préparation → Expédiée → Livrée |
| Facture | Brouillon → Émise → Partiellement payée → Payée/En retard |
| Écriture | Brouillon → Validée |
| Période | Ouverte → Pré-clôture → Fermée |

### 20. Workflows d'exception

#### Rupture de matière
`OF → alerte → attente → approvisionnement/transfert → réception → reprise`

#### Réception partielle
`Commande → réception partielle → reliquat → réception suivante → clôture`

#### Matière non conforme
`Réception → quarantaine → contrôle → rejet/retour ou libération`

#### Produit fini non conforme
`Contrôle → blocage → analyse → décision corrective/rebut/retraitement selon règles`

#### Erreur de facture
Une facture validée n'est pas supprimée : utiliser une procédure contrôlée d'annulation, d'avoir ou de correction.

#### Écart inventaire
`Comptage → analyse → approbation → ajustement → audit`

### 21. Interactions intermodules

| Source | Destination | Déclencheur | Effet |
|---|---|---|---|
| Achats | Stock | Réception | Entrée matière + lot |
| Achats | Comptabilité | Facture | Dette fournisseur |
| Stock | Production | Préparation | Matières disponibles |
| Production | Stock | Fin OF | Produits finis + pertes |
| Production | Qualité | Lot produit | Contrôle |
| Qualité | Stock | Libération/blocage | Disponibilité du lot |
| Ventes | Stock | Livraison | Sortie produits |
| Ventes | Facturation | Livraison éligible | Facture |
| Facturation | Comptabilité | Facture validée | Créance |
| Paiement | Comptabilité | Règlement | Lettrage |
| Tous | Audit | Action sensible | Trace |

### 22. Audit et traçabilité

Pour chaque action sensible, conserver :
- utilisateur ;
- date/heure ;
- action ;
- ressource ;
- résultat ;
- référence métier ;
- anciennes/nouvelles valeurs lorsque nécessaire.

Actions à auditer :
- validation ;
- annulation ;
- ajustement stock ;
- blocage/libération qualité ;
- OF ;
- facture/avoir ;
- paiement ;
- écriture ;
- clôture ;
- changement de permission.

### 23. Sécurité

Principes :
1. moindre privilège ;
2. RBAC côté backend ;
3. contrôle des transitions d'état ;
4. transactions atomiques ;
5. validation serveur ;
6. protection contre doubles soumissions ;
7. audit ;
8. sauvegardes ;
9. secrets hors code source ;
10. tests d'autorisation ;
11. protection des périodes comptables ;
12. absence de suppression destructive des données financières validées.

### 24. Architecture recommandée

```text
Next.js
   ↓
RTK Query / Zustand
   ↓
API Flask
   ↓
Authentification + RBAC
   ↓
Services métier
   ↓
SQLAlchemy
   ↓
PostgreSQL
   ↓
Audit / événements / rapports
```

Services métier recommandés :

- `ProductService`
- `SupplierService`
- `PurchaseService`
- `ReceivingService`
- `InventoryService`
- `LotService`
- `RecipeService`
- `ProductionOrderService`
- `QualityService`
- `CustomerService`
- `SalesOrderService`
- `DeliveryService`
- `InvoiceService`
- `PaymentService`
- `AccountingService`
- `BankService`
- `CashService`
- `ReportService`
- `AuditService`

### 25. Règle fondamentale pour les CRUD

Un CRUD ne doit pas contourner les workflows.

Exemple : **réceptionner une commande** ne signifie pas simplement modifier `status = received`.

Le backend doit réaliser dans une transaction :

```text
Validation réception
→ création/identification des lots
→ mouvement d'entrée stock
→ mise à jour quantités reçues
→ mise à jour reliquat commande
→ audit
→ événements associés
```

Même principe pour :
- production ;
- livraison ;
- facturation ;
- paiement ;
- inventaire ;
- clôture.

### 26. KPI

**Ventes :** chiffre d'affaires, ventes par produit/client, impayés.

**Production :** prévu/réalisé, rendement, pertes, rejets.

**Stock :** valeur, ruptures, expirations, rotation, stock dormant.

**Achats :** dépenses, délais fournisseurs, écarts de prix.

**Qualité :** conformité, lots bloqués, non-conformités, causes.

**Finance :** trésorerie, créances, dettes, charges, résultat.

### 27. Critères d'acceptation

Le système est considéré fonctionnel lorsque :

- chaque rôle ne voit que ses fonctions autorisées ;
- les transitions d'état sont contrôlées ;
- le stock est calculé à partir de mouvements ;
- les lots sont traçables ;
- la production consomme réellement les matières ;
- les produits finis sont soumis au contrôle qualité ;
- les lots bloqués ne sont pas vendables/utilisables ;
- commandes, livraisons et factures sont liées ;
- les paiements mettent à jour les soldes ;
- les écritures sont équilibrées ;
- les périodes fermées sont protégées ;
- les opérations sensibles sont auditables ;
- les tableaux de bord reflètent les données réelles.

### 28. Workflow journalier résumé

| Acteur | Workflow |
|---|---|
| `admin` | Sécurité → utilisateurs → permissions → audit |
| `directeur` | Dashboard → alertes → validations → KPI → décisions |
| `resp_prod` | Planification → OF → matières → production → rendement |
| `magasinier` | Approvisionnement → réception → lots → stock → inventaire |
| `qualite` | Contrôle → décision → blocage/libération → actions correctives |
| `commercial` | Clients → commandes → préparation → livraison → suivi |
| `comptable` | Factures → paiements → rapprochements → écritures → clôture |
| `operateur` | OF → exécution → consommations → production → pertes → anomalies |

### 29. Conclusion

L'application doit être conçue comme un **ERP intégré pour une usine de boulangerie**, et non comme huit interfaces CRUD isolées.

Le principe central est :

**un événement métier → une transaction contrôlée → des effets cohérents sur les autres modules → une trace d'audit.**

Le modèle de référence reste volontairement limité aux **8 rôles officiels** : `admin`, `directeur`, `resp_prod`, `magasinier`, `qualite`, `commercial`, `comptable`, `operateur`.

Cette base pourra ensuite servir directement au cahier des charges technique, au modèle de données, au RBAC, aux API Flask, aux interfaces Next.js, aux tests et au prompt d'implémentation OpenCode.
