"""ajout de la contre-passation des écritures (reversal_of_id)

Revision ID: 20260819_reversal_of_journal_entry
Revises: 20260818_supplier_customer_version
Create Date: 2026-08-19
"""
from alembic import op
import sqlalchemy as sa


revision = "20260819_reversal_of_journal_entry"
down_revision = "20260818_supplier_customer_version"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "journal_entries",
        sa.Column("reversal_of_id", sa.Integer(), nullable=True),
    )
    op.create_index(
        op.f("ix_journal_entries_reversal_of_id"),
        "journal_entries",
        ["reversal_of_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_journal_entries_reversal_of_id_journal_entries",
        "journal_entries",
        "journal_entries",
        ["reversal_of_id"],
        ["id"],
    )


def downgrade():
    op.drop_constraint(
        "fk_journal_entries_reversal_of_id_journal_entries",
        "journal_entries",
        type_="foreignkey",
    )
    op.drop_index(
        op.f("ix_journal_entries_reversal_of_id"),
        table_name="journal_entries",
    )
    op.drop_column("journal_entries", "reversal_of_id")