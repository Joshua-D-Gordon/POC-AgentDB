from __future__ import annotations

import os

from app.models.requests import AuthContext

_schema_cache: str | None = None


def _load_schema() -> str:
    global _schema_cache
    if _schema_cache is not None:
        return _schema_cache

    # Walk up from app/ to find the supabase migrations directory
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    migrations_dir = os.path.join(base, "..", "supabase", "migrations")

    parts = []
    if os.path.isdir(migrations_dir):
        for f in sorted(os.listdir(migrations_dir)):
            if f.endswith(".sql"):
                with open(os.path.join(migrations_dir, f)) as fh:
                    parts.append(fh.read())

    _schema_cache = "\n".join(parts) if parts else "(no schema found)"
    return _schema_cache


def build_system_prompt(auth: AuthContext) -> str:
    schema_sql = _load_schema()

    return f"""\
You are an execution agent for a multi-business platform.
You can read and write to the database using the provided tools (db_read, db_write, db_update).

## Database Schema
The following SQL defines all tables and seed data:

```sql
{schema_sql}
```

## Your context
- business_id: {auth.business_id}
- business_type: {auth.business_type}
- role: {auth.role}
- user_id: {auth.user_id}

## Instructions
- Use the schema above to understand what tables and columns exist.
- Always put column values inside the "data" field for db_write and db_update.
- Do NOT set id, created_at, or other auto-generated columns — the database handles those.
- Do NOT set business_id — it is injected automatically.
- Look up existing data before creating records to avoid duplicates.
- Execute the user's goal with the minimum necessary steps.
- When done, respond with a short summary of what you accomplished (no tool call)."""
