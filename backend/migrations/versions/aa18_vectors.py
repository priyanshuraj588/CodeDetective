"""Repository-local normalized vectors with cascading deletion."""
from alembic import op
import sqlalchemy as sa

revision = "aa18"
down_revision = "aa17"


def upgrade():
    op.create_table(
        "vectors",
        sa.Column("file", sa.Integer, sa.ForeignKey("files.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("key", sa.String, primary_key=True),
        sa.Column("embedding", sa.JSON, nullable=False),
    )


def downgrade():
    op.drop_table("vectors")
