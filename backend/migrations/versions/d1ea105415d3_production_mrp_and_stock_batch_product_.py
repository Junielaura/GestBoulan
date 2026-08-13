"""production mrp and stock batch product lots

Revision ID: d1ea105415d3
Revises: r3c1p3s00001
Create Date: 2026-08-12 17:00:07.888214

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'd1ea105415d3'
down_revision = 'r3c1p3s00001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('work_centers',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.String(length=30), nullable=False),
    sa.Column('label', sa.String(length=160), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('capacity_hours_per_day', sa.Numeric(precision=6, scale=2), nullable=False),
    sa.Column('status', sa.Enum('ACTIF', 'INACTIF', 'MAINTENANCE', name='workcenterstatus'), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('deactivated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('work_centers', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_work_centers_code'), ['code'], unique=True)

    op.create_table('production_orders',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('reference', sa.String(length=40), nullable=False),
    sa.Column('product_id', sa.Integer(), nullable=False),
    sa.Column('recipe_version_id', sa.Integer(), nullable=False),
    sa.Column('work_center_id', sa.Integer(), nullable=True),
    sa.Column('qty_prevue', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('qty_produite', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('qty_rejetee', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('pertes_qty', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('rendement', sa.Numeric(precision=8, scale=2), nullable=True),
    sa.Column('temps_prevu_min', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('temps_reel_min', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('operateurs', sa.Integer(), nullable=False),
    sa.Column('status', sa.Enum('BROUILLON', 'PLANIFIE', 'VALIDE', 'PREPARATION', 'EN_PRODUCTION', 'CONTROLE_QUALITE', 'TERMINE', 'LIBERE', 'ANNULE', name='productionorderstatus'), nullable=False),
    sa.Column('priority', sa.Integer(), nullable=False),
    sa.Column('is_urgent', sa.Boolean(), nullable=False),
    sa.Column('date_planifiee', sa.Date(), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('released_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('deactivated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('operateurs >= 0', name='ck_po_operateurs_nonneg'),
    sa.CheckConstraint('pertes_qty >= 0', name='ck_po_pertes_nonneg'),
    sa.CheckConstraint('qty_prevue > 0', name='ck_po_qty_prevue_positive'),
    sa.CheckConstraint('qty_produite >= 0', name='ck_po_qty_produite_nonneg'),
    sa.CheckConstraint('qty_rejetee >= 0', name='ck_po_qty_rejetee_nonneg'),
    sa.CheckConstraint('rendement IS NULL OR rendement > 0', name='ck_po_rendement_positive'),
    sa.CheckConstraint('temps_prevu_min >= 0', name='ck_po_temps_prevu_nonneg'),
    sa.CheckConstraint('temps_reel_min >= 0', name='ck_po_temps_reel_nonneg'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
    sa.ForeignKeyConstraint(['recipe_version_id'], ['recipe_versions.id'], ),
    sa.ForeignKeyConstraint(['work_center_id'], ['work_centers.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('production_orders', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_production_orders_product_id'), ['product_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_orders_recipe_version_id'), ['recipe_version_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_orders_reference'), ['reference'], unique=True)
        batch_op.create_index(batch_op.f('ix_production_orders_work_center_id'), ['work_center_id'], unique=False)

    op.create_table('production_consumptions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('production_order_id', sa.Integer(), nullable=False),
    sa.Column('raw_material_id', sa.Integer(), nullable=False),
    sa.Column('batch_id', sa.Integer(), nullable=True),
    sa.Column('qty', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('pertes_qty', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('deactivated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('pertes_qty >= 0', name='ck_cons_pertes_nonneg'),
    sa.CheckConstraint('qty > 0', name='ck_cons_qty_positive'),
    sa.ForeignKeyConstraint(['batch_id'], ['stock_batches.id'], ),
    sa.ForeignKeyConstraint(['production_order_id'], ['production_orders.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['raw_material_id'], ['raw_materials.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('production_consumptions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_production_consumptions_batch_id'), ['batch_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_consumptions_production_order_id'), ['production_order_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_consumptions_raw_material_id'), ['raw_material_id'], unique=False)

    op.create_table('production_losses',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('production_order_id', sa.Integer(), nullable=False),
    sa.Column('raw_material_id', sa.Integer(), nullable=True),
    sa.Column('product_id', sa.Integer(), nullable=True),
    sa.Column('type_perte', sa.String(length=40), nullable=False),
    sa.Column('qty', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('motif', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('deactivated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('qty > 0', name='ck_loss_qty_positive'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
    sa.ForeignKeyConstraint(['production_order_id'], ['production_orders.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['raw_material_id'], ['raw_materials.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('production_losses', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_production_losses_product_id'), ['product_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_losses_production_order_id'), ['production_order_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_losses_raw_material_id'), ['raw_material_id'], unique=False)

    op.create_table('production_order_items',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('production_order_id', sa.Integer(), nullable=False),
    sa.Column('product_id', sa.Integer(), nullable=False),
    sa.Column('qty_prevue', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('qty_produite', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('qty_rejetee', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('deactivated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
    sa.ForeignKeyConstraint(['production_order_id'], ['production_orders.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('production_order_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_production_order_items_product_id'), ['product_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_order_items_production_order_id'), ['production_order_id'], unique=False)

    op.create_table('production_outputs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('production_order_id', sa.Integer(), nullable=False),
    sa.Column('product_id', sa.Integer(), nullable=False),
    sa.Column('batch_id', sa.Integer(), nullable=True),
    sa.Column('qty', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('qty_rejetee', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('deactivated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('qty > 0', name='ck_out_qty_positive'),
    sa.CheckConstraint('qty_rejetee >= 0', name='ck_out_qty_rejetee_nonneg'),
    sa.ForeignKeyConstraint(['batch_id'], ['stock_batches.id'], ),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
    sa.ForeignKeyConstraint(['production_order_id'], ['production_orders.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('production_outputs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_production_outputs_batch_id'), ['batch_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_outputs_product_id'), ['product_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_outputs_production_order_id'), ['production_order_id'], unique=False)

    op.create_table('production_schedules',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('production_order_id', sa.Integer(), nullable=False),
    sa.Column('work_center_id', sa.Integer(), nullable=False),
    sa.Column('date_planifiee', sa.Date(), nullable=False),
    sa.Column('priority', sa.Integer(), nullable=False),
    sa.Column('status', sa.Enum('PLANIFIE', 'EN_COURS', 'TERMINEE', 'REPORTEE', name='productionschedulestatus'), nullable=False),
    sa.Column('duree_prevue_min', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('deactivated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['production_order_id'], ['production_orders.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['work_center_id'], ['work_centers.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('production_schedules', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_production_schedules_production_order_id'), ['production_order_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_production_schedules_work_center_id'), ['work_center_id'], unique=False)

    with op.batch_alter_table('stock_batches', schema=None) as batch_op:
        batch_op.add_column(sa.Column('product_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('production_order_id', sa.Integer(), nullable=True))
        batch_op.alter_column('material_id',
               existing_type=sa.INTEGER(),
               nullable=True)
        batch_op.create_index(batch_op.f('ix_stock_batches_product_id'), ['product_id'], unique=False)
        batch_op.create_index('ix_stock_batches_production_order', ['production_order_id'], unique=False)
        batch_op.create_unique_constraint('uq_batch_product_external', ['product_id', 'external_reference'])
        batch_op.create_foreign_key(None, 'products', ['product_id'], ['id'])
        batch_op.create_foreign_key('fk_stock_batches_production_order', 'production_orders', ['production_order_id'], ['id'])
        batch_op.create_check_constraint('ck_batch_material_xor_product', '(material_id IS NOT NULL)::int + (product_id IS NOT NULL)::int = 1')


def downgrade():
    with op.batch_alter_table('stock_batches', schema=None) as batch_op:
        batch_op.drop_constraint('ck_batch_material_xor_product', type_='check')
        batch_op.drop_constraint(None, type_='foreignkey')
        batch_op.drop_constraint('uq_batch_product_external', type_='unique')
        batch_op.drop_index(batch_op.f('ix_stock_batches_product_id'))
        batch_op.drop_index('ix_stock_batches_production_order')
        batch_op.drop_constraint('fk_stock_batches_production_order', type_='foreignkey')
        batch_op.alter_column('material_id',
               existing_type=sa.INTEGER(),
               nullable=False)
        batch_op.drop_column('production_order_id')
        batch_op.drop_column('product_id')

    with op.batch_alter_table('production_schedules', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_production_schedules_work_center_id'))
        batch_op.drop_index(batch_op.f('ix_production_schedules_production_order_id'))

    op.drop_table('production_schedules')
    with op.batch_alter_table('production_outputs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_production_outputs_production_order_id'))
        batch_op.drop_index(batch_op.f('ix_production_outputs_product_id'))
        batch_op.drop_index(batch_op.f('ix_production_outputs_batch_id'))

    op.drop_table('production_outputs')
    with op.batch_alter_table('production_order_items', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_production_order_items_production_order_id'))
        batch_op.drop_index(batch_op.f('ix_production_order_items_product_id'))

    op.drop_table('production_order_items')
    with op.batch_alter_table('production_losses', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_production_losses_raw_material_id'))
        batch_op.drop_index(batch_op.f('ix_production_losses_production_order_id'))
        batch_op.drop_index(batch_op.f('ix_production_losses_product_id'))

    op.drop_table('production_losses')
    with op.batch_alter_table('production_consumptions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_production_consumptions_raw_material_id'))
        batch_op.drop_index(batch_op.f('ix_production_consumptions_production_order_id'))
        batch_op.drop_index(batch_op.f('ix_production_consumptions_batch_id'))

    op.drop_table('production_consumptions')
    with op.batch_alter_table('production_orders', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_production_orders_work_center_id'))
        batch_op.drop_index(batch_op.f('ix_production_orders_reference'))
        batch_op.drop_index(batch_op.f('ix_production_orders_recipe_version_id'))
        batch_op.drop_index(batch_op.f('ix_production_orders_product_id'))

    op.drop_table('production_orders')
    with op.batch_alter_table('work_centers', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_work_centers_code'))

    op.drop_table('work_centers')
