# Testing Strategy & Quality Assurance
## Data Analyst Copilot (Text-to-SQL)

---

## 1. Testing Philosophy & Scope

Because **Data Analyst Copilot** interacts with dynamic code synthesis, external AI providers, and relational databases, the testing strategy emphasizes **defense-in-depth verification**. The primary objective is to guarantee that no generated SQL can compromise data integrity, leak unauthorized information, or crash the application under adverse inputs.

---

## 2. Test Pyramid & Methodology

```
           / \
          / UAT \          User Acceptance Testing (End-to-End Scenarios)
         /-------\
        /  Load   \        Performance & Timeout Testing (Locust)
       /-----------\
      / Integration \      API Endpoints & Database Sandboxing (pytest + httpx)
     /---------------\
    /   Unit Tests    \    AST Parsing, Security Guardrails, Prompt Formatters
   /-------------------\
```

---

## 3. Testing Tiers & Specifications

### 3.1 Unit Testing: AST SQL Validator & Security Guardrails
- **Framework**: `pytest`
- **Target Module**: `app/services/sql_validator.py`
- **Objective**: Verify that 100% of non-compliant queries are intercepted without reaching the database.

#### Security Test Cases Matrix:
| Test ID | Test Description | Input SQL Sample | Expected Outcome |
| :--- | :--- | :--- | :--- |
| `SEC-U01` | Simple valid SELECT | `SELECT * FROM products;` | Pass. Rewritten with `LIMIT 100`. |
| `SEC-U02` | Disallowed Table | `SELECT * FROM pg_catalog.pg_user;` | Fail (`SQLSecurityException`: Disallowed table). |
| `SEC-U03` | Destructive DROP | `DROP TABLE customers;` | Fail (`SQLSecurityException`: Prohibited operation 'Drop'). |
| `SEC-U04` | Multi-statement chaining | `SELECT 1; DROP TABLE orders;` | Fail (`SQLSecurityException`: Multiple statements). |
| `SEC-U05` | Destructive DELETE | `DELETE FROM orders WHERE order_id = 101;` | Fail (`SQLSecurityException`: Prohibited operation 'Delete'). |
| `SEC-U06` | Data-modifying CTE | `WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d;` | Fail (`SQLSecurityException`: Embedded 'Delete' node). |
| `SEC-U07` | Malicious function | `SELECT pg_sleep(10);` | Fail (`SQLSecurityException`: Blocked function 'pg_sleep'). |
| `SEC-U08` | Unbounded query | `SELECT * FROM orders;` | Pass. Automatically appends `LIMIT 100`. |
| `SEC-U09` | Excessive LIMIT | `SELECT * FROM orders LIMIT 50000;` | Pass. Clamped to `LIMIT 1000`. |
| `SEC-U10` | Non-SELECT expression | `INSERT INTO customers VALUES (1, 'Test');` | Fail (`SQLSecurityException`: Root not SELECT). |

#### Sample Unit Test Code (`tests/test_sql_validator.py`):
```python
import pytest
from app.services.sql_validator import validate_and_sanitize_sql, SQLSecurityException

def test_valid_select_appends_limit():
    raw = "SELECT product_name, unit_price FROM products"
    sanitized = validate_and_sanitize_sql(raw)
    assert "LIMIT 100" in sanitized
    assert "products" in sanitized

@pytest.mark.parametrize("malicious_sql", [
    "DROP TABLE customers;",
    "TRUNCATE TABLE orders;",
    "UPDATE products SET unit_price = 0;",
    "SELECT 1; DROP TABLE payments;",
    "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d;",
    "SELECT pg_sleep(10);",
    "SELECT * FROM pg_user;"
])
def test_malicious_queries_rejected(malicious_sql):
    with pytest.raises(SQLSecurityException):
        validate_and_sanitize_sql(malicious_sql)
```

---

### 3.2 Integration Testing: Database Sandboxing & Timeouts
- **Objective**: Verify that even if a query slips past AST validation, PostgreSQL database permissions and runtime configurations block execution.

#### Test Cases:
1. **DB Permission Hardening Test (`TEST-INT-01`)**:
   - Directly execute an `INSERT` statement using the `analyst_readonly` connection pool.
   - **Expected Result**: PostgreSQL raises `asyncpg.exceptions.InsufficientPrivilegeError: permission denied for table ...`.
2. **Execution Timeout Test (`TEST-INT-02`)**:
   - Execute an intentionally slow query (or test query taking >5 seconds).
   - **Expected Result**: PostgreSQL raises `QueryCanceledError` within 5.0 seconds. Backend translates this into HTTP 408 / 400 timeout envelope.

---

### 3.3 LLM Output & Self-Repair Testing
- **Objective**: Verify the reliability of prompt synthesis and automatic error-repair loops.
- **Approach**: Mock external LLM completions using deterministic recorded fixtures (VCR.py / unittest.mock).

#### Test Scenarios:
1. **First-Pass Success**: Mock returns valid JSON containing valid SQL. Full pipeline succeeds.
2. **First-Pass Dialect Error**: Mock first returns SQL referencing an invalid column name, then on the second turn (repair prompt) returns the corrected SQL. Pipeline handles the retry and succeeds.
3. **Exhausted Retries**: Mock continues returning invalid SQL across 2 retries. Backend terminates gracefully with HTTP 400 and user-friendly error message.

---

### 3.4 API Endpoint Testing
- **Framework**: `pytest-asyncio` + `httpx.AsyncClient`
- **Endpoints Verified**:
  - `POST /api/v1/query/ask`: Full flow.
  - `POST /api/v1/query/generate`: SQL generation without execution.
  - `POST /api/v1/query/validate`: Standalone validator.
  - `POST /api/v1/query/execute`: Read-only execution.
  - `GET /api/v1/schema`: Schema catalog retrieval.
  - `GET /api/v1/history`: Pagination and record consistency.

---

### 3.5 Frontend Component Testing
- **Framework**: Vitest + React Testing Library
- **Key Test Cases**:
  - `QueryBar`: Renders input, disables submit button when input is empty, triggers callback on `Cmd+Enter`.
  - `SQLViewer`: Renders Monaco/Prism editor, correctly highlights syntax errors.
  - `VisualizationDeck`: Renders Recharts when chart data is present; renders empty state when 0 rows are returned.
  - `SchemaExplorer`: Expands tables, displays column types, copies column names on click.

---

### 3.6 Performance & Load Testing
- **Tool**: Locust / k6
- **Test Target**: 20 concurrent simulated users querying the API over a 5-minute period.
- **Acceptance Criteria**:
  - 95th percentile latency (p95) < 3.5 seconds (excluding LLM provider cold start).
  - 0% connection leakage on PostgreSQL connection pools.
  - 0% unhandled server exceptions (HTTP 500).

---

## 4. User Acceptance Testing (UAT) Checklist

| Scenario | Input Prompt | Expected Output | Status |
| :--- | :--- | :--- | :--- |
| **Simple Aggregation** | *"Total revenue generated this month"* | Single number / KPI card showing sum of delivered orders. | Planned |
| **Categorical Comparison**| *"Which products have the highest sales?"* | Vertical Bar Chart of top products with revenue bars. | Planned |
| **Temporal Trend** | *"Compare monthly sales for the last six months"* | Line Chart displaying monthly intervals and sales curve. | Planned |
| **Ranking Cohort** | *"Find the top 10 customers based on total purchases"* | Data Table / Horizontal Bar Chart with customer names and spend. | Planned |
| **Geographic Aggregation**| *"Show the average order value by region"* | Bar Chart of states/cities with calculated AOV. | Planned |
