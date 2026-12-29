"""evaluation catalogs"""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.create_table(
        "evaluation_catalogs",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("seminar_id", sa.Text(), sa.ForeignKey("seminars.id"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.UniqueConstraint("seminar_id", "version_number"),
    )
    op.create_table(
        "evaluation_criteria",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "catalog_id",
            sa.Text(),
            sa.ForeignKey("evaluation_catalogs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("max_points", sa.Integer(), nullable=False),
        sa.Column("guidance", sa.Text()),
        sa.Column("additional_context", sa.JSON()),
        sa.CheckConstraint("max_points > 0"),
        sa.UniqueConstraint("catalog_id", "position"),
    )


def downgrade() -> None:
    op.drop_table("evaluation_criteria")
    op.drop_table("evaluation_catalogs")
