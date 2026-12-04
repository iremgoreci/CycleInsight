"""Seed the default symptom types.

Revision ID: 0002_seed_symptom_types
Revises: 0001_baseline
Create Date: 2026-12-04

Safe to run any number of times: rows are matched by their unique name
(symptom_types_name_key) and existing names are left untouched. IDs are not
fixed; the app reads symptom types from the API.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_seed_symptom_types"
down_revision: Union[str, Sequence[str], None] = "0001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Same names, in the same order, as the existing cycleinsight_db.
SYMPTOM_TYPE_NAMES = (
    "Karın krampları",
    "Göğüs hassasiyeti",
    "Şişkinlik",
    "Ruh hali değişimleri",
    "Baş ağrısı",
    "Halsizlik",
    "Bel ağrısı",
    "Bulantı",
)

# NOT EXISTS skips existing names before a row is built, so the id sequence
# is only advanced for names that are really inserted (a bare ON CONFLICT
# would consume a sequence value per conflicting row). ON CONFLICT stays as a
# guard against a concurrent insert of the same name.
INSERT_IF_MISSING = sa.text(
    """
    INSERT INTO symptom_types (name)
    SELECT CAST(:name AS VARCHAR(100))
    WHERE NOT EXISTS (
        SELECT 1 FROM symptom_types WHERE name = :name
    )
    ON CONFLICT ON CONSTRAINT symptom_types_name_key DO NOTHING
    """
)


def upgrade() -> None:
    # One statement per name keeps the original insertion order.
    for name in SYMPTOM_TYPE_NAMES:
        op.execute(INSERT_IF_MISSING.bindparams(name=name))


def downgrade() -> None:
    # Intentionally a no-op. Deleting a symptom type would cascade
    # (fk_dls_symptom ON DELETE CASCADE) and remove users' logged symptoms.
    pass
