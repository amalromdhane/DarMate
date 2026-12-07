"""add payment_receipt (reçus de paiement)

Revision ID: b7d41c9e5a10
Revises: 208991d96e75
Create Date: 2026-11-23 10:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'b7d41c9e5a10'
down_revision = '208991d96e75'  # ⚠ remplacer par le résultat de `alembic heads` si votre base est plus avancée
branch_labels = None
depends_on = None

BIG = sa.BigInteger().with_variant(sa.Integer(), 'sqlite')


def upgrade() -> None:
    op.create_table('payment_receipt',
    sa.Column('id', BIG, autoincrement=True, nullable=False),
    sa.Column('receipt_number', sa.String(length=30), nullable=False),
    sa.Column('rental_request_id', BIG, nullable=False),
    sa.Column('property_id', BIG, nullable=False),
    sa.Column('owner_id', BIG, nullable=False),
    sa.Column('payer_id', BIG, nullable=False),
    sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
    sa.Column('service_fee', sa.Numeric(precision=10, scale=2), nullable=False, server_default='0'),
    sa.Column('currency', sa.String(length=3), nullable=False, server_default='TND'),
    sa.Column('stripe_session_id', sa.String(length=255), nullable=True),
    sa.Column('stripe_payment_intent_id', sa.String(length=255), nullable=True),
    sa.Column('paid_at', sa.DateTime(), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('amount > 0', name='ck_receipt_amount_positive'),
    sa.ForeignKeyConstraint(['owner_id'], ['user.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['payer_id'], ['user.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['property_id'], ['property.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['rental_request_id'], ['rental_request.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('receipt_number'),
    sa.UniqueConstraint('stripe_payment_intent_id')
    )
    op.create_index(op.f('ix_payment_receipt_rental_request_id'), 'payment_receipt', ['rental_request_id'], unique=False)
    op.create_index(op.f('ix_payment_receipt_property_id'), 'payment_receipt', ['property_id'], unique=False)
    op.create_index(op.f('ix_payment_receipt_owner_id'), 'payment_receipt', ['owner_id'], unique=False)
    op.create_index(op.f('ix_payment_receipt_payer_id'), 'payment_receipt', ['payer_id'], unique=False)


def downgrade() -> None:
    op.drop_table('payment_receipt')
