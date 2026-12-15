"""Version comments and retain tombstones for deleted comments."""

from alembic import op
import sqlalchemy as sa


revision = "k1l2m3n4o5p6"
down_revision = "j0k1l2m3n4o5"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("comments") as batch:
        batch.add_column(sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
        batch.add_column(sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("deleted_by_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "fk_comments_deleted_by_id_users", "users", ["deleted_by_id"], ["id"],
            ondelete="SET NULL",
        )
        batch.create_check_constraint("ck_comments_version", "version >= 1")


def downgrade():
    with op.batch_alter_table("comments") as batch:
        batch.drop_constraint("ck_comments_version", type_="check")
        batch.drop_constraint("fk_comments_deleted_by_id_users", type_="foreignkey")
        batch.drop_column("deleted_by_id")
        batch.drop_column("deleted_at")
        batch.drop_column("edited_at")
        batch.drop_column("version")
