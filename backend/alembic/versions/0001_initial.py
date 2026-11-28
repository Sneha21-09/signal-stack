"""Baseline schema: creates every table declared in app.models.

Later schema changes: `alembic revision --autogenerate -m "..."` then `alembic upgrade head`.
"""
from alembic import op
from app import models  # noqa: F401
from app.db import Base

revision = "0001_initial"
down_revision = None

def upgrade():
    Base.metadata.create_all(bind=op.get_bind())

def downgrade():
    Base.metadata.drop_all(bind=op.get_bind())
