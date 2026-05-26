'''Add clustering tables

Revision ID: 20240518_02
Revises: 20240513_01
Create Date: 2026-05-18 10:11:00.000000
'''

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision = "20240518_02"
down_revision = "20240513_01"
branch_labels = None
depends_on = None


def upgrade():
    # clusters table
    op.create_table(
        "clusters",
        sa.Column("cluster_id", sa.Integer(), primary_key=True),
        sa.Column("cluster_name", sa.String(length=255), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("root_cause", sa.Text(), nullable=True),
        sa.Column("assignment_group", sa.String(length=255), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("centroid_embedding", JSONB(), nullable=False),
        sa.Column("incident_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("avg_similarity", sa.Float(), nullable=True),
        sa.Column("cluster_density", sa.Float(), nullable=True),
        sa.Column("variance", sa.Float(), nullable=True),
        sa.Column("noise_ratio", sa.Float(), nullable=True),
        sa.Column("last_reclustered_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("cluster_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("trend_score", sa.Float(), nullable=True),
        sa.Column("emerging_problem_flag", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )

    # cluster_members table
    op.create_table(
        "cluster_members",
        sa.Column("cluster_id", sa.Integer(), sa.ForeignKey("clusters.cluster_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("incidents.incident_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("distance", sa.Float(), nullable=True),
        sa.Column("is_representative", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )

    # cluster_feedback table
    op.create_table(
        "cluster_feedback",
        sa.Column("feedback_id", sa.Integer(), primary_key=True),
        sa.Column("cluster_id", sa.Integer(), sa.ForeignKey("clusters.cluster_id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("approved_name", sa.String(length=255), nullable=False),
        sa.Column("approved_assignment_group", sa.String(length=255), nullable=False),
        sa.Column("reviewed_by", sa.String(length=255), nullable=False),
        sa.Column("approved_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )


def downgrade():
    op.drop_table("cluster_feedback")
    op.drop_table("cluster_members")
    op.drop_table("clusters")
