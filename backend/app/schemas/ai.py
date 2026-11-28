from pydantic import BaseModel


class AskSentinelRequest(BaseModel):
    question: str


class AskSentinelResponse(BaseModel):
    summary: str
    possible_cause: str
    recommended_steps: list[str]
    evidence: dict
    source: str  # "ai" | "fallback_rule_engine" | "ai_error"
    ai_configured: bool
