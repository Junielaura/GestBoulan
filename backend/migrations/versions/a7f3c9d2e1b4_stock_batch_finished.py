"""stock batch genealogy + traceability (jalon 07 tracabilite)

- parent_batch_id : lien lot parent (traçabilité lot produit ← lot matière)
- ix_stock_batches_blocked : index sur le blocage (jalon 07 traçabilité)

Le lien vers la production (production_order_id) a été déplacé dans la
migration jalon 06 (d1ea105415d3) car utilisé par ProductionOrder.produce.
"""

Revision ID: a7f3c9d2e1b4
Revises: d1ea105415d3
Create Date: 2026-08-13 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = 'a7f3c9d2e1b4'
down_revision = 'd1ea105415d3'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('stock_batches', schema=None) as batch_op:
        batch_op.add_column(sa.Column('parent_batch_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            'fk_stock_batches_parent_batch', 'stock_batches',
            ['parent_batch_id'], ['id'],
        )
        batch_op.create_index('ix_stock_batches_parent', ['parent_batch_id'], unique=False)
        batch_op.create_index('ix_stock_batches_blocked', ['blocked'], unique=False)


def downgrade():
    with op.batch_alter_table('stock_batches', schema=None) as batch_op:
        batch_op.drop_index('ix_stock_batches_blocked')
        batch_op.drop_index('ix_stock_batches_parent')
        batch_op.drop_constraint('fk_stock_batches_parent_batch', type_='foreignkey')
        batch_op.drop_column('parent_batch_id')
