"""add sejour room capacity

Revision ID: l3m4n5o6p7q8
Revises: k2l3m4n5o6p7
Create Date: 2026-06-28 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

import re
import unicodedata


revision = "l3m4n5o6p7q8"
down_revision = "k2l3m4n5o6p7"
branch_labels = None
depends_on = None


def _norm(value):
    text = str(value or "").strip().lower()
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.replace("'", " ").replace("-", " ").split())


def _parse_room_capacity(room_name):
    normalized = _norm(room_name)
    if not normalized:
        return 0, 0

    range_match = re.search(r"\b(\d+)\s*(?:a|to|-)\s*(\d+)\s*lits?\b", normalized)
    if range_match:
        return int(range_match.group(1)), int(range_match.group(2))

    exact_match = re.search(r"\bavec\s+(\d+)\s*lits?\b", normalized)
    if exact_match:
        beds = int(exact_match.group(1))
        return beds, beds

    fallback_match = re.search(r"\b(\d+)\s*lits?\b", normalized)
    if fallback_match:
        beds = int(fallback_match.group(1))
        return beds, beds

    return 0, 0


def upgrade():
    with op.batch_alter_table("sejours_hospitaliers", schema=None) as batch_op:
        batch_op.add_column(sa.Column("room_min", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("room_max", sa.Integer(), nullable=True))

    conn = op.get_bind()
    rows = conn.execute(
        sa.text("SELECT id, salle_hospitalisation FROM sejours_hospitaliers")
    ).fetchall()
    for row in rows:
        room_min, room_max = _parse_room_capacity(row.salle_hospitalisation)
        conn.execute(
            sa.text(
                "UPDATE sejours_hospitaliers "
                "SET room_min = :room_min, room_max = :room_max "
                "WHERE id = :id"
            ),
            {"id": row.id, "room_min": room_min, "room_max": room_max},
        )


def downgrade():
    with op.batch_alter_table("sejours_hospitaliers", schema=None) as batch_op:
        batch_op.drop_column("room_max")
        batch_op.drop_column("room_min")
