"""Merge the local SQLite database into the configured PostgreSQL database.

Run with ``python migrate_sqlite_to_supabase.py`` for a rollback-only dry run,
or add ``--apply`` to commit the migration.
"""

from __future__ import annotations

import argparse
import sqlite3
import uuid
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, MetaData, create_engine, insert, inspect, select
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.engine import Connection
from sqlalchemy.sql.schema import Table

from app.config import settings

SKIP_TABLES = {"student_qr_tokens", "auth_action_tokens"}
NATURAL_KEYS = (
    ("users", "email"),
    ("users", "account_id"),
    ("class_sections", "name"),
    ("subjects", "code"),
    ("subjects", "name"),
    ("students", "student_id_number"),
    ("students", "user_id"),
    ("teachers", "user_id"),
)


def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def normalize_id(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, bytes) and len(value) == 16:
        return str(uuid.UUID(bytes=value))
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return str(value)


def normalize_key(column_name: str, value: Any) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    if column_name == "email":
        return normalized.casefold()
    if column_name in {"account_id", "code"}:
        return normalized.upper()
    if column_name == "user_id":
        return normalize_id(value)
    return normalized


def convert_value(value: Any, column: Any) -> Any:
    if value is None:
        return None
    column_type = column.type
    if isinstance(column_type, PostgreSQLUUID):
        return value if isinstance(value, uuid.UUID) else uuid.UUID(bytes=value) if isinstance(value, bytes) else uuid.UUID(str(value))
    if isinstance(column_type, Boolean):
        return bool(value)
    if isinstance(column_type, DateTime) and isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if column_type.timezone and parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        elif not column_type.timezone and parsed.tzinfo is not None:
            parsed = parsed.replace(tzinfo=None)
        return parsed
    if isinstance(column_type, Date) and isinstance(value, str):
        return date.fromisoformat(value)
    return value


def read_source_rows(source_path: Path) -> tuple[sqlite3.Connection, list[str], dict[str, list[dict[str, Any]]]]:
    source = sqlite3.connect(f"file:{source_path}?mode=ro", uri=True)
    source.row_factory = sqlite3.Row
    tables = sorted(
        row[0]
        for row in source.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    )
    rows_by_table: dict[str, list[dict[str, Any]]] = {}
    for table_name in tables:
        query = f"SELECT * FROM {quote_identifier(table_name)}"
        rows_by_table[table_name] = [dict(row) for row in source.execute(query)]
    return source, tables, rows_by_table


def map_existing_natural_keys(
    connection: Connection,
    tables: dict[str, Table],
    rows_by_table: dict[str, list[dict[str, Any]]],
    id_maps: dict[str, dict[str, Any]],
    skipped: dict[str, set[str]],
) -> None:
    target_indexes: dict[tuple[str, str], dict[str, Any]] = {}
    for table_name, key_column in NATURAL_KEYS:
        if table_name not in tables:
            continue
        table = tables[table_name]
        primary_key = next(iter(table.primary_key.columns)).name
        index: dict[str, Any] = {}
        result = connection.execute(select(table.c[primary_key], table.c[key_column]))
        for target_id, key_value in result:
            key = normalize_key(key_column, key_value)
            if key is not None:
                previous = index.get(key)
                if previous is not None and normalize_id(previous) != normalize_id(target_id):
                    raise RuntimeError(f"Target has ambiguous unique values in {table_name}.{key_column}.")
                index[key] = target_id
        target_indexes[(table_name, key_column)] = index

    for table_name, key_column in NATURAL_KEYS:
        if table_name not in tables:
            continue
        table = tables[table_name]
        primary_key = next(iter(table.primary_key.columns)).name
        for source_row in rows_by_table.get(table_name, []):
            key = normalize_key(key_column, source_row.get(key_column))
            if key is None:
                continue
            target_id = target_indexes[(table_name, key_column)].get(key)
            if target_id is None:
                continue
            source_id_key = normalize_id(source_row[primary_key])
            existing_map = id_maps[table_name].get(source_id_key)
            if (
                source_id_key in skipped[table_name]
                and existing_map is not None
                and normalize_id(existing_map) != normalize_id(target_id)
            ):
                raise RuntimeError(
                    f"Conflicting natural-key matches found in {table_name}; refusing to merge."
                )
            id_maps[table_name][source_id_key] = target_id
            skipped[table_name].add(source_id_key)

            if table_name in {"class_sections", "subjects"}:
                target_row = connection.execute(
                    select(table).where(table.c[primary_key] == target_id)
                ).mappings().one()
                for column_name in table.columns.keys():
                    if column_name == primary_key:
                        continue
                    if str(source_row.get(column_name)) != str(target_row[column_name]):
                        raise RuntimeError(
                            f"Existing {table_name} natural-key row differs in {column_name}; refusing to merge."
                        )


def migrate(apply_changes: bool, source_path: Path) -> None:
    if not source_path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {source_path}")

    target_engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, hide_parameters=True)
    if target_engine.dialect.name != "postgresql":
        raise RuntimeError("DATABASE_URL must point to PostgreSQL/Supabase for this migration.")

    source, source_tables, rows_by_table = read_source_rows(source_path)
    metadata = MetaData()
    metadata.reflect(bind=target_engine)
    missing_tables = sorted(set(source_tables) - set(metadata.tables))
    if missing_tables:
        raise RuntimeError(f"Supabase is missing SQLite tables: {', '.join(missing_tables)}")

    for table_name in source_tables:
        source_columns = set(rows_by_table[table_name][0]) if rows_by_table[table_name] else {
            row[1] for row in source.execute(f"PRAGMA table_info({quote_identifier(table_name)})")
        }
        target_columns = set(metadata.tables[table_name].columns.keys())
        if source_columns != target_columns:
            raise RuntimeError(f"SQLite and Supabase columns differ for {table_name}.")

    tables = {name: metadata.tables[name] for name in source_tables}
    id_maps: dict[str, dict[str, Any]] = {}
    skipped: dict[str, set[str]] = {name: set() for name in source_tables}
    existing_ids: dict[str, set[str]] = {}
    inserted = Counter()

    with target_engine.connect() as connection:
        transaction = connection.begin()
        try:
            for table_name, table in tables.items():
                primary_keys = list(table.primary_key.columns)
                if len(primary_keys) != 1:
                    raise RuntimeError(f"Expected a single primary key for {table_name}.")
                primary_key = primary_keys[0].name
                source_rows = rows_by_table[table_name]
                id_maps[table_name] = {
                    normalize_id(row[primary_key]): row[primary_key] for row in source_rows
                }
                existing_ids[table_name] = {
                    normalize_id(value)
                    for value in connection.execute(select(table.c[primary_key])).scalars()
                }
                skipped[table_name].update(
                    normalize_id(row[primary_key])
                    for row in source_rows
                    if normalize_id(row[primary_key]) in existing_ids[table_name]
                )

            map_existing_natural_keys(connection, tables, rows_by_table, id_maps, skipped)

            for table in metadata.sorted_tables:
                table_name = table.name
                if table_name not in tables or table_name in SKIP_TABLES:
                    continue
                primary_key = next(iter(table.primary_key.columns)).name
                for source_row in rows_by_table[table_name]:
                    source_id_key = normalize_id(source_row[primary_key])
                    if source_id_key in skipped[table_name]:
                        continue

                    row = dict(source_row)
                    for foreign_key in table.foreign_keys:
                        column_name = foreign_key.parent.name
                        value = row.get(column_name)
                        if value is None:
                            continue
                        parent_table = foreign_key.column.table.name
                        parent_key = normalize_id(value)
                        mapped = id_maps.get(parent_table, {}).get(parent_key)
                        if mapped is None:
                            if parent_key not in existing_ids.get(parent_table, set()):
                                raise RuntimeError(
                                    f"Unmapped foreign key from {table_name}.{column_name}; refusing to import orphan data."
                                )
                        else:
                            row[column_name] = mapped

                    converted = {
                        column_name: convert_value(value, table.c[column_name])
                        for column_name, value in row.items()
                    }
                    connection.execute(insert(table).values(**converted))
                    inserted[table_name] += 1

            if apply_changes:
                transaction.commit()
            else:
                transaction.rollback()
        except Exception:
            transaction.rollback()
            raise
        finally:
            source.close()
            target_engine.dispose()

    skipped_counts = {
        name: len(values)
        for name, values in skipped.items()
        if values
    }
    omitted_tokens = len(rows_by_table.get("student_qr_tokens", []))
    mode = "COMMITTED" if apply_changes else "DRY RUN (rolled back)"
    print(mode)
    print("Rows inserted by table:", dict(sorted(inserted.items())))
    print("Existing rows reused by table:", dict(sorted(skipped_counts.items())))
    print(f"Expired/short-lived QR token rows omitted: {omitted_tokens}")
    print("Auth action token rows omitted: not migrated (single-use credentials).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Commit the migration; default is dry-run only.")
    parser.add_argument("--source", type=Path, default=Path("amcms.db"), help="Source SQLite database path.")
    arguments = parser.parse_args()
    migrate(arguments.apply, arguments.source.resolve())