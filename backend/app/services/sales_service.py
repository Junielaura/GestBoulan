from datetime import datetime, timezone

from app.errors.exceptions import (
    ConflictError, NotFoundError, ValidationError,
)
from app.extensions import db
from app.models.sales import (
    Customer, SalesOrder, SalesOrderItem, Delivery, DeliveryItem,
    CustomerType, CustomerStatus, SalesOrderStatus, DeliveryStatus, DeliveryItemCondition,
)
from app.models.reference import Product, Unit
from app.services import reference_service, stock_service
from app.utils.audit import audit


# -- Customer Service --
def list_customers(page=1, limit=20, search=None, status=None):
    q = Customer.query.filter(Customer.is_active == True)
    if search:
        q = q.filter(
            (Customer.name.ilike(f"%{search}%"))
            | (Customer.code.ilike(f"%{search}%"))
        )
    if status:
        try:
            status_enum = CustomerStatus(status)
        except ValueError:
            raise ValidationError("Statut invalide.", code="INVALID_STATUS")
        q = q.filter(Customer.status == status_enum)
    total = q.count()
    items = (
        q.order_by(Customer.created_at.desc())
        .limit(limit).offset((page - 1) * limit).all()
    )
    return {"items": [c.to_dict() for c in items], "total": total, "page": page, "limit": limit}


def get_customer(customer_id):
    c = db.session.get(Customer, customer_id)
    if not c:
        raise NotFoundError("Client introuvable.", code="CUSTOMER_NOT_FOUND")
    return c


def create_customer(data):
    code = data.get("code", "").strip()
    if not code:
        raise ValidationError("Le code client est requis.", code="VALIDATION_ERROR")
    if Customer.query.filter_by(code=code).first():
        raise ConflictError("Un client avec ce code existe deja.", code="CUSTOMER_CONFLICT")
    try:
        customer_type_enum = CustomerType(data.get("customer_type", "particulier"))
    except ValueError:
        raise ValidationError("Type de client invalide.", code="INVALID_CUSTOMER_TYPE")
    try:
        status_enum = CustomerStatus(data.get("status", "actif"))
    except ValueError:
        raise ValidationError("Statut client invalide.", code="INVALID_STATUS")
    customer = Customer(
        code=code,
        name=data["name"],
        customer_type=customer_type_enum,
        phone=data.get("phone"),
        email=data.get("email"),
        address=data.get("address"),
        city=data.get("city"),
        payment_terms=data.get("payment_terms", "30 jours"),
        credit_limit=data.get("credit_limit", 0),
        status=status_enum,
    )
    db.session.add(customer)
    db.session.flush()
    audit("create", "customers", "Customer", customer.id, new_values={
        "code": customer.code, "name": customer.name,
    })
    db.session.commit()
    return customer


def update_customer(customer_id, data):
    customer = get_customer(customer_id)
    if "version" in data:
        incoming_version = data.get("version")
        if incoming_version is not None and int(incoming_version) != (customer.version or 1):
            raise ConflictError(
                "Cette fiche a été modifiée par un autre utilisateur. Rechargez et réessayez.",
                code="STALE_VERSION",
            )
    if "customer_type" in data:
        try:
            customer.customer_type = CustomerType(data["customer_type"])
        except ValueError:
            raise ValidationError("Type de client invalide.", code="INVALID_CUSTOMER_TYPE")
    if "status" in data:
        try:
            customer.status = CustomerStatus(data["status"])
        except ValueError:
            raise ValidationError("Statut client invalide.", code="INVALID_STATUS")
    for field in ("name", "phone", "email", "address", "city",
                   "payment_terms", "credit_limit"):
        if field in data:
            setattr(customer, field, data[field])
    customer.bump_version()
    db.session.add(customer)
    audit("update", "customers", "Customer", customer.id,
          old_values={"name": data.get("name")}, new_values={"name": customer.name})
    db.session.commit()
    return customer


def soft_delete_customer(customer_id):
    customer = get_customer(customer_id)
    customer.soft_delete()
    db.session.add(customer)
    audit("delete", "customers", "Customer", customer.id,
          new_values={"is_active": False})
    db.session.commit()
    return customer


def reactivate_customer(customer_id):
    customer = get_customer(customer_id)
    customer.reactivate()
    customer.status = CustomerStatus.ACTIF
    db.session.add(customer)
    audit("reactivate", "customers", "Customer", customer.id,
          new_values={"is_active": True, "status": "actif"})
    db.session.commit()
    return customer


# -- Sales Order Service --
def list_sales_orders(page=1, limit=20, search=None, status=None, customer_id=None):
    q = SalesOrder.query.filter(SalesOrder.is_active == True)
    if search:
        q = q.filter(SalesOrder.reference.ilike(f"%{search}%"))
    if status:
        try:
            status_enum = SalesOrderStatus(status)
        except ValueError:
            raise ValidationError("Statut invalide.", code="INVALID_STATUS")
        q = q.filter(SalesOrder.status == status_enum)
    if customer_id:
        q = q.filter(SalesOrder.customer_id == customer_id)
    total = q.count()
    items = [
        o.to_dict() for o in
        q.order_by(SalesOrder.created_at.desc())
        .limit(limit).offset((page - 1) * limit).all()
    ]
    return {"items": items, "total": total, "page": page, "limit": limit}


def get_sales_order(order_id):
    o = db.session.get(SalesOrder, order_id)
    if not o:
        raise NotFoundError("Commande client introuvable.", code="SALES_ORDER_NOT_FOUND")
    return o


def create_sales_order(data):
    customer_id = data.get("customer_id")
    customer = db.session.get(Customer, customer_id)
    if not customer:
        raise NotFoundError("Client introuvable.", code="CUSTOMER_NOT_FOUND")

    reference = data.get("reference")
    if not reference:
        reference = reference_service.generate_reference("SO")

    try:
        status_enum = SalesOrderStatus(data.get("status", "draft"))
    except ValueError:
        status_enum = SalesOrderStatus.DRAFT

    so = SalesOrder(
        reference=reference,
        customer_id=customer_id,
        status=status_enum,
        notes=data.get("notes"),
    )

    db.session.add(so)
    db.session.flush()
    audit("create", "sales-orders", "SalesOrder", so.id, new_values={
        "reference": so.reference, "status": so.status.value,
    })

    items_data = data.get("items") or []
    for item_data in items_data:
        product_id = item_data.get("product_id")
        product = db.session.get(Product, product_id)
        if not product:
            raise NotFoundError(f"Produit {product_id} introuvable.", code="PRODUCT_NOT_FOUND")
        if not product.is_finished:
            raise ValidationError("Seules les produits finis peuvent être vendus.", code="PRODUCT_NOT_FINISHED")

        quantity = item_data.get("quantity", 0)
        unit_price = item_data.get("unit_price", 0)
        discount_percent = item_data.get("discount_percent", 0)

        item = SalesOrderItem(
            sales_order_id=so.id,
            product_id=product_id,
            quantity=quantity,
            unit_price=unit_price,
            discount_percent=discount_percent,
        )
        db.session.add(item)

    db.session.commit()
    return so


def update_sales_order(order_id, data):
    so = get_sales_order(order_id)
    if so.status != SalesOrderStatus.DRAFT:
        raise ConflictError(
            "Commande modifiable uniquement à l'état brouillon.",
            code="ORDER_NOT_EDITABLE",
        )
    if "status" in data:
        raise ValidationError(
            "Le statut d'une commande se modifie via ses transitions dédiées.",
            code="STATUS_NOT_DIRECTLY_SETTABLE",
        )
    for field in ("notes",):
        if field in data:
            setattr(so, field, data[field])
    db.session.add(so)
    audit("update", "sales-orders", "SalesOrder", so.id, new_values=data)
    db.session.commit()
    return so


def validate_sales_order(order_id):
    so = get_sales_order(order_id)
    if so.status != SalesOrderStatus.DRAFT:
        raise ValidationError("Seule une commande en brouillon peut etre validee.", code="ORDER_NOT_DRAFT")
    so.status = SalesOrderStatus.VALIDATED
    db.session.add(so)
    audit("status_change", "sales-orders", "SalesOrder", so.id,
          old_values={"status": "draft"}, new_values={"status": "validee"})
    db.session.commit()
    return so


def reserve_sales_order(order_id):
    so = get_sales_order(order_id)
    if so.status != SalesOrderStatus.VALIDATED:
        raise ValidationError("Seule une commande validee peut etre reservee.", code="ORDER_NOT_VALIDATED")
    old_status = so.status.value
    stock_service.reserve_product_for_order(so)
    so.status = SalesOrderStatus.RESERVED
    db.session.add(so)
    audit("status_change", "sales-orders", "SalesOrder", so.id,
          old_values={"status": old_status}, new_values={"status": "reservee"})
    db.session.commit()
    return so


def prepare_sales_order(order_id):
    so = get_sales_order(order_id)
    if so.status != SalesOrderStatus.RESERVED:
        raise ValidationError("Seule une commande reservee peut etre prepaaree.", code="ORDER_NOT_RESERVED")
    old_status = so.status.value
    so.status = SalesOrderStatus.PREPARING
    db.session.add(so)
    audit("status_change", "sales-orders", "SalesOrder", so.id,
          old_values={"status": old_status}, new_values={"status": "en_preparation"})
    db.session.commit()
    return so


def mark_ready_sales_order(order_id):
    so = get_sales_order(order_id)
    if so.status != SalesOrderStatus.PREPARING:
        raise ValidationError("Seule une commande en preparation peut etre marquee ready.", code="ORDER_NOT_PREPARING")
    old_status = so.status.value
    so.status = SalesOrderStatus.READY
    db.session.add(so)
    audit("status_change", "sales-orders", "SalesOrder", so.id,
          old_values={"status": old_status}, new_values={"status": "prete"})
    db.session.commit()
    return so


def ship_sales_order(order_id):
    so = get_sales_order(order_id)
    if so.status != SalesOrderStatus.READY:
        raise ValidationError("Seule une commande ready peut etre expediee.", code="ORDER_NOT_READY")
    old_status = so.status.value
    so.status = SalesOrderStatus.SHIPPED
    db.session.add(so)
    audit("status_change", "sales-orders", "SalesOrder", so.id,
          old_values={"status": old_status}, new_values={"status": "expediee"})
    db.session.commit()
    return so


def cancel_sales_order(order_id):
    so = get_sales_order(order_id)
    if so.status in (SalesOrderStatus.SHIPPED, SalesOrderStatus.DELIVERED):
        raise ValidationError("Impossible d'annuler une commande deja expediee ou livree.", code="ORDER_ALREADY_SHIPPED")
    old_status = so.status.value
    if so.status in (SalesOrderStatus.RESERVED, SalesOrderStatus.PREPARING, SalesOrderStatus.READY):
        stock_service.release_reservation_for_order(so)
    so.status = SalesOrderStatus.CANCELLED
    db.session.add(so)
    audit("status_change", "sales-orders", "SalesOrder", so.id,
          old_values={"status": old_status}, new_values={"status": "annulee"})
    db.session.commit()
    return so


# -- Delivery Service --
def list_deliveries(page=1, limit=20, search=None, status=None, customer_id=None):
    q = Delivery.query.filter(Delivery.is_active == True)
    if search:
        q = q.filter(
            (Delivery.reference.ilike(f"%{search}%"))
            | (Delivery.address.ilike(f"%{search}%"))
        )
    if status:
        try:
            status_enum = DeliveryStatus(status)
        except ValueError:
            raise ValidationError("Statut invalide.", code="INVALID_STATUS")
        q = q.filter(Delivery.status == status_enum)
    if customer_id:
        q = q.filter(Delivery.customer_id == customer_id)
    total = q.count()
    items = [
        d.to_dict() for d in
        q.order_by(Delivery.created_at.desc())
        .limit(limit).offset((page - 1) * limit).all()
    ]
    return {"items": items, "total": total, "page": page, "limit": limit}


def get_delivery(delivery_id):
    d = db.session.get(Delivery, delivery_id)
    if not d:
        raise NotFoundError("Livraison introuvable.", code="DELIVERY_NOT_FOUND")
    return d


def list_order_deliveries(order_id):
    get_sales_order(order_id)
    items = [
        d.to_dict() for d in
        Delivery.query.filter(Delivery.sales_order_id == order_id)
        .order_by(Delivery.created_at.desc())
        .all()
    ]
    return {"items": items, "total": len(items), "page": 1, "limit": len(items)}


def create_delivery(data):
    customer_id = data.get("customer_id")
    customer = db.session.get(Customer, customer_id)
    if not customer:
        raise NotFoundError("Client introuvable.", code="CUSTOMER_NOT_FOUND")

    sales_order_id = data.get("sales_order_id")
    if sales_order_id:
        so = db.session.get(SalesOrder, sales_order_id)
        if not so:
            raise NotFoundError("Commande client introuvable.", code="SALES_ORDER_NOT_FOUND")
        if so.status != SalesOrderStatus.SHIPPED:
            raise ValidationError("La commande doit etre en statut SHIPPED.", code="ORDER_NOT_SHIPPED")

    reference = data.get("reference")
    if not reference:
        reference = reference_service.generate_reference("LIV")

    try:
        status_enum = DeliveryStatus(data.get("status", "scheduled"))
    except ValueError:
        status_enum = DeliveryStatus.SCHEDULED

    d = Delivery(
        reference=reference,
        customer_id=customer_id,
        sales_order_id=sales_order_id if sales_order_id else None,
        status=status_enum,
        driver_name=data.get("driver_name"),
        vehicle_id=data.get("vehicle_id"),
        delivery_date=data.get("delivery_date"),
        address=data.get("address"),
        notes=data.get("notes"),
    )

    db.session.add(d)
    db.session.flush()
    audit("create", "deliveries", "Delivery", d.id, new_values={
        "reference": d.reference, "status": d.status.value,
    })

    items_data = data.get("items") or []
    for item_data in items_data:
        so_item_id = item_data.get("sales_order_item_id")
        if not so_item_id:
            raise ValidationError("L'identifiant de la ligne de commande est requis.", code="VALIDATION_ERROR")

        quantity = item_data.get("quantity", 0)
        quantity_delivered = item_data.get("quantity_delivered", 0)
        lot_reference = item_data.get("lot_reference")
        try:
            condition_enum = DeliveryItemCondition(item_data.get("condition", "ok"))
        except ValueError:
            raise ValidationError("Condition de livraison invalide.", code="INVALID_DELIVERY_CONDITION")

        item = DeliveryItem(
            delivery_id=d.id,
            sales_order_item_id=so_item_id,
            quantity=quantity,
            quantity_delivered=quantity_delivered,
            lot_reference=lot_reference,
            condition=condition_enum,
        )
        db.session.add(item)

    db.session.commit()
    return d


def update_delivery(delivery_id, data):
    d = get_delivery(delivery_id)
    if d.status != DeliveryStatus.SCHEDULED:
        raise ConflictError(
            "Livraison modifiable uniquement à l'état programmé.",
            code="DELIVERY_NOT_EDITABLE",
        )
    if "status" in data:
        raise ValidationError(
            "Le statut d'une livraison se modifie via ses transitions dédiées.",
            code="STATUS_NOT_DIRECTLY_SETTABLE",
        )
    for field in ("driver_name", "vehicle_id", "delivery_date", "address", "notes"):
        if field in data:
            setattr(d, field, data[field])
    db.session.add(d)
    audit("update", "deliveries", "Delivery", d.id, new_values=data)
    db.session.commit()
    return d


def prepare_delivery(delivery_id):
    d = get_delivery(delivery_id)
    if d.status != DeliveryStatus.SCHEDULED:
        raise ValidationError("Seule une livraison programmee peut etreprete.", code="DELIVERY_NOT_SCHEDULED")
    old_status = d.status.value
    d.status = DeliveryStatus.IN_PROGRESS
    db.session.add(d)
    audit("status_change", "deliveries", "Delivery", d.id,
          old_values={"status": old_status}, new_values={"status": "en_cours"})
    db.session.commit()
    return d


def _find_invoice_for_delivery(delivery_id):
    """Cherche une facture déjà générée pour cette livraison.

    Note : le modèle ``Invoice`` ne possède pas de champ de liaison dédié vers
    la livraison/commande. Le lien est donc tracé via l'AuditLog (action
    ``create_from_delivery``) afin de garantir l'idempotence de ``ship_delivery``.
    """
    from app.models.audit import AuditLog
    from app.models.billing import Invoice
    log = (
        AuditLog.query
        .filter(AuditLog.action == "create_from_delivery")
        .filter(AuditLog.entity == "Invoice")
        .filter(AuditLog.new_values["delivery_id"].astext == str(delivery_id))
        .order_by(AuditLog.id.desc())
        .first()
    )
    if log and log.new_values and log.new_values.get("invoice_id"):
        return db.session.get(Invoice, int(log.new_values["invoice_id"]))
    return None


def ship_delivery(delivery_id):
    d = get_delivery(delivery_id)
    if d.status != DeliveryStatus.IN_PROGRESS:
        raise ValidationError("Seule une livraison en cours peut etre expediee.", code="DELIVERY_NOT_IN_PROGRESS")
    old_status = d.status.value
    stock_service.ship_product_for_delivery(d)
    d.status = DeliveryStatus.COMPLETED
    db.session.add(d)
    audit("status_change", "deliveries", "Delivery", d.id,
          old_values={"status": old_status}, new_values={"status": "livree"})
    db.session.flush()

    # M6 : génération automatique de la facture brouillon à la livraison.
    # Idempotence : si une facture a déjà été générée pour cette livraison
    # (livraison ne pouvant être expédiée qu'une seule fois + trace d'audit),
    # on ne la recrée pas.
    existing = _find_invoice_for_delivery(d.id)
    if existing is None:
        from app.services.billing_service import (
            create_invoice_from_delivery, create_invoice_from_order,
        )
        if d.items:
            invoice = create_invoice_from_delivery(d.id)
        elif d.sales_order_id:
            invoice = create_invoice_from_order(d.sales_order_id)
        else:
            invoice = None
        if invoice is not None:
            audit("create_from_delivery", "invoices", "Invoice", invoice.id,
                  new_values={"delivery_id": d.id, "invoice_id": invoice.id,
                              "sales_order_id": d.sales_order_id, "status": "brouillon"})
    db.session.commit()
    return d


def cancel_delivery(delivery_id):
    d = get_delivery(delivery_id)
    if d.status in (DeliveryStatus.COMPLETED, DeliveryStatus.CANCELLED):
        raise ConflictError(
            "Une livraison terminée ou annulée ne peut pas être annulée.",
            code="DELIVERY_NOT_CANCELLABLE",
        )
    old_status = d.status.value
    d.status = DeliveryStatus.CANCELLED
    db.session.add(d)
    audit("status_change", "deliveries", "Delivery", d.id,
          old_values={"status": old_status}, new_values={"status": "annulee"})
    db.session.commit()
    return d