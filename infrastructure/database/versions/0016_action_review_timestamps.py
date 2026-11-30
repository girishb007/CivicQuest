"""Record the time of each Civic Action participation decision."""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"


def upgrade():
    op.add_column("action_participants", sa.Column("reviewed_at", sa.DateTime(timezone=True)))


def downgrade():
    op.drop_column("action_participants", "reviewed_at")
