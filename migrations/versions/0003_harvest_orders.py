"""Add durable local harvest orders without changing existing data."""
from alembic import op
from sqlalchemy import inspect
from app.models import HarvestCoordinator, HarvestOrder
revision='0003_harvest_orders'
down_revision='0002_protein_target'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    for table in (HarvestCoordinator.__table__,HarvestOrder.__table__):
        table.create(bind,checkfirst=True)

def downgrade():
    raise RuntimeError('Downgrade is blocked to preserve order history.')
