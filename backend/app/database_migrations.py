"""Small forward-only schema upgrades for existing local/deployed databases."""

from __future__ import annotations

from sqlalchemy import inspect, text

from app.database import engine


def upgrade_attendance_columns() -> None:
    """Add attendance fields introduced after the first QR-session release."""
    inspector = inspect(engine)
    column_type = "UUID" if engine.dialect.name == "postgresql" else "CHAR(32)"
    additions = {
        "users": {
            "honorific": "VARCHAR(20) NULL",
            "auth_user_id": "VARCHAR(36) NULL",
        },
        "auth_action_tokens": {
            "attempt_count": "INTEGER NOT NULL DEFAULT 0",
        },
        "attendance_sessions": {
            "class_section_id": column_type,
            "subject_id": column_type,
            "academic_year": "VARCHAR(20) NOT NULL DEFAULT '2026-2027'",
            "grading_period": "VARCHAR(40) NOT NULL DEFAULT 'Unspecified'",
            "scheduled_start_at": "TIMESTAMP NULL",
            "scheduled_end_at": "TIMESTAMP NULL",
        },
        "attendance_records": {
            "excuse_classification": "VARCHAR(30) NOT NULL DEFAULT 'unclassified'",
            "recording_method": "VARCHAR(20) NOT NULL DEFAULT 'teacher_scan'",
        },
    }

    with engine.begin() as connection:
        for table_name, columns in additions.items():
            if not inspector.has_table(table_name):
                continue
            existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, declaration in columns.items():
                if column_name not in existing_columns:
                    connection.execute(
                        text(
                            f"ALTER TABLE {table_name} ADD COLUMN "
                            f"{column_name} {declaration}"
                        )
                    )
        if inspector.has_table("users"):
            connection.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_auth_user_id "
                    "ON users (auth_user_id)"
                )
            )
