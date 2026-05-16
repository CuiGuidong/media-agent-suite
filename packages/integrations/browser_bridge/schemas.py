from typing import Any
from pydantic import BaseModel, Field


class BridgeResponse(BaseModel):
    ok: bool = True
    data: dict[str, Any] = Field(default_factory=dict)
    raw: dict[str, Any] = Field(default_factory=dict)


class WorkflowRequest(BaseModel):
    site: str
    workflow: str
    params: dict[str, Any] = Field(default_factory=dict)
