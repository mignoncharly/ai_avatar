from pydantic import BaseModel, Field


class ScriptGenerateRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=500)
    language: str = Field(default="English", min_length=2, max_length=50)
    template: str | None = Field(default=None, max_length=5000)


class ScriptGenerateResponse(BaseModel):
    script: str
