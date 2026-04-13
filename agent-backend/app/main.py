from fastapi import FastAPI, HTTPException

from app.agent.loop import execute_goal
from app.db.client import get_supabase
from app.models.requests import ExecuteGoalRequest
from app.models.responses import ExecutionResult

app = FastAPI(title="Agent-Native Backend Runtime", version="0.1.0")


@app.post("/execute_goal", response_model=ExecutionResult)
def handle_execute_goal(req: ExecuteGoalRequest):
    result = execute_goal(goal=req.goal, auth=req.auth, dry_run=req.dry_run)
    return result


@app.get("/runs/{run_id}")
def get_run(run_id: str):
    client = get_supabase()
    result = client.table("audit_logs").select("*").eq("run_id", run_id).order("step_number").execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run_id": run_id, "steps": result.data}


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/info")
def info():
    return {"status": "ok"}