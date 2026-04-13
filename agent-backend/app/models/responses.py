from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel


class AuditEntry(BaseModel):
    run_id: UUID
    step_number: int
    thought: str | None = None
    action_type: str
    action_payload: dict[str, Any] | None = None
    guardrail_result: str
    guardrail_details: str | None = None
    execution_result: dict[str, Any] | None = None
    dry_run: bool = False


class ExecutionResult(BaseModel):
    run_id: UUID
    success: bool
    summary: str | None = None
    steps: list[AuditEntry]
