"""paiement Stripe sur rental_request

Revision ID: 0002_stripe_payment
Revises: 208991d96e75
"""
from alembic import op
import sqlalchemy as sa

revision = '0002_stripe_payment'
down_revision = '208991d96e75'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('rental_request', sa.Column('stripe_session_id', sa.String(length=255), nullable=True))
    op.add_column('rental_request', sa.Column('stripe_payment_intent_id', sa.String(length=255), nullable=True))
    op.add_column('rental_request', sa.Column('service_fee', sa.Numeric(10, 2), nullable=True))
    op.add_column('rental_request', sa.Column('total_amount', sa.Numeric(10, 2), nullable=True))
    op.add_column('rental_request', sa.Column('paid_at', sa.DateTime(), nullable=True))
    op.create_index('ix_rental_request_stripe_session_id', 'rental_request', ['stripe_session_id'])


def downgrade() -> None:
    op.drop_index('ix_rental_request_stripe_session_id', table_name='rental_request')
    for col in ('paid_at', 'total_amount', 'service_fee', 'stripe_payment_intent_id', 'stripe_session_id'):
        op.drop_column('rental_request', col)
