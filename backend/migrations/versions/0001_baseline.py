"""Baseline: the schema of the existing cycleinsight_db, reproduced exactly.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-04

The original database was created with hand-written SQL, not from the
SQLAlchemy models. This revision recreates that schema (BIGINT keys, named
constraints, ON DELETE CASCADE foreign keys, CHECK constraints and
CURRENT_TIMESTAMP defaults) so a new environment matches it exactly.

An existing database that already has these tables must NOT be upgraded
through this revision. Mark it instead, which changes no tables:

    alembic stamp 0001_baseline
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_baseline"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="users_pkey"),
        sa.UniqueConstraint("email", name="users_email_key"),
    )

    op.create_table(
        "symptom_types",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint("id", name="symptom_types_pkey"),
        sa.UniqueConstraint("name", name="symptom_types_name_key"),
    )

    op.create_table(
        "cycles",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="chk_cycles_end_date",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_cycles_user",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="cycles_pkey"),
    )

    op.create_table(
        "daily_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("bleeding_level", sa.Integer(), nullable=True),
        sa.Column("mood_level", sa.Integer(), nullable=True),
        sa.Column("pain_level", sa.Integer(), nullable=True),
        sa.Column("sleep_quality", sa.Integer(), nullable=True),
        sa.Column("stress_level", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "bleeding_level >= 0 AND bleeding_level <= 5",
            name="daily_logs_bleeding_level_check",
        ),
        sa.CheckConstraint(
            "mood_level >= 0 AND mood_level <= 5",
            name="daily_logs_mood_level_check",
        ),
        sa.CheckConstraint(
            "pain_level >= 0 AND pain_level <= 5",
            name="daily_logs_pain_level_check",
        ),
        sa.CheckConstraint(
            "sleep_quality >= 0 AND sleep_quality <= 5",
            name="daily_logs_sleep_quality_check",
        ),
        sa.CheckConstraint(
            "stress_level >= 0 AND stress_level <= 5",
            name="daily_logs_stress_level_check",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_daily_logs_user",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="daily_logs_pkey"),
        sa.UniqueConstraint(
            "user_id", "log_date", name="uq_daily_logs_user_date"
        ),
    )

    op.create_table(
        "daily_log_symptoms",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("daily_log_id", sa.BigInteger(), nullable=False),
        sa.Column("symptom_type_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["daily_log_id"],
            ["daily_logs.id"],
            name="fk_dls_daily_log",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["symptom_type_id"],
            ["symptom_types.id"],
            name="fk_dls_symptom",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="daily_log_symptoms_pkey"),
        sa.UniqueConstraint(
            "daily_log_id", "symptom_type_id", name="uq_daily_log_symptom"
        ),
    )


def downgrade() -> None:
    # Deliberately disabled: undoing the baseline would drop every table and
    # all user data. Restore from a pg_dump backup instead if ever needed.
    raise RuntimeError(
        "Downgrading past 0001_baseline is disabled to protect user data."
    )
