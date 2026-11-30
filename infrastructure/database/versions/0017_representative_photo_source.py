"""Keep representative portrait provenance separate from election-result provenance."""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"


def upgrade():
    op.add_column("representatives", sa.Column("photo_source_url", sa.String(), nullable=True))


def downgrade():
    op.drop_column("representatives", "photo_source_url")
