"""Add guest ownership marker and durable demo PDF storage."""
from alembic import op
import sqlalchemy as sa

revision = "6d1a43e2c8b0"
down_revision = "7b6d4c1e2f90"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("reports", sa.Column("pdf_data", sa.LargeBinary(), nullable=True))


def downgrade():
    # Downgrading drops stored demo report bytes. Export any required reports first.
    op.drop_column("reports", "pdf_data")
    op.drop_column("users", "is_demo")
