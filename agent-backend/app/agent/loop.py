from __future__ import annotations

import json
from uuid import uuid4, UUID

from openai import OpenAI

from app.agent.prompt import build_system_prompt
from app.agent.tools import TOOL_DEFINITIONS
from app.config import settings
from app.db import executor as db_executor
from app.guardrails.engine import validate
from app.models.requests import AuthContext
from app.models.responses import AuditEntry, ExecutionResult


RESERVED_KEYS = {"table", "id", "filters", "data", "_meta"}


def _extract_data(arguments: dict) -> dict:
    """Merge top-level data fields into the 'data' dict.

    LLMs sometimes put column values at the top level instead of inside 'data'.
    E.g. {"table": "x", "name": "foo", "data": {"business_id": "..."}}
    This merges them so the DB gets {"name": "foo", "business_id": "..."}.
    """
    explicit_data = {k: v for k, v in arguments.get("data", {}).items() if not k.startswith("_")}
    # Grab any top-level keys that aren't reserved tool parameters
    extra = {k: v for k, v in arguments.items() if k not in RESERVED_KEYS and not k.startswith("_")}
    return {**extra, **explicit_data}


def _execute_tool(name: str, arguments: dict) -> dict:
    if name == "db_read":
        args = {k: v for k, v in arguments.items() if not k.startswith("_")}
        return db_executor.db_read(args["table"], args.get("filters"))
    elif name == "db_write":
        data = _extract_data(arguments)
        return db_executor.db_write(arguments["table"], data)
    elif name == "db_update":
        data = _extract_data(arguments)
        return db_executor.db_update(arguments["table"], arguments["id"], data)
    else:
        raise ValueError(f"Unknown tool: {name}")


def execute_goal(goal: str, auth: AuthContext, dry_run: bool = False) -> ExecutionResult:
    run_id = uuid4()
    steps: list[AuditEntry] = []

    client = OpenAI(api_key=settings.openai_api_key)

    system_prompt = build_system_prompt(auth)
    messages: list[dict] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": goal},
    ]

    max_iter = settings.max_agent_iterations
    consecutive_denials = 0
    success = False

    for i in range(max_iter):
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
        )

        assistant_msg = response.choices[0].message
        # Build a serialisable copy for the messages list
        msg_dict: dict = {"role": "assistant", "content": assistant_msg.content or ""}
        if assistant_msg.tool_calls:
            msg_dict["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in assistant_msg.tool_calls
            ]
        messages.append(msg_dict)

        # No tool calls → agent is done
        if not assistant_msg.tool_calls:
            steps.append(
                AuditEntry(
                    run_id=run_id,
                    step_number=i,
                    thought=assistant_msg.content,
                    action_type="goal_complete",
                    guardrail_result="approved",
                    execution_result={"summary": assistant_msg.content},
                    dry_run=dry_run,
                )
            )
            success = True
            break

        # Process each tool call
        for tc in assistant_msg.tool_calls:
            fn_name = tc.function.name
            fn_args = json.loads(tc.function.arguments)
            thought = assistant_msg.content or ""

            # Validate through guardrails
            guardrail = validate(fn_name, fn_args, auth)

            if not guardrail.approved:
                consecutive_denials += 1
                observation = f"DENIED: {guardrail.reason}"
                steps.append(
                    AuditEntry(
                        run_id=run_id,
                        step_number=i,
                        thought=thought,
                        action_type=fn_name,
                        action_payload=fn_args,
                        guardrail_result="denied",
                        guardrail_details=guardrail.reason,
                        dry_run=dry_run,
                    )
                )
                if consecutive_denials >= 3:
                    messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": "DENIED: Too many consecutive denied actions. Please reconsider your approach or complete with what you have."}
                    )
                    continue

            elif dry_run and fn_name != "db_read":
                # Dry-run: reads execute, writes/updates don't
                consecutive_denials = 0
                observation = f"DRY RUN APPROVED: {fn_name} would execute with {json.dumps(fn_args)}"
                steps.append(
                    AuditEntry(
                        run_id=run_id,
                        step_number=i,
                        thought=thought,
                        action_type=fn_name,
                        action_payload=fn_args,
                        guardrail_result="approved",
                        execution_result={"dry_run": True},
                        dry_run=True,
                    )
                )
            else:
                # Execute
                consecutive_denials = 0
                try:
                    result = _execute_tool(fn_name, fn_args)
                    observation = json.dumps(result, default=str)
                    steps.append(
                        AuditEntry(
                            run_id=run_id,
                            step_number=i,
                            thought=thought,
                            action_type=fn_name,
                            action_payload=fn_args,
                            guardrail_result="approved",
                            execution_result=result,
                            dry_run=False,
                        )
                    )
                except Exception as e:
                    observation = f"ERROR: {e}"
                    steps.append(
                        AuditEntry(
                            run_id=run_id,
                            step_number=i,
                            thought=thought,
                            action_type=fn_name,
                            action_payload=fn_args,
                            guardrail_result="approved",
                            guardrail_details=f"Execution error: {e}",
                            dry_run=dry_run,
                        )
                    )

            messages.append({"role": "tool", "tool_call_id": tc.id, "content": observation})
    else:
        # Max iterations reached
        steps.append(
            AuditEntry(
                run_id=run_id,
                step_number=max_iter,
                thought="Max iterations reached",
                action_type="error",
                guardrail_result="n/a",
                execution_result={"error": "max_iterations_exceeded"},
                dry_run=dry_run,
            )
        )

    # Persist audit log
    _persist_audit(steps, auth.business_id)

    summary = None
    for s in reversed(steps):
        if s.action_type == "goal_complete" and s.execution_result:
            summary = s.execution_result.get("summary")
            break

    return ExecutionResult(run_id=run_id, success=success, summary=summary, steps=steps)


def _persist_audit(steps: list[AuditEntry], business_id: str) -> None:
    from app.db.client import get_supabase

    client = get_supabase()
    rows = [
        {
            "run_id": str(s.run_id),
            "business_id": business_id,
            "step_number": s.step_number,
            "thought": s.thought,
            "action_type": s.action_type,
            "action_payload": s.action_payload,
            "guardrail_result": s.guardrail_result,
            "guardrail_details": s.guardrail_details,
            "execution_result": s.execution_result,
            "dry_run": s.dry_run,
        }
        for s in steps
    ]
    if rows:
        client.table("audit_logs").insert(rows).execute()
