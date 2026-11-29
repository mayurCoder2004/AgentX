"""add remediation approval tracking

Revision ID: 48d42b2694d5
Revises: cb1b0ec255bc
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '48d42b2694d5'
down_revision: Union[str, Sequence[str], None] = 'cb1b0ec255bc'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'investigations',
        sa.Column(
            'remediation_approval_status',
            sa.String(length=20),
            server_default='pending',
            nullable=False,
        ),
    )

    op.add_column(
        'investigations',
        sa.Column('remediation_approved_at', sa.DateTime(timezone=True), nullable=True),
    )

    op.add_column(
        'investigations',
        sa.Column('remediation_rejection_reason', sa.Text(), nullable=True),
    )

    op.create_check_constraint(
        'ck_investigations_remediation_approval_status',
        'investigations',
        "remediation_approval_status IN ('pending', 'approved', 'rejected')",
    )


def downgrade() -> None:
    op.drop_constraint(
        'ck_investigations_remediation_approval_status',
        'investigations',
        type_='check',
    )

    op.drop_column('investigations', 'remediation_rejection_reason')
    op.drop_column('investigations', 'remediation_approved_at')
    op.drop_column('investigations', 'remediation_approval_status')
