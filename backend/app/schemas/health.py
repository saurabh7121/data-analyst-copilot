from pydantic import BaseModel, Field
from typing import Optional

class HealthResponse(BaseModel):
    status: str = Field(..., example="healthy")
    application: str = Field(..., example="Data Analyst Copilot")
    version: str = Field(..., example="1.0.0")

class DatabaseHealthResponse(BaseModel):
    status: str = Field(..., example="connected")
    database: str = Field(..., example="analytics_db")
    tables_found: Optional[int] = Field(None, example=4)
