from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict

class ColumnInfo(BaseModel):
    column_name: str
    data_type: str
    is_nullable: bool
    is_primary_key: bool
    default: Optional[str] = None

class ForeignKeyInfo(BaseModel):
    column: str
    foreign_table: str
    foreign_column: str

class TableDetail(BaseModel):
    table_name: str
    columns: List[ColumnInfo]
    primary_keys: List[str]
    foreign_keys: List[ForeignKeyInfo]

class DatabaseSchemaResponse(BaseModel):
    database: str
    tables_count: int
    tables: List[TableDetail]


class DatabaseConnectRequest(BaseModel):
    host: str = Field(..., min_length=1, max_length=255, example="localhost")
    port: int = Field(5432, ge=1, le=65535)
    database: str = Field(..., min_length=1, max_length=128, example="company_analytics")
    username: str = Field(..., min_length=1, max_length=128, example="readonly_user")
    password: str = Field(..., min_length=1, max_length=255)
