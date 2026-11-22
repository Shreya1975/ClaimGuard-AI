"""add_claimguard_2_extended_fields

Revision ID: 8553a27068e9
Revises: 
Create Date: 2026-11-21 11:07:55.329331

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8553a27068e9'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


"""add_claimguard_2_extended_fields

Revision ID: 8553a27068e9
Revises: 
Create Date: 2026-11-21 11:07:55.329331

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8553a27068e9'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema to ClaimGuard AI 2.0."""
    # 1. Update agent_findings table
    op.add_column('agent_findings', sa.Column('title', sa.String(length=200), nullable=True))
    op.add_column('agent_findings', sa.Column('dispute_reason', sa.Text(), nullable=True))
    op.add_column('agent_findings', sa.Column('resolved_by_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'fk_agent_findings_resolved_by_id_users',
        'agent_findings',
        'users',
        ['resolved_by_id'],
        ['id'],
        ondelete='SET NULL'
    )

    # 2. Update claims table with FNOL, Complexity & ML Anomaly fields
    op.add_column('claims', sa.Column('contact_email', sa.String(length=255), nullable=True))
    op.add_column('claims', sa.Column('contact_phone', sa.String(length=50), nullable=True))
    op.add_column('claims', sa.Column('incident_time', sa.String(length=20), nullable=True))
    op.add_column('claims', sa.Column('incident_location', sa.String(length=255), nullable=True))
    op.add_column('claims', sa.Column('estimated_damage_amount', sa.Float(), nullable=True))
    op.add_column('claims', sa.Column('third_party_involved', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('claims', sa.Column('third_party_details', sa.JSON(), server_default=sa.text("'{}'"), nullable=False))
    op.add_column('claims', sa.Column('complexity_level', sa.String(length=50), server_default='low', nullable=False))
    op.add_column('claims', sa.Column('complexity_reasons', sa.JSON(), server_default=sa.text("'[]'"), nullable=False))
    op.add_column('claims', sa.Column('ml_anomaly_score', sa.Float(), nullable=True))
    op.add_column('claims', sa.Column('ml_is_anomaly', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('claims', sa.Column('ml_anomaly_explanation', sa.JSON(), server_default=sa.text("'{}'"), nullable=False))

    # Backfill estimated_damage_amount from claim_amount for any existing claims
    op.execute("UPDATE claims SET estimated_damage_amount = claim_amount WHERE estimated_damage_amount IS NULL")

    # 3. Update investigation_reports table with complexity & anomaly metrics
    op.add_column('investigation_reports', sa.Column('complexity_level', sa.String(length=50), server_default='low', nullable=False))
    op.add_column('investigation_reports', sa.Column('complexity_reasons', sa.JSON(), server_default=sa.text("'[]'"), nullable=False))
    op.add_column('investigation_reports', sa.Column('anomaly_results', sa.JSON(), server_default=sa.text("'{}'"), nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('investigation_reports', 'anomaly_results')
    op.drop_column('investigation_reports', 'complexity_reasons')
    op.drop_column('investigation_reports', 'complexity_level')

    op.drop_column('claims', 'ml_anomaly_explanation')
    op.drop_column('claims', 'ml_is_anomaly')
    op.drop_column('claims', 'ml_anomaly_score')
    op.drop_column('claims', 'complexity_reasons')
    op.drop_column('claims', 'complexity_level')
    op.drop_column('claims', 'third_party_details')
    op.drop_column('claims', 'third_party_involved')
    op.drop_column('claims', 'estimated_damage_amount')
    op.drop_column('claims', 'incident_location')
    op.drop_column('claims', 'incident_time')
    op.drop_column('claims', 'contact_phone')
    op.drop_column('claims', 'contact_email')

    op.drop_constraint('fk_agent_findings_resolved_by_id_users', 'agent_findings', type_='foreignkey')
    op.drop_column('agent_findings', 'resolved_by_id')
    op.drop_column('agent_findings', 'dispute_reason')
    op.drop_column('agent_findings', 'title')

