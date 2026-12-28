"""Documents: records, review queue, lineage, knowledge"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "010"
down_revision = '009'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("documents", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("filename", sa.String(300), nullable=False), sa.Column("sha256", sa.String(64), nullable=False), sa.Column("classification", sa.String(40), nullable=False, server_default="unclassified"), sa.Column("status", sa.String(20), nullable=False, server_default="stored"), sa.Column("size_bytes", sa.BigInteger(), nullable=False, server_default="0"))
    op.create_table("review_items", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.id"), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="pending"), sa.Column("payload", sa.JSON(), nullable=False))
    op.create_table("lineage_entries", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.id"), nullable=False), sa.Column("derived_kind", sa.String(40), nullable=False), sa.Column("derived_id", sa.String(36), nullable=False))
    op.create_table("knowledge_documents", sa.Column("id", sa.String(36), primary_key=True), sa.Column("source_id", sa.String(36), nullable=False), sa.Column("title", sa.String(300), nullable=False), sa.Column("content", sa.Text()), sa.Column("effective_from", sa.Date()), sa.Column("effective_to", sa.Date()))


def downgrade() -> None:
    op.drop_table("knowledge_documents")
    op.drop_table("lineage_entries")
    op.drop_table("review_items")
    op.drop_table("documents")
