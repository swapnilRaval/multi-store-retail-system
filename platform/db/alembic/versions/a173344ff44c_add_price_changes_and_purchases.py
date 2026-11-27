"""add_price_changes_and_purchases

Revision ID: a173344ff44c
Revises: 204784cbc207
Create Date: 2026-11-26 16:11:02.397393

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a173344ff44c'
down_revision: Union[str, None] = '204784cbc207'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. price_changes
    op.create_table(
        'price_changes',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('change_id', sa.String(length=50), nullable=False),
        sa.Column('store_id', sa.String(length=10), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='PENDING'),
        sa.Column('sent_file_path', sa.Text(), nullable=True),
        sa.Column('raw_xml', sa.Text(), nullable=True),
        sa.Column('payload', sa.JSON(), nullable=False),
        sa.Column('error_code', sa.String(length=20), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.Column('parent_change_id', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['store_id'], ['stores.store_id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_price_changes_change_id'), 'price_changes', ['change_id'], unique=True)
    op.create_index(op.f('ix_price_changes_store_id'), 'price_changes', ['store_id'], unique=False)
    op.create_index(op.f('ix_price_changes_parent_change_id'), 'price_changes', ['parent_change_id'], unique=False)

    # 2. purchases
    op.create_table(
        'purchases',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('supplier_name', sa.String(length=100), nullable=False),
        sa.Column('invoice_number', sa.String(length=50), nullable=False),
        sa.Column('invoice_date', sa.Date(), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=True),
        sa.Column('terms', sa.String(length=50), nullable=True),
        sa.Column('po_number', sa.String(length=50), nullable=True),
        sa.Column('subtotal', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('fees', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('discounts', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('total_amount', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('store_id', sa.String(length=10), nullable=True),
        sa.Column('file_path', sa.String(length=255), nullable=True),
        sa.Column('raw_extraction', sa.JSON(), nullable=True),
        sa.Column('validation_flags', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['store_id'], ['stores.store_id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_purchases_invoice_number'), 'purchases', ['invoice_number'], unique=True)

    # 3. purchase_lines
    op.create_table(
        'purchase_lines',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('purchase_id', sa.BigInteger(), nullable=False),
        sa.Column('raw_item_code', sa.String(length=50), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=False),
        sa.Column('quantity_cases', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('units_per_case', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('case_cost', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('unit_cost', sa.Numeric(precision=12, scale=4), nullable=False),
        sa.Column('line_total', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('matched_item_code', sa.String(length=50), nullable=True),
        sa.Column('matched_variant_code', sa.String(length=10), nullable=True),
        sa.Column('match_confidence', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('match_type', sa.String(length=20), nullable=True),
        sa.Column('validation_notes', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['purchase_id'], ['purchases.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_purchase_lines_purchase_id'), 'purchase_lines', ['purchase_id'], unique=False)


def downgrade() -> None:
    op.drop_table('purchase_lines')
    op.drop_table('purchases')
    op.drop_table('price_changes')
