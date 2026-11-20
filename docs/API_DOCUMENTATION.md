# REST API Documentation
## Data Analyst Copilot (Text-to-SQL)

**API Version:** v1  
**Base URL:** `http://localhost:8000/api/v1` (or `https://api.yourdomain.com/api/v1`)  
**Format:** `application/json`  
**Authentication:** Optional Bearer JWT (configurable via `AUTH_REQUIRED=true`)

---

## 1. Overview & Response Standards

The Data Analyst Copilot API provides a set of endpoints for submitting natural-language queries, generating and validating SQL, executing queries securely, retrieving database schemas, and reviewing query history.

### Standard Response Envelope
All successful responses return HTTP `200 OK` (or `201 Created`) with a consistent structure:
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation completed successfully",
  "meta": {
    "timestamp": "2026-11-20T16:00:00Z",
    "request_id": "req-9a8b7c6d"
  }
}
```

### Standard Error Envelope
All error responses return standard HTTP error codes (`400`, `401`, `403`, `404`, `422`, `500`) with details:
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_SECURITY_ERROR",
    "message": "Query rejected: Root expression must be a SELECT statement.",
    "details": null
  },
  "meta": {
    "timestamp": "2026-11-20T16:00:00Z",
    "request_id": "req-9a8b7c6d"
  }
}
```

---

## 2. API Endpoints Summary

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/query/ask` | Full pipeline: Question -> SQL -> Validate -> Execute -> Chart -> Insight | Optional |
| `POST` | `/api/v1/query/generate` | Generates SQL from a natural language question (without executing) | Optional |
| `POST` | `/api/v1/query/validate` | Validates a SQL statement through the AST guardrail pipeline | None |
| `POST` | `/api/v1/query/execute` | Executes an approved/validated SQL statement on read-only DB | Optional |
| `GET` | `/api/v1/schema` | Retrieves the introspected database schema and column metadata | Optional |
| `GET` | `/api/v1/history` | Retrieves paginated query execution history and logs | Optional |
| `GET` | `/api/v1/history/{history_id}` | Retrieves details of a specific execution log | Optional |
| `GET` | `/api/v1/health` | Health check endpoint for container probes | None |

---

## 3. Detailed Endpoint Specifications

### 3.1 Full Pipeline Query: `/api/v1/query/ask`
Submits a natural-language question, generates the SQL, validates it, executes it against PostgreSQL, formats the visualization configuration, and summarizes the findings.

- **HTTP Method:** `POST`
- **Headers:** `Content-Type: application/json`

#### Request Body
```json
{
  "question": "Show the top 5 products by total revenue generated",
  "chart_preference": "auto"
}
```
*Parameters:*
- `question` (string, required): Plain English inquiry (1-1000 characters).
- `chart_preference` (string, optional): One of `"auto"`, `"bar"`, `"line"`, `"pie"`, `"area"`, `"table"`. Default: `"auto"`.

#### Response Example (`200 OK`)
```json
{
  "success": true,
  "data": {
    "question": "Show the top 5 products by total revenue generated",
    "sql": "SELECT p.product_name, SUM(oi.total_price) AS total_revenue FROM products p JOIN order_items oi ON p.product_id = oi.product_id GROUP BY p.product_name ORDER BY total_revenue DESC LIMIT 5;",
    "explanation": "Calculates total revenue by summing order item totals for each product, sorted descending to highlight the top 5 earners.",
    "columns": ["product_name", "total_revenue"],
    "records": [
      { "product_name": "MacBook Pro 16-inch", "total_revenue": 4748.00 },
      { "product_name": "Breville Barista Touch Espresso", "total_revenue": 949.00 },
      { "product_name": "Sony WH-1000XM5 Headphones", "total_revenue": 778.00 },
      { "product_name": "Dyson V15 Cordless Vacuum", "total_revenue": 749.00 },
      { "product_name": "Dell UltraSharp 27 4K Monitor", "total_revenue": 649.00 }
    ],
    "row_count": 5,
    "execution_time_ms": 14,
    "chart": {
      "type": "bar",
      "xAxisKey": "product_name",
      "yAxisKeys": ["total_revenue"],
      "title": "Top 5 Products by Total Revenue",
      "colors": ["#3b82f6"]
    },
    "insight": "MacBook Pro 16-inch is by far the highest revenue driver ($4,748.00), accounting for over 60% of top-product sales."
  },
  "message": "Query processed successfully",
  "meta": {
    "timestamp": "2026-11-20T16:05:00Z",
    "request_id": "req-c1a44e99"
  }
}
```

---

### 3.2 SQL Generation Only: `/api/v1/query/generate`
Generates a SQL query and plain-English explanation without executing it.

- **HTTP Method:** `POST`

#### Request Body
```json
{
  "question": "Compare monthly revenue for the last 6 months"
}
```

#### Response Example (`200 OK`)
```json
{
  "success": true,
  "data": {
    "question": "Compare monthly revenue for the last 6 months",
    "sql": "SELECT DATE_TRUNC('month', order_date) AS month, SUM(total_amount) AS monthly_revenue FROM orders WHERE order_date >= CURRENT_DATE - INTERVAL '6 months' GROUP BY month ORDER BY month ASC LIMIT 100;",
    "explanation": "Groups orders by calendar month over the trailing 6-month interval and computes cumulative order totals.",
    "recommended_chart": "line"
  },
  "meta": { "timestamp": "2026-11-20T16:06:00Z", "request_id": "req-b28f7d11" }
}
```

---

### 3.3 SQL Guardrail Validation: `/api/v1/query/validate`
Validates an arbitrary SQL query through the AST security pipeline.

- **HTTP Method:** `POST`

#### Request Body
```json
{
  "sql": "SELECT customer_id, total_amount FROM orders WHERE total_amount > 1000 LIMIT 50;"
}
```

#### Response Example (`200 OK` - Valid)
```json
{
  "success": true,
  "data": {
    "is_valid": true,
    "sanitized_sql": "SELECT customer_id, total_amount FROM orders WHERE total_amount > 1000 LIMIT 50;",
    "tables_accessed": ["orders"],
    "statements_count": 1,
    "has_limit": true
  }
}
```

#### Response Example (`400 Bad Request` - Rejected by Guardrails)
```json
{
  "success": false,
  "error": {
    "code": "SECURITY_VIOLATION",
    "message": "Query rejected: Detected prohibited operation 'Drop' or non-SELECT expression.",
    "details": {
      "prohibited_node": "Drop",
      "offending_fragment": "DROP TABLE customers"
    }
  }
}
```

---

### 3.4 Direct Read-Only Execution: `/api/v1/query/execute`
Executes pre-validated or user-edited SQL on PostgreSQL. Enforces statement timeouts and auto-limit bounds.

- **HTTP Method:** `POST`

#### Request Body
```json
{
  "sql": "SELECT customer_segment, COUNT(*) AS count FROM customers GROUP BY customer_segment;",
  "limit": 100
}
```

#### Response Example (`200 OK`)
```json
{
  "success": true,
  "data": {
    "columns": ["customer_segment", "count"],
    "records": [
      { "customer_segment": "Consumer", "count": 2 },
      { "customer_segment": "Corporate", "count": 2 },
      { "customer_segment": "Small Business", "count": 1 }
    ],
    "row_count": 3,
    "execution_time_ms": 6
  }
}
```

---

### 3.5 Database Schema Inspection: `/api/v1/schema`
Returns all tables and column metadata currently exposed to the analyst role.

- **HTTP Method:** `GET`

#### Response Example (`200 OK`)
```json
{
  "success": true,
  "data": {
    "tables": [
      {
        "table_name": "customers",
        "columns": [
          { "column_name": "customer_id", "data_type": "integer", "is_nullable": false, "is_primary_key": true },
          { "column_name": "first_name", "data_type": "character varying", "is_nullable": false, "is_primary_key": false },
          { "column_name": "last_name", "data_type": "character varying", "is_nullable": false, "is_primary_key": false },
          { "column_name": "customer_segment", "data_type": "character varying", "is_nullable": false, "is_primary_key": false }
        ],
        "foreign_keys": []
      },
      {
        "table_name": "orders",
        "columns": [
          { "column_name": "order_id", "data_type": "integer", "is_nullable": false, "is_primary_key": true },
          { "column_name": "customer_id", "data_type": "integer", "is_nullable": false, "is_primary_key": false },
          { "column_name": "total_amount", "data_type": "numeric", "is_nullable": false, "is_primary_key": false }
        ],
        "foreign_keys": [
          { "column": "customer_id", "foreign_table": "customers", "foreign_column": "customer_id" }
        ]
      }
    ]
  }
}
```

---

### 3.6 Query History: `/api/v1/history`
Retrieves past user questions, SQL executions, and performance statistics.

- **HTTP Method:** `GET`
- **Query Parameters:**
  - `page` (integer, default: 1): Page number.
  - `page_size` (integer, default: 20, max: 100): Results per page.

#### Response Example (`200 OK`)
```json
{
  "success": true,
  "data": {
    "items": [
      {
        "history_id": "7f8b9c2a-9e4a-4e2a-b5a8-2b8d8e3d8f10",
        "natural_query": "Show the top 5 products by total revenue generated",
        "generated_sql": "SELECT p.product_name, SUM(oi.total_price) ... LIMIT 5;",
        "is_valid": true,
        "execution_time_ms": 14,
        "row_count": 5,
        "chart_type": "bar",
        "created_at": "2026-11-20T16:05:00Z"
      }
    ],
    "pagination": {
      "current_page": 1,
      "page_size": 20,
      "total_items": 42,
      "total_pages": 3
    }
  }
}
```

---

### 3.7 Health Probe: `/api/v1/health`
Kubernetes/Docker health probe verifying database connectivity and API responsiveness.

- **HTTP Method:** `GET`

#### Response Example (`200 OK`)
```json
{
  "status": "healthy",
  "database": "connected",
  "active_llm_provider": "openai",
  "version": "1.0.0"
}
```
