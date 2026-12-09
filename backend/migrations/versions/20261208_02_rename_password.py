"""Rename the account password column without changing stored values."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_02"
down_revision = "20261208_01"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        "users", "password_hash", new_column_name="password",
        existing_type=sa.String(255), existing_nullable=False,
    )


def downgrade():
    op.alter_column(
        "users", "password", new_column_name="password_hash",
        existing_type=sa.String(255), existing_nullable=False,
    )
