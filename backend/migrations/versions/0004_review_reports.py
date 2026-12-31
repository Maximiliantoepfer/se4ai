"""review reports"""

from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.create_table(
        "review_reports",
        sa.Column(
            "assessment_id",
            sa.Text(),
            sa.ForeignKey("assessments.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("sections", sa.JSON(), nullable=False),
        sa.Column("ai_provider", sa.Text(), nullable=False),
        sa.Column("ai_model", sa.Text(), nullable=False),
        sa.Column("prompt_version", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("finalized_at", sa.Text()),
    )


def downgrade() -> None:
    op.drop_table("review_reports")
