from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict


# 업로드 결과 전송
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    status: Literal["processing", "ready", "failed"]
    chunk_count: int
    sections: list[str]
    fail_reason: str | None
    created_at: datetime