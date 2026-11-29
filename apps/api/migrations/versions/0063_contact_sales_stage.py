"""Add independent sales pipeline stages to contacts."""
from alembic import op
import sqlalchemy as sa

revision = "0063_contact_sales_stage"
down_revision = "0062_contact_whatsapp_blocks"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("contacts", sa.Column("sales_stage", sa.String(20), nullable=False, server_default="new"))


def downgrade():
    op.drop_column("contacts", "sales_stage")
