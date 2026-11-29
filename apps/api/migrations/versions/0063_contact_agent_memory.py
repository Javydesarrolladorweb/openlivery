"""Add explicit, operator-curated memory to contacts."""
from alembic import op
import sqlalchemy as sa

revision = "0063_contact_agent_memory"
down_revision = "0062_contact_whatsapp_blocks"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("contacts", sa.Column("agent_memory", sa.Text(), nullable=False, server_default=""))


def downgrade():
    op.drop_column("contacts", "agent_memory")
