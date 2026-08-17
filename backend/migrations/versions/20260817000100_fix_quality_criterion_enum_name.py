"""rename qualitycriterontype -> qualitycriteriontype

Revision ID: 20260817000100
Revises: 20260813080000
Create Date: 2026-08-17 00:00:01
"""
from alembic import op


revision = "20260817000100"
down_revision = "20260813080000"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TYPE IF EXISTS qualitycriterontype RENAME TO qualitycriteriontype")


def downgrade():
    op.execute("ALTER TYPE IF EXISTS qualitycriteriontype RENAME TO qualitycriterontype")
