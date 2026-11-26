from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

class ChartSuggestion(BaseModel):
    type: str = Field(..., example="bar", description="Recommended chart type: bar, line, pie, area, or table")
    x_axis: Optional[str] = Field(None, example="product_name", description="Column for X-axis / categories")
    y_axis: Optional[str] = Field(None, example="total_revenue", description="Column for Y-axis / values")

class LLMSQLGenerationResult(BaseModel):
    success: bool = Field(..., example=True)
    sql: str = Field(..., example="SELECT product_name, SUM(quantity * unit_price) AS total_revenue FROM ...")
    explanation: str = Field(..., example="Calculates revenue per product by summing item price multiplied by quantity.")
    chart_suggestion: Optional[ChartSuggestion] = None
    needs_clarification: bool = Field(False, example=False)
    clarification_question: Optional[str] = Field(None, example=None)

class ConversationTurn(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    sql: str = Field("", max_length=4000)


class NaturalQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000, example="Show the top 5 products based on total revenue.")
    history: List[ConversationTurn] = Field(default_factory=list, max_length=10)

class NaturalQueryResponse(BaseModel):
    success: bool = Field(..., example=True)
    question: str = Field(..., example="Show the top 5 products based on total revenue.")
    sql: str = Field(..., example="SELECT p.product_name, SUM(oi.quantity * oi.unit_price) AS total_revenue ...")
    explanation: str = Field(..., example="Calculates total revenue per product and returns top 5.")
    columns: List[str] = Field(default_factory=list, example=["product_name", "total_revenue"])
    rows: List[Dict[str, Any]] = Field(default_factory=list, example=[{"product_name": "MacBook Pro", "total_revenue": 4748.0}])
    row_count: int = Field(0, example=1)
    execution_time_ms: int = Field(0, example=14)
    chart_suggestion: Optional[ChartSuggestion] = None
    needs_clarification: bool = Field(False, example=False)
    clarification_question: Optional[str] = None
