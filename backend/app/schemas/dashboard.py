from pydantic import BaseModel


class DashboardSummary(BaseModel):
    plan: str
    credits_balance: int
    avatar_count: int
    video_count: int
    recent_jobs: list[dict[str, str]]
    subscription_status: str
