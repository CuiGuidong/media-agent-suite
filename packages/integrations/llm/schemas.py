from pydantic import BaseModel


class LLMGenerateRequest(BaseModel):
    prompt: str
    purpose: str | None = None


class LLMGenerateResponse(BaseModel):
    text: str
    model: str | None = None
