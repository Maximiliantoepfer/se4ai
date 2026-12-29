"""initial schema"""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "seminars",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("semester", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.UniqueConstraint("name", "semester", name="uq_seminars_name_semester"),
    )
    op.create_table(
        "documents",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("seminar_id", sa.Text(), sa.ForeignKey("seminars.id"), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("student_name", sa.Text()),
        sa.Column(
            "active_version_id", sa.Text(), sa.ForeignKey("document_versions.id", ondelete="SET NULL")
        ),
        sa.Column("last_version_number", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.UniqueConstraint("seminar_id", "id"),
    )

    op.create_table(
        "document_versions",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("seminar_id", sa.Text(), nullable=False),
        sa.Column("document_id", sa.Text(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("storage_key", sa.Text(), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("file_hash", sa.Text(), nullable=False),
        sa.Column("page_count", sa.Integer()),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("index_status", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.CheckConstraint("status IN ('uploaded', 'processing', 'ready', 'failed')"),
        sa.CheckConstraint("index_status IN ('not_indexed', 'indexing', 'indexed', 'failed')"),
        sa.ForeignKeyConstraint(
            ["seminar_id", "document_id"], ["documents.seminar_id", "documents.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint("seminar_id", "file_hash"),
        sa.UniqueConstraint("document_id", "version_number"),
    )
    op.create_table(
        "source_anchors",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column(
            "document_version_id",
            sa.Text(),
            sa.ForeignKey("document_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("paragraph_number", sa.Integer()),
        sa.Column("bounding_boxes", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
    )
    op.create_index(
        "ix_source_anchors_document_version_id", "source_anchors", ["document_version_id"]
    )


def downgrade() -> None:
    op.drop_table("source_anchors")
    op.drop_table("document_versions")
    op.drop_table("documents")
    op.drop_table("seminars")
