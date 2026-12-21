"""Tool-result provenance — single structure authority.

Every conclusion carries source, timestamp, uncertainty. Validation
via pydantic (declared mature core); unknown fields rejected so
provenance cannot silently drift into a second shape.
"""
from __future__ import annotations
import time
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Provenance(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str
    retrieved_at: float = Field(default_factory=time.time)
    uncertainty: float = Field(ge=0.0, le=1.0)
    tool: str = ""
    space_id: str = ""

    @field_validator("source")
    @classmethod
    def _source_nonempty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("provenance source required")
        return v


def attach(result: dict, source: str, uncertainty: float,
           tool: str = "", space_id: str = "") -> dict:
    p = Provenance(source=source, uncertainty=uncertainty,
                   tool=tool, space_id=space_id)
    return {**result, "provenance": p.model_dump()}
