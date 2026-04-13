from pydantic import BaseModel


class AuthContext(BaseModel):
    user_id: str
    role: str
    business_id: str
    business_type: str  # "marketing", "ecommerce", or "crm"


class ExecuteGoalRequest(BaseModel):
    goal: str
    auth: AuthContext
    dry_run: bool = False
