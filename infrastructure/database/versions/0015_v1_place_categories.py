"""Install the V1 report category catalog outside demo seeding."""

from alembic import op

revision = "0015"
down_revision = "0014"


def upgrade():
    op.execute("""
        INSERT INTO categories (code, name, report_type, family, active) VALUES
          ('garbage_dump', 'Garbage / illegal dumping', 'place', 'waste', true),
          ('overflowing_bin', 'Overflowing bins', 'place', 'waste', true),
          ('pothole', 'Potholes', 'place', 'roads', true),
          ('streetlight', 'Streetlights', 'place', 'lighting', true),
          ('water_leak', 'Water leakage', 'place', 'water', true),
          ('open_drain', 'Open drains', 'place', 'drainage', true),
          ('other', 'Other civic issue', 'place', 'other', true),
          ('littering', 'Littering', 'civic_catch', 'behavior', true),
          ('spitting', 'Spitting', 'civic_catch', 'behavior', true),
          ('public_urination', 'Public urination', 'civic_catch', 'behavior', true),
          ('prohibited_smoking', 'Prohibited smoking', 'civic_catch', 'behavior', true)
        ON CONFLICT (code) DO UPDATE SET
          name = EXCLUDED.name,
          report_type = EXCLUDED.report_type,
          family = EXCLUDED.family,
          active = EXCLUDED.active
    """)


def downgrade():
    # Existing reports may reference these rows. Retain the catalog rather than
    # making a schema rollback destructive.
    pass
