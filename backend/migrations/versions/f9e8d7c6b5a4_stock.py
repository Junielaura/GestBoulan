"""stock: emplacements, lots, mouvements, ajustements, inventaires"""

from alembic import op
import sqlalchemy as sa

revision = "f9e8d7c6b5a4"
down_revision = "c5a7b8e9_user_suppliers_achats"
branch_labels = None
depends_on = None


def upgrade():
    # Stock locations
    op.create_table("stock_locations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(30), nullable=False),
        sa.Column("label", sa.String(120), nullable=False),
        sa.Column("site", sa.String(120), nullable=False),
        sa.Column("warehouse", sa.String(120), nullable=True),
        sa.Column("zone", sa.String(80), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("deactivated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stock_locations_code"), "stock_locations", ["code"], unique=True)

    # Stock batches
    op.create_table("stock_batches",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reference", sa.String(40), nullable=False),
        sa.Column("material_id", sa.Integer(), nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expiry_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("supplier_id", sa.Integer(), nullable=True),
        sa.Column("external_reference", sa.String(80), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("blocked", sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(["location_id"], ["stock_locations.id"]),
        sa.ForeignKeyConstraint(["material_id"], ["raw_materials.id"]),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("material_id", "external_reference", name="uq_batch_material_external"),
    )
    op.create_index(op.f("ix_stock_batches_reference"), "stock_batches", ["reference"], unique=True)
    op.create_index(op.f("ix_stock_batches_material_id"), "stock_batches", ["material_id"], unique=False)
    op.create_index(op.f("ix_stock_batches_location_id"), "stock_batches", ["location_id"], unique=False)

    # Stock movements
    op.create_table("stock_movements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("direction", sa.Enum("in", "out", name="stockmovementdirection"), nullable=False),
        sa.Column("movement_type", sa.Enum("receipt", "adjustment", "inventory", "production_consume", "production_output", "sale", "reservation", name="stockmovementtype"), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 2), nullable=False),
        sa.Column("unit_cost", sa.Numeric(14, 2), nullable=True),
        sa.Column("reference", sa.String(80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("notes", sa.String(255), nullable=True),
        sa.CheckConstraint("quantity > 0", name="ck_movement_quantity_positive"),
        sa.CheckConstraint("unit_cost IS NULL OR unit_cost >= 0", name="ck_movement_unit_cost"),
        sa.ForeignKeyConstraint(["batch_id"], ["stock_batches.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stock_movements_batch_id"), "stock_movements", ["batch_id"], unique=False)
    op.create_index(op.f("ix_stock_movements_created_at"), "stock_movements", ["created_at"], unique=False)

    # Stock adjustments
    op.create_table("stock_adjustments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reference", sa.String(40), nullable=False),
        sa.Column("reason", sa.String(255), nullable=False),
        sa.Column("status", sa.Enum("draft", "validated", "cancelled", name="adjustmentstatus"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("validated_by", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stock_adjustments_reference"), "stock_adjustments", ["reference"], unique=True)

    # Stock adjustment lines
    op.create_table("stock_adjustment_lines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("adjustment_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("direction", sa.Enum("in", "out", name="stockmovementdirection"), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 2), nullable=False),
        sa.Column("unit_cost", sa.Numeric(14, 2), nullable=True),
        sa.ForeignKeyConstraint(["adjustment_id"], ["stock_adjustments.id"]),
        sa.ForeignKeyConstraint(["batch_id"], ["stock_batches.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stock_adjustment_lines_adjustment_id"), "stock_adjustment_lines", ["adjustment_id"], unique=False)
    op.create_index(op.f("ix_stock_adjustment_lines_batch_id"), "stock_adjustment_lines", ["batch_id"], unique=False)

    # Stock inventories
    op.create_table("stock_inventories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reference", sa.String(40), nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.Enum("draft", "complete", "validated", name="inventorystatus"), nullable=False),
        sa.Column("counted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("validated_by", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["location_id"], ["stock_locations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stock_inventories_reference"), "stock_inventories", ["reference"], unique=True)
    op.create_index(op.f("ix_stock_inventories_location_id"), "stock_inventories", ["location_id"], unique=False)

    # Stock inventory lines
    op.create_table("stock_inventory_lines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("inventory_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("book_quantity", sa.Numeric(14, 2), nullable=False),
        sa.Column("counted_quantity", sa.Numeric(14, 2), nullable=True),
        sa.ForeignKeyConstraint(["batch_id"], ["stock_batches.id"]),
        sa.ForeignKeyConstraint(["inventory_id"], ["stock_inventories.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stock_inventory_lines_inventory_id"), "stock_inventory_lines", ["inventory_id"], unique=False)
    op.create_index(op.f("ix_stock_inventory_lines_batch_id"), "stock_inventory_lines", ["batch_id"], unique=False)


def downgrade():
    op.drop_table("stock_inventory_lines")
    op.drop_table("stock_inventories")
    op.drop_table("stock_adjustment_lines")
    op.drop_table("stock_adjustments")
    op.drop_table("stock_movements")
    op.drop_table("stock_batches")
    op.drop_table("stock_locations")

    op.execute("DROP TYPE IF EXISTS stockmovementdirection")
    op.execute("DROP TYPE IF EXISTS stockmovementtype")
    op.execute("DROP TYPE IF EXISTS adjustmentstatus")
    op.execute("DROP TYPE IF EXISTS inventorystatus")