from decimal import Decimal

from app.extensions import db
from app.models.purchasing import Supplier
from app.models.production import ProductionOrder, ProductionOrderStatus, WorkCenter
from app.models.reference import Product, ProductCategory, RawMaterial, RawMaterialCategory, Unit
from app.models.recipe import Recipe, RecipeIngredient, RecipeVersion, RecipeVersionStatus
from app.models.security import Permission, Role, RoleCode, User
from app.models.quality import (
    QualityCriterion, QualityCriterionCategory, QualityCriterionType, QualityTargetType,
)
from app.models.stock import StockBatch, StockMovement, StockMovementDirection, StockMovementType
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS
from app.services import stock_service

DEMO_SUPPLIERS = [
    ("F-001", "Minoterie du Cameroun", "contact@minoteriecm.local", "+237 600 000 001", "Douala, Cameroun"),
    ("F-002", "Ferme Laiterie de l'Ouest", "ventes@fermelait.local", "+237 600 000 002", "Bafoussam, Cameroun"),
    ("F-003", "Cacao Puro SA", "commercial@cacaopuro.local", "+237 600 000 003", "Nkolbisson, Yaoundé"),
    ("F-004", "Beurrerie Centrale", "info@beurrerie.local", "+237 600 000 004", "Bonabéri, Douala"),
]

DEMO_REFERENCE_DATA = {
    "units": [
        ("KG", "Kilogramme"), ("L", "Litre"), ("PIECE", "Pièce"), ("BOITE", "Boîte"),
    ],
    "product_categories": [
        ("PAINS", "Pains", "Produits de boulangerie"),
        ("VIENNOISERIES", "Viennoiseries", "Viennoiseries et feuilletées"),
        ("GATEAUX", "Gâteaux", "Gâteaux et pâtisseries"),
        ("BISCUITS", "Biscuits", "Biscuits et sablés"),
        ("FRIANDISES", "Friandises", "Friandises diverses"),
    ],
    "raw_material_categories": [
        ("FARINE", "Farines", "Farines et céréales"),
        ("SUCRES", "Sucres & Édulcorants", "Sucres et édulcorants"),
        ("LEVURES", "Levures", "Levures et agents de levée"),
        ("LAITAGES", "Œufs & Laitages", "Œufs, lait et laitages"),
        ("GRAISSES", "Matières grasses", "Beurre, margarine, huiles"),
        ("CHOCOCACAO", "Cacao & Chocolat", "Cacao et chocolats"),
    ],
    "products": [
        ("P-PAIN-001", "Pain classique", "PAINS", "PIECE", 1500),
        ("P-PAIN-002", "Baguette", "PAINS", "PIECE", 1200),
        ("P-PAIN-003", "Pain complet", "PAINS", "PIECE", 1800),
        ("P-VIEN-001", "Croissant", "VIENNOISERIES", "PIECE", 2500),
        ("P-GAT-001", "Gâteau chocolat", "GATEAUX", "PIECE", 10000),
        ("P-BIS-001", "Madeleine", "BISCUITS", "PIECE", 3000),
        ("P-BIS-002", "Biscuit sablé", "BISCUITS", "BOITE", 4500),
    ],
    "raw_materials": [
        ("M-FAR-001", "Farine de blé", "FARINE", "KG", 900),
        ("M-SUC-001", "Sucre", "SUCRES", "KG", 800),
        ("M-SUC-002", "Sucre glace", "SUCRES", "KG", 950),
        ("M-SEL-001", "Sel", "SUCRES", "KG", 600),
        ("M-LEV-001", "Levure boulangère", "LEVURES", "KG", 2000),
        ("M-OEU-001", "Œufs", "LAITAGES", "KG", 1800),
        ("M-BEU-001", "Beurre", "GRAISSES", "KG", 4500),
        ("M-LAI-001", "Lait", "LAITAGES", "L", 1200),
        ("M-CHO-001", "Chocolat noir", "CHOCOCACAO", "KG", 8000),
        ("M-CAC-001", "Cacao en poudre", "CHOCOCACAO", "KG", 6000),
    ],
}

DEMO_USERS = [
    {"username": "admin", "email": "admin@gestboulan.local", "password": "Admin@123456",
     "full_name": "Administrateur", "roles": [RoleCode.ADMINISTRATEUR]},
    {"username": "directeur", "email": "directeur@gestboulan.local", "password": "Directeur@123456",
     "full_name": "Directeur", "roles": [RoleCode.DIRECTEUR]},
    {"username": "resp_prod", "email": "production@gestboulan.local", "password": "Production@123456",
     "full_name": "Responsable production", "roles": [RoleCode.RESPONSABLE_PRODUCTION]},
    {"username": "magasinier", "email": "magasinier@gestboulan.local", "password": "Magasinier@123456",
     "full_name": "Magasinier", "roles": [RoleCode.MAGASINIER]},
    {"username": "qualite", "email": "qualite@gestboulan.local", "password": "Qualite@123456",
     "full_name": "Responsable qualité", "roles": [RoleCode.RESPONSABLE_QUALITE]},
    {"username": "commercial", "email": "commercial@gestboulan.local", "password": "Commercial@123456",
     "full_name": "Commercial", "roles": [RoleCode.COMMERCIAL]},
    {"username": "comptable", "email": "comptable@gestboulan.local", "password": "Comptable@123456",
     "full_name": "Comptable", "roles": [RoleCode.COMPTABLE]},
    {"username": "operateur", "email": "operateur@gestboulan.local", "password": "Operateur@123456",
     "full_name": "Opérateur", "roles": [RoleCode.OPERATEUR]},
]


def ensure_base_data():
    """Crée idempotemment permissions, rôles et comptes de démonstration."""
    for code, description in PERMISSION_DEFINITIONS.items():
        if not Permission.query.filter_by(code=code).first():
            db.session.add(Permission(code=code, description=description))

    for role_code, perms in ROLE_DEFAULT_PERMISSIONS.items():
        role = Role.query.filter_by(code=role_code).first()
        if not role:
            role = Role(code=role_code, name=_role_name(role_code))
            db.session.add(role)
        role.permissions = [
            p for p in Permission.query.filter(Permission.code.in_(perms)).all()
        ]

    for demo in DEMO_USERS:
        user = User.query.filter_by(username=demo["username"]).first()
        if not user:
            user = User(
                username=demo["username"],
                email=demo["email"],
                password=demo["password"],
                full_name=demo["full_name"],
            )
            db.session.add(user)
        roles = [Role.query.filter_by(code=r.value).one() for r in demo["roles"]]
        user.roles = roles

    _seed_reference_data()
    _seed_suppliers()
    stock_service.ensure_default_location()
    _seed_work_centers()
    _seed_recipes()
    _seed_production()

    db.session.commit()


def _seed_reference_data():
    units = {code: Unit(code=code, label=label) for code, label in DEMO_REFERENCE_DATA["units"]}
    for unit in units.values():
        if not Unit.query.filter_by(code=unit.code).first():
            db.session.add(unit)
    db.session.flush()

    pc_map = {}
    for code, label, desc in DEMO_REFERENCE_DATA["product_categories"]:
        if not ProductCategory.query.filter_by(code=code).first():
            cat = ProductCategory(code=code, label=label, description=desc)
            db.session.add(cat)
            db.session.flush()
        else:
            cat = ProductCategory.query.filter_by(code=code).first()
        pc_map[code] = cat

    rmc_map = {}
    for code, label, desc in DEMO_REFERENCE_DATA["raw_material_categories"]:
        if not RawMaterialCategory.query.filter_by(code=code).first():
            cat = RawMaterialCategory(code=code, label=label, description=desc)
            db.session.add(cat)
            db.session.flush()
        else:
            cat = RawMaterialCategory.query.filter_by(code=code).first()
        rmc_map[code] = cat

    for ref, label, cat_code, unit_code, price in DEMO_REFERENCE_DATA["products"]:
        if not Product.query.filter_by(reference=ref).first():
            db.session.add(Product(
                reference=ref, label=label,
                category_id=pc_map[cat_code].id, unit_id=units[unit_code].id,
                sale_price=price,
            ))

    for ref, label, cat_code, unit_code, price in DEMO_REFERENCE_DATA["raw_materials"]:
        if not RawMaterial.query.filter_by(reference=ref).first():
            db.session.add(RawMaterial(
                reference=ref, label=label,
                category_id=rmc_map[cat_code].id, unit_id=units[unit_code].id,
                purchase_price=price,
            ))


def _seed_suppliers():
    for code, name, email, phone, address in DEMO_SUPPLIERS:
        if not Supplier.query.filter_by(code=code).first():
            db.session.add(Supplier(
                code=code, name=name, email=email, phone=phone, address=address,
            ))


def _seed_work_centers():
    demo_centers = [
        ("WC-CUISSON-01", "Atelier de cuisson", 8),
        ("WC-FOURNITURE-01", "Atelier de fourniture", 8),
    ]
    for code, label, capacity in demo_centers:
        if not WorkCenter.query.filter_by(code=code).first():
            db.session.add(WorkCenter(code=code, label=label, capacity_hours_per_day=capacity))


def _seed_recipes():
    demo_recipes = [
        {
            "code": "R-PAIN-001",
            "product_ref": "P-PAIN-001",
            "label": "Pain classique",
            "yield_qty": "100",
            "ingredients": [
                ("M-FAR-001", "25", "5"),
                ("M-SEL-001", "0.3", "0"),
                ("M-SUC-001", "0.5", "0"),
                ("M-LEV-001", "0.5", "0"),
                ("M-LAI-001", "15", "0"),
            ],
        },
        {
            "code": "R-VIEN-001",
            "product_ref": "P-VIEN-001",
            "label": "Croissant",
            "yield_qty": "50",
            "ingredients": [
                ("M-FAR-001", "5", "0"),
                ("M-BEU-001", "1.5", "0"),
                ("M-LAI-001", "2", "0"),
                ("M-LEV-001", "0.2", "0"),
            ],
        },
    ]
    for spec in demo_recipes:
        if Recipe.query.filter_by(code=spec["code"]).first():
            continue
        product = Product.query.filter_by(reference=spec["product_ref"]).first()
        recipe = Recipe(code=spec["code"], product_id=product.id, label=spec["label"])
        version = RecipeVersion(
            version="1.0",
            status=RecipeVersionStatus.CURRENT.value,
            yield_qty=Decimal(spec["yield_qty"]),
        )
        for mat_ref, qty, loss in spec["ingredients"]:
            material = RawMaterial.query.filter_by(reference=mat_ref).first()
            version.ingredients.append(RecipeIngredient(
                raw_material_id=material.id,
                quantity=Decimal(qty),
                loss_pct=Decimal(loss),
            ))
        recipe.versions.append(version)
        db.session.add(recipe)


def _seed_production():
    """Seed OF démo « Pain classique × 200 » (brouillon, exécution laissée au manuel)."""
    recipe = Recipe.query.filter_by(code="R-PAIN-001").first()
    wc = WorkCenter.query.filter_by(code="WC-CUISSON-01").first()
    if not recipe or not wc:
        return
    if not ProductionOrder.query.filter_by(reference="OF-SEED-200").first():
        from datetime import date, timedelta
        version = recipe.current_version()
        if version is None:
            return
        order = ProductionOrder(
            reference="OF-SEED-200",
            product_id=recipe.product_id,
            recipe_version_id=version.id,
            work_center_id=wc.id,
            qty_prevue=200,
            date_planifiee=date.today() + timedelta(days=1),
            status=ProductionOrderStatus.BROUILLON,
            notes="OF de démonstration (jalon 6)",
        )
        db.session.add(order)


def _seed_traceability_demo(order, recipe, version):
    """Crée un parcours traçabilité bout-en-bout (jalon 07) :
    - Lots matière (farine + levure) en stock via create_batch + movement IN
    - ProductionConsumption sur l'OF (lots matière)
    - ProductionOutput : lot produit fini (LOT-PAIN-...) lié à l'OF + product
    Idempotent : on n'agit que si aucun ProductionOutput n'existe pour l'OF.
    """
    from app.models.production import ProductionConsumption, ProductionOutput

    if ProductionOutput.query.filter_by(production_order_id=order.id).count() > 0:
        return

    if order.status == ProductionOrderStatus.BROUILLON:
        order.status = ProductionOrderStatus.EN_PRODUCTION

    raw_materials = {
        ing.raw_material_id: ing
        for ing in version.ingredients
    }
    material_by_ref = {
        "M-FAR-001": RawMaterial.query.filter_by(reference="M-FAR-001").first(),
        "M-LEV-001": RawMaterial.query.filter_by(reference="M-LEV-001").first(),
        "M-LAI-001": RawMaterial.query.filter_by(reference="M-LAI-001").first(),
        "M-SUC-001": RawMaterial.query.filter_by(reference="M-SUC-001").first(),
        "M-SEL-001": RawMaterial.query.filter_by(reference="M-SEL-001").first(),
    }
    location_id = stock_service._default_location_id()

    mat_input_batches = {}
    for ref, mat in material_by_ref.items():
        if mat is None:
            continue
        ext_ref = f"SEED-{ref}"
        existing = StockBatch.query.filter_by(
            material_id=mat.id, external_reference=ext_ref,
        ).first()
        if existing is None:
            batch = StockBatch(
                reference=stock_service._next_batch_ref("LOT", mat.id),
                material_id=mat.id, location_id=location_id,
                external_reference=ext_ref,
            )
            db.session.add(batch)
            db.session.flush()
            db.session.add(StockMovement(
                batch_id=batch.id, direction=StockMovementDirection.IN,
                movement_type=StockMovementType.RECEIPT, quantity=Decimal("500"),
                reference=f"SEED-{ref}",
            ))
        else:
            batch = existing
        mat_input_batches[mat.id] = batch

    for mat_id, ing in raw_materials.items():
        batch = mat_input_batches.get(mat_id)
        if batch is None:
            continue
        needed = ing.quantity * order.qty_prevue / version.yield_qty
        if needed <= 0:
            continue
        db.session.add(StockMovement(
            batch_id=batch.id, direction=StockMovementDirection.OUT,
            movement_type=StockMovementType.PRODUCTION_CONSUME,
            quantity=needed, reference=order.reference,
        ))
        db.session.add(ProductionConsumption(
            production_order_id=order.id, raw_material_id=mat_id,
            batch_id=batch.id, qty=needed,
        ))

    product = Product.query.filter_by(reference="P-PAIN-001").first()
    if product is not None:
        finished_ext = f"SEED-OF-{order.reference}-PROD"
        existing_finished = StockBatch.query.filter_by(
            product_id=product.id, external_reference=finished_ext,
        ).first()
        if existing_finished is None:
            finished_batch = StockBatch(
                reference=stock_service._next_batch_ref("LOT", None),
                product_id=product.id, production_order_id=order.id,
                location_id=location_id, external_reference=finished_ext,
            )
            db.session.add(finished_batch)
            db.session.flush()
        else:
            finished_batch = existing_finished
        produced_qty = Decimal(str(order.qty_prevue))
        db.session.add(StockMovement(
            batch_id=finished_batch.id, direction=StockMovementDirection.IN,
            movement_type=StockMovementType.PRODUCTION_OUTPUT,
            quantity=produced_qty, reference=order.reference,
        ))
        db.session.add(ProductionOutput(
            production_order_id=order.id, product_id=product.id,
            batch_id=finished_batch.id, qty=produced_qty,
        ))


def _role_name(role_code):
    return {
        "ADMINISTRATEUR": "Administrateur",
        "DIRECTEUR": "Directeur",
        "RESPONSABLE_PRODUCTION": "Responsable production",
        "MAGASINIER": "Magasinier",
        "RESPONSABLE_QUALITE": "Responsable qualité",
        "COMMERCIAL": "Commercial",
        "COMPTABLE": "Comptable",
        "OPERATEUR": "Opérateur",
    }.get(role_code, role_code)


DEMO_QUALITY_CRITERIA = [
    ("QC-ASP-001", "Aspect visuel", "APPEARANCE", "BOOLEAN", "BATCH", None, None, None),
    ("QC-COU-001", "Couleur", "APPEARANCE", "CHOICE", "BATCH", None, None, None),
    ("QC-ODE-001", "Odeur", "APPEARANCE", "BOOLEAN", "BATCH", None, None, None),
    ("QC-TEX-001", "Texture", "PHYSICAL", "CHOICE", "BATCH", None, None, None),
    ("QC-POI-001", "Poids unitaire (g)", "PHYSICAL", "NUMERIC", "BATCH", "100", "5000", "g"),
    ("QC-EMB-001", "Emballage intact", "PHYSICAL", "BOOLEAN", "BATCH", None, None, None),
    ("QC-ETI-001", "Étiquetage conforme", "COMPLIANCE", "BOOLEAN", "BATCH", None, None, None),
    ("QC-CON-001", "Conformité réglementaire", "COMPLIANCE", "BOOLEAN", "BATCH", None, None, None),
]


def seed_traceability_demo():
    """
    Seed démo traçabilité jalon 07 : crée le parcours complet
    réception farine/levure → OF exécuté → lot produit fini.
    À appeler manuellement pour setup de démo.
    """
    from app.extensions import db

    recipe = Recipe.query.filter_by(code="R-PAIN-001").first()
    wc = WorkCenter.query.filter_by(code="WC-CUISSON-01").first()
    product = Product.query.filter_by(reference="P-PAIN-001").first()
    if not recipe or not wc or not product:
        raise RuntimeError("Donnees de demo manquantes (recipe, WC, product)")
    version = recipe.current_version()
    if version is None:
        raise RuntimeError("Version de recette non trouvee")

    if ProductionOrder.query.filter_by(reference="OF-SEED-TRACE-200").first():
        return

    from datetime import date, timedelta
    order = ProductionOrder(
        reference="OF-SEED-TRACE-200",
        product_id=product.id,
        recipe_version_id=version.id,
        work_center_id=wc.id,
        qty_prevue=200,
        date_planifiee=date.today() + timedelta(days=1),
        status=ProductionOrderStatus.EN_PRODUCTION,
        notes="OF démo traçabilité (jalon 07)",
    )
    db.session.add(order)
    db.session.flush()
    _seed_traceability_demo(order, recipe, version)
    db.session.commit()


def seed_quality_demo():
    """Seed démo qualité jalon 08 : crée les 8 critères qualité."""
    from app.extensions import db

    count = QualityCriterion.query.count()
    if count > 0:
        return
    for code, label, category, ctype, target_type, vmin, vmax, unit in DEMO_QUALITY_CRITERIA:
        db.session.add(QualityCriterion(
            code=code, label=label,
            target_type=QualityTargetType(target_type),
            category=QualityCriterionCategory[category],
            criterion_type=QualityCriterionType[ctype],
            value_min=Decimal(vmin) if vmin else None,
            value_max=Decimal(vmax) if vmax else None,
            unit=unit,
        ))
    db.session.commit()
