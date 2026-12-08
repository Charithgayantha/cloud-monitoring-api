from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Status = Literal['healthy', 'unhealthy', 'degraded']

class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    status: Status = 'healthy'

class ServiceUpdate(BaseModel):
    status: Status

class ServiceResponse(ServiceCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)
