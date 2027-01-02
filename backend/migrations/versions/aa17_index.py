"""Speed repository filtering and replay."""
from alembic import op

revision = "aa17"
down_revision = "5f3cbd34d74b"
tables = ("investigations", "dependencies", "symbols", "files", "commits", "revisions")


def upgrade():
    for table in tables:
        op.create_index("ix_" + table + "_repo", table, ["repo", "path"] if table == "files" else ["repo"])


def downgrade():
    for table in tables:
        op.drop_index("ix_" + table + "_repo", table_name=table)
