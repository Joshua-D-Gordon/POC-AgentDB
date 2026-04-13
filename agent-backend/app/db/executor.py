from __future__ import annotations

from typing import Any

from app.db.client import get_supabase


def db_read(table: str, filters: dict[str, Any] | None = None) -> dict[str, Any]:
    client = get_supabase()
    query = client.table(table).select("*")
    for col, val in (filters or {}).items():
        query = query.eq(col, val)
    result = query.execute()
    return {"rows": result.data, "count": len(result.data)}


def db_write(table: str, data: dict[str, Any]) -> dict[str, Any]:
    client = get_supabase()
    result = client.table(table).insert(data).execute()
    return {"created": result.data[0]}


def db_update(table: str, row_id: str, data: dict[str, Any]) -> dict[str, Any]:
    client = get_supabase()
    result = client.table(table).update(data).eq("id", row_id).execute()
    if not result.data:
        raise ValueError(f"No row found with id {row_id} in {table}")
    return {"updated": result.data[0]}
