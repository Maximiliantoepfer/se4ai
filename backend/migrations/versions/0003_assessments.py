"""assessments"""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_table(
        "assessments",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "document_version_id",
            sa.Text(),
            sa.ForeignKey("document_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "catalog_id",
            sa.Text(),
            sa.ForeignKey("evaluation_catalogs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), nullable=False, server_default="draft"),
        sa.Column("ai_provider", sa.Text()),
        sa.Column("ai_model", sa.Text()),
        sa.Column("prompt_version", sa.Text()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("submitted_at", sa.Text()),
        sa.Column("completed_at", sa.Text()),
        sa.Column("finalized_at", sa.Text()),
        sa.CheckConstraint("status IN ('draft', 'submitted', 'completed')"),
    )
    op.create_index("ix_assessments_document_version_id", "assessments", ["document_version_id"])
    op.create_table(
        "assessment_items",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "assessment_id",
            sa.Text(),
            sa.ForeignKey("assessments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "criterion_id",
            sa.Text(),
            sa.ForeignKey("evaluation_criteria.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("reviewer_points", sa.Integer()),
        sa.Column("reviewer_comment", sa.Text()),
        sa.Column("ai_points", sa.Integer()),
        sa.Column("ai_reasoning", sa.Text()),
        sa.Column("ai_sources", sa.JSON()),
        sa.Column("final_points", sa.Integer()),
        sa.Column("final_comment", sa.Text()),
        sa.UniqueConstraint("assessment_id", "criterion_id"),
        sa.CheckConstraint("reviewer_points >= 0"),
        sa.CheckConstraint("ai_points >= 0"),
        sa.CheckConstraint("final_points >= 0"),
    )


def downgrade() -> None:
    op.drop_table("assessment_items")
    op.drop_table("assessments")
