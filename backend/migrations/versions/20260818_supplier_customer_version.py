"""ajouter versioning aux fournisseurs et clients

Revision ID: 20260818_145038_supplier_customer_version
Revises: 01fd2d2302b1
Create Date: 2026-08-18 14:50:38.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20260818_supplier_customer_version'
down_revision = '01fd2d2302b1'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('suppliers', schema=None) as batch_op:
        batch_op.add_column(sa.Column('version', sa.Integer(), server_default='1', nullable=False))

    with op.batch_alter_table('customers', schema=None) as batch_op:
        batch_op.add_column(sa.Column('version', sa.Integer(), server_default='1', nullable=False))


def downgrade():
    with op.batch_alter_table('customers', schema=None) as batch_op:
        batch_op.drop_column('version')

    with op.batch_alter_table('suppliers', schema=None) as batch_op:
        batch_op.drop_column('version')