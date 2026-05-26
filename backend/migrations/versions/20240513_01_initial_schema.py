'''Initial schema for AI Insite backend.

Revision ID: 20240513_01
Revises: 
Create Date: 2026-05-13 09:56:00.000000
'''

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision = "20240513_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Services table
    op.create_table(
        "services",
        sa.Column("service_id", sa.Integer, primary_key=True),
        sa.Column("service_name", sa.String(255), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime, server_default=sa.text("now()")),
    )

    # Service Offerings
    op.create_table(
        "service_offerings",
        sa.Column("offering_id", sa.Integer, primary_key=True),
        sa.Column(
            "service_id",
            sa.Integer,
            sa.ForeignKey("services.service_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("offering_name", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime, server_default=sa.text("now()")),
    )

    # Assignment Groups
    op.create_table(
        "assignment_groups",
        sa.Column("assignment_group_id", sa.Integer, primary_key=True),
        sa.Column("assignment_group_name", sa.String(255), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime, server_default=sa.text("now()")),
    )

    # Offering ↔ AssignmentGroup map
    op.create_table(
        "offering_assignment_map",
        sa.Column(
            "offering_id",
            sa.Integer,
            sa.ForeignKey("service_offerings.offering_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "assignment_group_id",
            sa.Integer,
            sa.ForeignKey("assignment_groups.assignment_group_id", ondelete="CASCADE"),
        ),
    )

    # Categories
    op.create_table(
        "categories",
        sa.Column("category_id", sa.Integer, primary_key=True),
        sa.Column("category_name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime, server_default=sa.text("now()")),
    )

    # Subcategories
    op.create_table(
        "subcategories",
        sa.Column("subcategory_id", sa.Integer, primary_key=True),
        sa.Column(
            "category_id",
            sa.Integer,
            sa.ForeignKey("categories.category_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("subcategory_name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime, server_default=sa.text("now()")),
    )

    # Offering ↔ Category many‑to‑many map
    op.create_table(
        "offering_category_map",
        sa.Column(
            "offering_id",
            sa.Integer,
            sa.ForeignKey("service_offerings.offering_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "category_id",
            sa.Integer,
            sa.ForeignKey("categories.category_id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    # Incidents – core table with JSON embedding (Compatibility Fallback)
    op.create_table(
        "incidents",
        sa.Column("incident_id", sa.Integer, primary_key=True),
        sa.Column("short_description", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("resolution_notes", sa.Text),
        sa.Column(
            "service_id",
            sa.Integer,
            sa.ForeignKey("services.service_id", ondelete="SET NULL"),
        ),
        sa.Column(
            "offering_id",
            sa.Integer,
            sa.ForeignKey("service_offerings.offering_id", ondelete="SET NULL"),
        ),
        sa.Column(
            "assignment_group_id",
            sa.Integer,
            sa.ForeignKey("assignment_groups.assignment_group_id", ondelete="SET NULL"),
        ),
        sa.Column(
            "category_id",
            sa.Integer,
            sa.ForeignKey("categories.category_id", ondelete="SET NULL"),
        ),
        sa.Column(
            "subcategory_id",
            sa.Integer,
            sa.ForeignKey("subcategories.subcategory_id", ondelete="SET NULL"),
        ),
        sa.Column("embedding", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("now()")),
    )


def downgrade():
    op.drop_table("incidents")
    op.drop_table("offering_category_map")
    op.drop_table("subcategories")
    op.drop_table("categories")
    op.drop_table("offering_assignment_map")
    op.drop_table("assignment_groups")
    op.drop_table("service_offerings")
    op.drop_table("services")


def downgrade():
    op.drop_table("incidents")
    op.drop_table("offering_category_map")
    op.drop_table("subcategories")
    op.drop_table("categories")
    op.drop_table("offering_assignment_map")
    op.drop_table("assignment_groups")
    op.drop_table("service_offerings")
    op.drop_table("services")
