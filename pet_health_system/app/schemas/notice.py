from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class NoticeIn(BaseModel):
    title: str
    content: str
    status: int = 1


class NoticeOut(NoticeIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    publisher_id: int
    create_time: Optional[datetime] = None
