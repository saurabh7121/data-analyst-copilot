from pydantic import BaseModel, Field
from typing import List, Any, Dict, Optional

class QueryRequest(BaseModel):
    sql: str = Field(..., example="SELECT product_name, price FROM products LIMIT 5;")

class QueryResponse(BaseModel):
    success: bool = Field(..., example=True)
    columns: List[str] = Field(..., example=["product_name", "price"])
    rows: List[Dict[str, Any]] = Field(..., example=[{"product_name": "MacBook Pro", "price": 2499.00}])
    row_count: int = Field(..., example=1)
    execution_time_ms: int = Field(..., example=8)

class APIErrorResponse(BaseModel):
    success: bool = Field(False, example=False)
    error_code: str = Field(..., example="QUERY_EXECUTION_ERROR")
    message: str = Field(..., example="Syntax error in SQL statement.")
    details: Optional[Any] = None
