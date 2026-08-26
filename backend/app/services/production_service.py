from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import cast, func, text, Integer

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.production import (
    ProductionConsumption, ProductionLoss, ProductionOrder,
    ProductionOrderItem, ProductionOrderStatus, ProductionOutput,
    ProductionSchedule, ProductionScheduleStatus, WorkCenter, WorkCenterStatus,
)
from app.models.reference import Product
from app.models.stock import StockBatch
from app.models.recipe import Recipe, RecipeVersion
from app.permissions.permissions import PERMISSION_DEFINITIONS
from app.services import recipe_service, stock_service
from app.utils.audit import audit

_REF_LOCK_ORDERS = 44


# ---------------------------------------------------------------------------
# Référence
# ---------------------------------------------------------------------------
def _next_order_reference():
    db.session.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": _REF_LOCK_ORDERS})
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    count = ProductionOrder.query.filter(
        ProductionOrder.reference.like(f"OF-{today}-%")
    ).count() + 1
    return f"OF-{today}-{count:04d}"


def _next_product_lot_ref(product_id):
    product = db.session.get(Product, product_id)
    prefix = f"LOT-{product.reference}" if product else "LOT"
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    like = f"{prefix}-{today}-%"
    max_suffix = db.session.query(
        func.max(cast(func.right(StockBatch.reference, 4), Integer))
    ).filter(StockBatch.reference.like(like)).scalar()
    nxt = (max_suffix or 0) + 1
    return f"{prefix}-{today}-{nxt:04d}"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _get_order_or_404(order_id):
    order = db.session.get(ProductionOrder, order_id)
    if not order or not order.is_active:
        raise NotFoundError("Ordre de fabrication introuvable.", code="ORDER_NOT_FOUND")
    return order


def _require_status(order, *statuses):
    if order.status not in statuses:
        raise ConflictError(
            f"Transition impossible depuis l'etat {order.status.value}.",
            code="ORDER_INVALID_TRANSITION",
        )


def _guard_recipe_current(recipe_id):
    recipe = db.session.get(Recipe, recipe_id)
    if not recipe:
        raise ValidationError(f"Recette introuvable : {recipe_id}", code="UNKNOWN_RECIPE")
    version = recipe_service.get_current_version(recipe_id)
    return recipe, version


def _recompute(order):
    qty_produite = Decimal("0")
    qty_rejetee = Decimal("0")
    pertes = Decimal("0")
    for out in order.outputs:
        qty_produite += Decimal(out.qty or 0)
        qty_rejetee += Decimal(out.qty_rejetee or 0)
    for cons in order.consumptions:
        pertes += Decimal(cons.pertes_qty or 0)
    for loss in order.losses:
        pertes += Decimal(loss.qty or 0)
    order.qty_produite = qty_produite
    order.qty_rejetee = qty_rejetee
    order.pertes_qty = pertes
    if qty_produite > 0:
        order.rendement = (qty_produite / Decimal(order.qty_prevue) * 100).quantize(Decimal("0.01"))
    else:
        order.rendement = None


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------
def create_production_order(data):
    product_id = data.get("product_id")
    recipe_id = data.get("recipe_id")
    qty_prevue = data.get("qty_prevue")
    if qty_prevue is None or Decimal(str(qty_prevue)) <= 0:
        raise ValidationError("La quantite prevue doit etre strictement positive.", code="INVALID_ORDER_QUANTITY")

    from app.models.reference import Product
    product = db.session.get(Product, product_id)
    if not product:
        raise ValidationError(f"Produit introuvable : {product_id}", code="UNKNOWN_PRODUCT")
    if not product.is_finished:
        raise ValidationError("Le produit cible doit etre un produit fini.", code="PRODUCT_NOT_FINISHED")

    recipe, version = _guard_recipe_current(recipe_id)

    work_center_id = data.get("work_center_id")
    if work_center_id is not None:
        wc = db.session.get(WorkCenter, work_center_id)
        if not wc:
            raise NotFoundError("Atelier introuvable.", code="WORKCENTER_NOT_FOUND")
        if wc.status != WorkCenterStatus.ACTIF:
            raise ValidationError("L'atelier n'est pas actif.", code="WORKCENTER_INACTIVE")

    priority = data.get("priority", 5)
    if priority < 1 or priority > 10:
        raise ValidationError("La priorite doit etre comprise entre 1 et 10.", code="INVALID_PRIORITY")

    prep = version.prep_minutes or 0
    cook = version.cook_minutes or 0
    temps_prevu = (Decimal(prep) + Decimal(cook)) * (Decimal(str(qty_prevue)) / Decimal(version.yield_qty))

    order = ProductionOrder(
        reference=_next_order_reference(),
        product_id=product_id,
        recipe_version_id=version.id,
        work_center_id=work_center_id,
        qty_prevue=Decimal(str(qty_prevue)),
        operateurs=data.get("operateurs", 0),
        priority=priority,
        date_planifiee=data.get("date_planifiee"),
        notes=data.get("notes"),
        temps_prevu_min=temps_prevu,
        status=ProductionOrderStatus.BROUILLON,
    )
    db.session.add(order)
    audit("create", "production", "ProductionOrder", order.id, new_values={"reference": order.reference})
    db.session.commit()
    return order


def get_order(order_id, include_details=True):
    order = _get_order_or_404(order_id)
    return order.to_dict(include_details=include_details)


def list_orders(page=1, limit=20, status=None, work_center_id=None, search=None):
    query = ProductionOrder.query.filter_by(is_active=True)
    if status:
        query = query.filter(ProductionOrder.status == status)
    if work_center_id is not None:
        query = query.filter(ProductionOrder.work_center_id == work_center_id)
    if search:
        like = f"%{search}%"
        query = query.filter(ProductionOrder.reference.ilike(like))
    total = query.count()
    items = (
        query.order_by(ProductionOrder.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [o.to_dict(include_details=False) for o in items],
        "page": page, "limit": limit, "total": total,
    }


def update_production_order(order_id, data):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.BROUILLON)
    for field in ("work_center_id", "priority", "date_planifiee", "operateurs", "notes"):
        if field in data and data[field] is not None:
            setattr(order, field, data[field])
    audit("update", "production", "ProductionOrder", order.id, new_values={"reference": order.reference})
    db.session.commit()
    return order


# ---------------------------------------------------------------------------
# Cycle de vie
# ---------------------------------------------------------------------------
def plan_order(order_id, data=None):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.BROUILLON)
    if order.date_planifiee is None and (not data or data.get("date_planifiee") is None):
        raise ValidationError("Une date planifiee est requise pour planifier.", code="ORDER_MISSING_PLANNING")
    if order.work_center_id is None and (not data or data.get("work_center_id") is None):
        raise ValidationError("Un atelier est requis pour planifier.", code="ORDER_MISSING_PLANNING")
    if data:
        if data.get("date_planifiee") is not None:
            order.date_planifiee = data["date_planifiee"]
        if data.get("work_center_id") is not None:
            order.work_center_id = data["work_center_id"]
    wc = db.session.get(WorkCenter, order.work_center_id)
    if wc.status != WorkCenterStatus.ACTIF:
        raise ValidationError("L'atelier n'est pas actif.", code="WORKCENTER_INACTIVE")

    sched = order.schedules[0] if order.schedules else ProductionSchedule(production_order_id=order.id)
    sched.work_center_id = order.work_center_id
    sched.date_planifiee = order.date_planifiee
    sched.priority = order.priority
    sched.status = ProductionScheduleStatus.PLANIFIE
    if order.temps_prevu_min:
        sched.duree_prevue_min = order.temps_prevu_min
    db.session.add(sched)
    order.status = ProductionOrderStatus.PLANIFIE
    audit("plan", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    return order


def validate_order(order_id):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.PLANIFIE)
    availability = recipe_service.check_availability(
        version_id=order.recipe_version_id, target_qty=order.qty_prevue
    )
    if not availability["ok"]:
        raise ConflictError(
            "Matieres premieres insuffisantes pour valider l'ordre.",
            code="INSUFFICIENT_STOCK", details={"shortfall": availability["items"]},
        )
    order.status = ProductionOrderStatus.VALIDE
    audit("validate", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    return order


def prepare_order(order_id):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.VALIDE)
    order.status = ProductionOrderStatus.PREPARATION
    audit("prepare", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    return order


def start_order(order_id):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.PREPARATION)
    order.status = ProductionOrderStatus.EN_PRODUCTION
    order.started_at = datetime.now(timezone.utc)
    audit("start", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    return order


def to_quality_order(order_id):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.EN_PRODUCTION)
    if not order.outputs:
        raise ConflictError(
            "Au moins une production doit etre enregistree avant le controle qualite.",
            code="ORDER_NO_OUTPUT",
        )
    order.status = ProductionOrderStatus.CONTROLE_QUALITE
    audit("to_quality", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    # Création automatique d'un contrôle qualité pour chaque lot produit
    from app.services import quality_service
    for out in order.outputs:
        if out.batch_id is not None:
            quality_service.create_control({
                "target_type": "BATCH",
                "batch_id": out.batch_id,
                "criterion_ids": [],
            })
    return order


def complete_order(order_id, data=None):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.CONTROLE_QUALITE)
    _recompute(order)
    if data and data.get("temps_reel_min") is not None:
        order.temps_reel_min = Decimal(str(data["temps_reel_min"]))
    order.status = ProductionOrderStatus.TERMINE
    order.completed_at = datetime.now(timezone.utc)
    audit("complete", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    return order


def release_order(order_id):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.TERMINE)
    order.status = ProductionOrderStatus.LIBERE
    order.released_at = datetime.now(timezone.utc)
    audit("release", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    return order


def cancel_order(order_id):
    order = _get_order_or_404(order_id)
    if order.status not in (ProductionOrderStatus.BROUILLON, ProductionOrderStatus.PLANIFIE, ProductionOrderStatus.VALIDE):
        raise ConflictError(
            "Un ordre ne peut etre annule qu'avant la preparation.",
            code="ORDER_NOT_CANCELLABLE",
        )
    order.status = ProductionOrderStatus.ANNULE
    order.soft_delete()
    audit("cancel", "production", "ProductionOrder", order.id, new_values={"status": order.status.value})
    db.session.commit()
    return order


# ---------------------------------------------------------------------------
# Consommation / Production
# ---------------------------------------------------------------------------
def consume(order_id, items):
    order = _get_order_or_404(order_id)
    _require_status(order, ProductionOrderStatus.EN_PRODUCTION)
    for item in items:
        rm_id = item["raw_material_id"]
        qty = Decimal(str(item["qty"]))
        if qty <= 0:
            raise ValidationError("La quantite consommee doit etre positive.", code="INVALID_CONSUMPTION_QTY")
        pertes = Decimal(str(item.get("pertes_qty") or 0))
        batch_id = item.get("batch_id")
        if batch_id is not None:
            stock_service._apply_out_guarded(
                batch_id, qty, stock_service.StockMovementType.PRODUCTION_CONSUME,
                reference=order.reference,
            )
            db.session.add(ProductionConsumption(
                production_order_id=order.id, raw_material_id=rm_id, batch_id=batch_id,
                qty=qty, pertes_qty=pertes,
            ))
        else:
            remaining = qty
            lots = stock_service.fefo_lots(rm_id)
            if not lots:
                raise ConflictError(
                    f"Aucun lot disponible pour la matiere {rm_id}.",
                    code="INSUFFICIENT_STOCK",
                )
            for batch, available in lots:
                if remaining <= 0:
                    break
                take = min(remaining, Decimal(available))
                if take <= 0:
                    continue
                stock_service._apply_out_guarded(
                    batch.id, take, stock_service.StockMovementType.PRODUCTION_CONSUME,
                    reference=order.reference,
                )
                db.session.add(ProductionConsumption(
                    production_order_id=order.id, raw_material_id=rm_id, batch_id=batch.id,
                    qty=take, pertes_qty=pertes if remaining == qty else Decimal("0"),
                ))
                remaining -= take
            if remaining > 0:
                raise ConflictError(
                    f"Stock insuffisant pour la matiere {rm_id}.",
                    code="INSUFFICIENT_STOCK",
                )
    _recompute(order)
    audit("consume", "production", "ProductionOrder", order.id, new_values={"items": len(items)})
    db.session.commit()
    return order


def produce(order_id, items):
    order = _get_order_or_404(order_id)
    if order.status not in (ProductionOrderStatus.EN_PRODUCTION, ProductionOrderStatus.CONTROLE_QUALITE):
        raise ConflictError(
            "La production n'est possible qu'en production ou controle qualite.",
            code="ORDER_NOT_IN_PRODUCTION",
        )
    for item in items:
        product_id = item["product_id"]
        qty = Decimal(str(item["qty"]))
        if qty <= 0:
            raise ValidationError("La quantite produite doit etre positive.", code="INVALID_OUTPUT_QTY")
        qty_rejetee = Decimal(str(item.get("qty_rejetee") or 0))
        location_id = stock_service._default_location_id()
        batch = stock_service.create_batch(
            product_id=product_id,
            location_id=location_id,
            external_reference=order.reference,
            commit=False,
        )
        batch.production_order_id = order.id
        batch.reference = _next_product_lot_ref(product_id)
        batch.blocked = True
        stock_service._insert_movement(
            batch.id, stock_service.StockMovementDirection.IN,
            stock_service.StockMovementType.PRODUCTION_OUTPUT, qty,
            reference=order.reference,
        )
        db.session.add(ProductionOutput(
            production_order_id=order.id, product_id=product_id, batch_id=batch.id,
            qty=qty, qty_rejetee=qty_rejetee,
        ))
    _recompute(order)
    audit("produce", "production", "ProductionOrder", order.id, new_values={"items": len(items)})
    db.session.commit()
    return order


def add_loss(order_id, data):
    order = _get_order_or_404(order_id)
    if order.status in (ProductionOrderStatus.BROUILLON, ProductionOrderStatus.ANNULE):
        raise ConflictError("Perte impossible a ce stade.", code="ORDER_INVALID_TRANSITION")
    rm_id = data.get("raw_material_id")
    product_id = data.get("product_id")
    if not rm_id and not product_id:
        raise ValidationError("Une perte doit cibler une matiere ou un produit.", code="LOSS_TARGET_REQUIRED")
    qty = Decimal(str(data["qty"]))
    if qty <= 0:
        raise ValidationError("La quantite de perte doit etre positive.", code="INVALID_LOSS_QTY")
    loss = ProductionLoss(
        production_order_id=order.id, raw_material_id=rm_id, product_id=product_id,
        type_perte=data.get("type_perte", "autre"), qty=qty, motif=data.get("motif"),
    )
    db.session.add(loss)
    _recompute(order)
    audit("loss", "production", "ProductionOrder", order.id, new_values={"qty": str(qty)})
    db.session.commit()
    return order


# ---------------------------------------------------------------------------
# Planification & alertes
# ---------------------------------------------------------------------------
_WINDOWS = {
    "today": lambda base: (base, base),
    "tomorrow": lambda base: (base + timedelta(days=1), base + timedelta(days=1)),
    "week": lambda base: (base, base + timedelta(days=7)),
    "month": lambda base: (
        base.replace(day=1),
        (base.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1),
    ),
}


def _window_dates(window):
    base = date.today()
    fn = _WINDOWS.get(window or "today", _WINDOWS["today"])
    return fn(base)


def planning(window="today", work_center_id=None):
    start, end = _window_dates(window)
    query = ProductionOrder.query.filter(
        ProductionOrder.date_planifiee.isnot(None),
        ProductionOrder.date_planifiee >= start,
        ProductionOrder.date_planifiee <= end,
        ProductionOrder.is_active.is_(True),
    )
    if work_center_id is not None:
        query = query.filter(ProductionOrder.work_center_id == work_center_id)
    orders = query.order_by(ProductionOrder.priority, ProductionOrder.date_planifiee).all()
    return [o.to_dict(include_details=True) for o in orders]


def alerts(window="today", work_center_id=None):
        start, end = _window_dates(window)
        query = ProductionOrder.query.filter(
            ProductionOrder.date_planifiee.isnot(None),
            ProductionOrder.date_planifiee >= start,
            ProductionOrder.date_planifiee <= end,
            ProductionOrder.is_active.is_(True),
            ProductionOrder.status.in_([
                ProductionOrderStatus.PLANIFIE, ProductionOrderStatus.VALIDE,
                ProductionOrderStatus.PREPARATION, ProductionOrderStatus.EN_PRODUCTION,
            ]),
        )
        if work_center_id is not None:
            query = query.filter(ProductionOrder.work_center_id == work_center_id)
        orders = query.all()
        result = []
        for order in orders:
            order_alerts = []
            availability = recipe_service.check_availability(
                version_id=order.recipe_version_id, target_qty=order.qty_prevue
            )
            if not availability["ok"]:
                order_alerts.append({"type": "ALERT_MISSING_MATERIAL", "details": availability["items"]})
            if order.work_center_id and order.date_planifiee:
                day_load = db.session.query(
                    db.func.coalesce(db.func.sum(ProductionSchedule.duree_prevue_min), 0)
                ).filter(
                    ProductionSchedule.work_center_id == order.work_center_id,
                    ProductionSchedule.date_planifiee == order.date_planifiee,
                ).scalar() or Decimal("0")
                wc = db.session.get(WorkCenter, order.work_center_id)
                capacity = (wc.capacity_hours_per_day or 8) * 60 if wc else Decimal("480")
                if Decimal(day_load) > capacity:
                    order_alerts.append({"type": "ALERT_CAPACITY_CONFLICT", "day_load_min": float(day_load), "capacity_min": float(capacity)})
            if order.date_planifiee < date.today():
                order_alerts.append({"type": "ALERT_LATE"})
            if order.is_urgent or order.priority <= 2:
                order_alerts.append({"type": "ALERT_URGENT"})
            if order_alerts:
                result.append({"order_id": order.id, "reference": order.reference, "alerts": order_alerts})
        return result


# ---------------------------------------------------------------------------
# Ateliers (WorkCenter)
# ---------------------------------------------------------------------------
def create_work_center(data):
    code = data.get("code")
    if not code:
        raise ValidationError("Code atelier requis.", code="INVALID_WORKCENTER_CODE")
    if WorkCenter.query.filter_by(code=code).first():
        raise ConflictError("Code atelier deja utilise.", code="DUPLICATE_WORKCENTER")
    wc = WorkCenter(
        code=code, label=data["label"],
        description=data.get("description"),
        capacity_hours_per_day=Decimal(str(data.get("capacity_hours_per_day", 8))),
        status=WorkCenterStatus(data.get("status", "actif")),
    )
    db.session.add(wc)
    audit("create", "production", "WorkCenter", wc.id, new_values={"code": wc.code})
    db.session.commit()
    return wc


def list_work_centers():
    return [wc.to_dict() for wc in WorkCenter.query.filter_by(is_active=True).all()]


def get_work_center(wc_id):
    wc = db.session.get(WorkCenter, wc_id)
    if not wc:
        raise NotFoundError("Atelier introuvable.", code="WORKCENTER_NOT_FOUND")
    return wc


def update_work_center(wc_id, data):
    wc = get_work_center(wc_id)
    if "label" in data and data["label"] is not None:
        wc.label = data["label"]
    if "description" in data:
        wc.description = data["description"]
    if data.get("capacity_hours_per_day") is not None:
        wc.capacity_hours_per_day = Decimal(str(data["capacity_hours_per_day"]))
    if data.get("status") is not None:
        wc.status = WorkCenterStatus(data["status"])
    audit("update", "production", "WorkCenter", wc.id, new_values={"code": wc.code})
    db.session.commit()
    return wc
