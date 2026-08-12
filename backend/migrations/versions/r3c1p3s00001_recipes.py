"""recipes: en-tête, versions immuables, ingrédients

Revision ID: r3c1p3s00001
Revises: f9e8d7c6b5a4
Create Date: 2026-08-13 09:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "r3c1p3s00001"
down_revision = "f9e8d7c6b5a4"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "recipes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(30), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(160), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "code", name="uq_recipe_product_code"),
    )
    op.create_index(op.f("ix_recipes_code"), "recipes", ["code"], unique=True)
    op.create_index(op.f("ix_recipes_product_id"), "recipes", ["product_id"], unique=False)

    op.create_table(
        "recipe_versions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("recipe_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("yield_qty", sa.Numeric(14, 2), nullable=False),
        sa.Column("prep_minutes", sa.Integer(), nullable=True),
        sa.Column("cook_minutes", sa.Integer(), nullable=True),
        sa.Column("temperature_c", sa.Numeric(6, 2), nullable=True),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["recipe_id"], ["recipes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("recipe_id", "version", name="uq_recipe_version"),
        sa.CheckConstraint("yield_qty > 0", name="ck_recipe_version_yield_positive"),
    )
    op.create_index(op.f("ix_recipe_versions_recipe_id"), "recipe_versions", ["recipe_id"], unique=False)

    op.create_table(
        "recipe_ingredients",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("version_id", sa.Integer(), nullable=False),
        sa.Column("raw_material_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 3), nullable=False),
        sa.Column("loss_pct", sa.Numeric(6, 2), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["raw_material_id"], ["raw_materials.id"]),
        sa.ForeignKeyConstraint(["version_id"], ["recipe_versions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version_id", "raw_material_id", name="uq_recipe_version_ingredient"),
        sa.CheckConstraint("quantity > 0", name="ck_recipe_ingredient_qty_positive"),
        sa.CheckConstraint("loss_pct >= 0", name="ck_recipe_ingredient_loss_nonneg"),
    )
    op.create_index(op.f("ix_recipe_ingredients_version_id"), "recipe_ingredients", ["version_id"], unique=False)
    op.create_index(op.f("ix_recipe_ingredients_raw_material_id"), "recipe_ingredients", ["raw_material_id"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_recipe_ingredients_raw_material_id"), table_name="recipe_ingredients")
    op.drop_index(op.f("ix_recipe_ingredients_version_id"), table_name="recipe_ingredients")
    op.drop_table("recipe_ingredients")
    op.drop_index(op.f("ix_recipe_versions_recipe_id"), table_name="recipe_versions")
    op.drop_table("recipe_versions")
    op.drop_index(op.f("ix_recipes_product_id"), table_name="recipes")
    op.drop_index(op.f("ix_recipes_code"), table_name="recipes")
    op.drop_table("recipes")
