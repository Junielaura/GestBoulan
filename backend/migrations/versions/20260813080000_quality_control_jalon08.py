"""quality control models (jalon 08 controle qualite)

- quality_criteria : critères paramétrables (code unique, catégorie, type)
- quality_controls : contrôle lot / OF (XOR batch_id / order_id)
- quality_results  : résultats par critère (UNIQUE control_id, criterion_id)

Revision ID: 20260813080000
Revises: a7f3c9d2e1b4
Create Date: 2026-08-13 08:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "20260813080000"
down_revision = "a7f3c9d2e1b4"
branch_labels = None
depends_on = None


# Enum types partagés entre plusieurs tables : instances uniques réutilisées.
_quality_target_type = sa.Enum(
    "BATCH", "ORDER", name="qualitytargettype",
)
_quality_result_status = sa.Enum(
    "CONFORME", "NON_CONFORME", "PARTIELLEMENT_CONFORME",
    name="qualityresultstatus",
)


def upgrade():
    op.create_table(
        "quality_criteria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("label", sa.String(120), nullable=False),
        sa.Column("target_type", _quality_target_type, nullable=False),
        sa.Column("category", sa.Enum(
            "APPEARANCE", "PHYSICAL", "COMPLIANCE",
            name="qualitycriterioncategory",
        ), nullable=False),
        sa.Column("criterion_type", sa.Enum(
            "NUMERIC", "CHOICE", "BOOLEAN", name="qualitycriteriontype",
        ), nullable=False),
        sa.Column("value_min", sa.Numeric(14, 3), nullable=True),
        sa.Column("value_max", sa.Numeric(14, 3), nullable=True),
        sa.Column("unit", sa.String(20), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_quality_criteria_code"),
        sa.Index("ix_quality_criteria_code", "code"),
    )

    op.create_table(
        "quality_controls",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reference", sa.String(40), nullable=False),
        sa.Column("target_type", _quality_target_type, nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=True),
        sa.Column("order_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.Enum("DRAFT", "FINALISED", name="qualitycontrolstatus"),
                  nullable=False, server_default="DRAFT"),
        sa.Column("criterion_ids", sa.JSON(), nullable=False),
        sa.Column("overall_status", _quality_result_status, nullable=True),
        sa.Column("release_reason", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reference", name="uq_quality_controls_reference"),
        sa.CheckConstraint(
            "(batch_id IS NOT NULL)::int + (order_id IS NOT NULL)::int = 1",
            name="ck_control_target_xor",
        ),
        sa.Index("ix_quality_controls_batch_id", "batch_id"),
        sa.Index("ix_quality_controls_order_id", "order_id"),
    )
    op.create_index("ix_quality_controls_reference", "quality_controls", ["reference"], unique=False)
    op.create_foreign_key(
        "fk_quality_controls_batch_id", "quality_controls", "stock_batches",
        ["batch_id"], ["id"],
    )
    op.create_foreign_key(
        "fk_quality_controls_order_id", "quality_controls", "production_orders",
        ["order_id"], ["id"],
    )

    op.create_table(
        "quality_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("control_id", sa.Integer(), nullable=False),
        sa.Column("criterion_id", sa.Integer(), nullable=False),
        sa.Column("result", _quality_result_status, nullable=False),
        sa.Column("value", sa.String(80), nullable=True),
        sa.Column("notes", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("control_id", "criterion_id", name="uq_control_criterion"),
        sa.Index("ix_quality_results_control_id", "control_id"),
        sa.Index("ix_quality_results_criterion_id", "criterion_id"),
    )
    op.create_foreign_key(
        "fk_quality_results_control_id", "quality_results", "quality_controls",
        ["control_id"], ["id"], ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_quality_results_criterion_id", "quality_results", "quality_criteria",
        ["criterion_id"], ["id"],
    )


def downgrade():
    op.drop_table("quality_results")
    op.drop_table("quality_controls")
    op.drop_table("quality_criteria")
    op.execute("DROP TYPE IF EXISTS qualityresultstatus")
    op.execute("DROP TYPE IF EXISTS qualitycontrolstatus")
    op.execute("DROP TYPE IF EXISTS qualitytargettype")
    op.execute("DROP TYPE IF EXISTS qualitycriterioncategory")
    op.execute("DROP TYPE IF EXISTS qualitycriteriontype")
