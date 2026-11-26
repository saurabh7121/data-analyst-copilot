# AI and LLM Design Specification
## Data Analyst Copilot (Text-to-SQL)

---

## 1. LLM Integration Architecture & Strategy

The AI tier functions as an intelligent code synthesis and analytical summarization engine. To guarantee operational reliability and security:
- **No Direct Execution**: The LLM output is strictly text/JSON; it has zero direct access to database sockets.
- **Provider-Agnostic Interface**: An abstract base class (`BaseLLMProvider`) decouples application business logic from vendor-specific SDK implementations.
- **Structured Outputs**: All prompt completions are requested with JSON schema enforcement (OpenAI Structured Outputs / Gemini JSON Mode).

```mermaid
graph LR
    UserQuery["User Natural Question"] --> SchemaPruner["Schema Introspector & Pruner"]
    SchemaPruner --> PromptAssembler["Prompt Assembler & Few-Shot Injector"]
    PromptAssembler --> LLMAdapter["LLM Adapter (OpenAI / Gemini)"]
    LLMAdapter --> JSONParser["JSON Validator & Sanitizer"]
    JSONParser --> SQLASTValidator["AST Guardrail (sqlglot)"]
```

---

## 2. Model Selection & Comparison Matrix

| Provider | Primary Recommended Model | Fallback / Economy Model | Context Window | Best Suited For |
| :--- | :--- | :--- | :--- | :--- |
| **Groq (Free Tier)** | `llama-3.3-70b-versatile` | `llama-3.1-8b-instant` | 128k tokens | **Ultra-fast (<500ms) inference, generous free tier, OpenAI-compatible API** |
| **Google Gemini** | `gemini-1.5-pro` | `gemini-1.5-flash` | 1M+ tokens | Large database schemas with dozens of tables, cost-efficient analysis |
| **OpenAI** | `gpt-4o` | `gpt-4o-mini` | 128k tokens | High-precision multi-table joins, complex CTEs, zero-shot accuracy |

### Selection Strategy
- **Free / Budget Development Mode**: **Groq** (`llama-3.3-70b-versatile`) provides near GPT-4 level SQL synthesis performance with zero API cost and ultra-low latency.
- **Default Production Mode**: `gpt-4o-mini`, `gemini-1.5-flash`, or `llama-3.3-70b-versatile` for high-speed, cost-effective standard SQL generation (<1.5s latency).
- **Complex Query Escalation**: Automatically escalates to `gpt-4o` or `gemini-1.5-pro` if a query requires more than 3 table joins or after a first-pass syntax retry.

---

## 3. Schema-Aware Prompting Strategy

Feeding an entire database dump into an LLM prompt increases token costs and causes hallucination of non-existent fields. The system implements **dynamic schema pruning**:

1. **Introspection Cache**: Tables, column names, foreign keys, and column comments are fetched from PostgreSQL `information_schema` and cached.
2. **Schema Compactor**: Formats the schema into a concise, DDL-like representation containing only relevant analytical tables:

```sql
-- Analytical Schema Representation injected into System Prompt:
customers(customer_id PK, first_name, last_name, email, city, state, country, customer_segment)
categories(category_id PK, category_name, parent_category_id FK->categories.category_id)
products(product_id PK, product_name, sku, category_id FK->categories.category_id, unit_price, cost_price, stock_quantity)
orders(order_id PK, customer_id FK->customers.customer_id, order_date, order_status, total_amount, shipping_amount, discount_amount, shipping_city, shipping_state)
order_items(order_item_id PK, order_id FK->orders.order_id, product_id FK->products.product_id, quantity, unit_price, discount, total_price)
payments(payment_id PK, order_id FK->orders.order_id, payment_date, amount, payment_method, payment_status)
```

---

## 4. System Prompt Design & Template

### 4.1 Master SQL Generation Prompt
```markdown
You are an expert PostgreSQL Data Analyst and Database Engineer.
Your task is to convert natural language business questions into precise, ANSI-compliant PostgreSQL queries based strictly on the provided database schema.

### DATABASE SCHEMA:
{schema_ddl}

### CRITICAL RULES:
1. Generate READ-ONLY PostgreSQL SELECT queries ONLY.
2. Under NO circumstance generate INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, or multi-statement queries.
3. Use proper PostgreSQL dialect features (e.g., DATE_TRUNC('month', ...), CURRENT_DATE, ILIKE).
4. Always qualify column names with table aliases to prevent ambiguity in JOINs.
5. In aggregations, include all non-aggregated SELECT columns in the GROUP BY clause.
6. Unless the user explicitly requests all rows or a different limit, append LIMIT 100.
7. Return your response in STRICT JSON format matching the schema below.

### RESPONSE JSON FORMAT:
{
  "sql": "SELECT ...",
  "explanation": "Clear, non-technical explanation of how the query answers the question.",
  "recommended_chart": "bar" | "line" | "pie" | "area" | "table",
  "xAxisKey": "column_for_x_axis",
  "yAxisKeys": ["column_for_y_axis"]
}
```

---

## 5. In-Context Few-Shot Examples

Providing verified query pairs anchors model behavior and guarantees consistent dialect formatting:

### Few-Shot Example 1: Temporal Trend (Line Chart)
- **User Question:** *"Compare our total monthly sales for the last 6 months."*
- **Model Output:**
```json
{
  "sql": "SELECT DATE_TRUNC('month', order_date) AS order_month, SUM(total_amount) AS monthly_sales FROM orders WHERE order_date >= CURRENT_DATE - INTERVAL '6 months' AND order_status != 'Cancelled' GROUP BY order_month ORDER BY order_month ASC LIMIT 100;",
  "explanation": "Aggregates completed sales by month across the trailing 6 months.",
  "recommended_chart": "line",
  "xAxisKey": "order_month",
  "yAxisKeys": ["monthly_sales"]
}
```

### Few-Shot Example 2: Multi-Table Aggregation (Bar Chart)
- **User Question:** *"Which product categories have generated the most revenue?"*
- **Model Output:**
```json
{
  "sql": "SELECT c.category_name, SUM(oi.total_price) AS category_revenue FROM categories c JOIN products p ON c.category_id = p.category_id JOIN order_items oi ON p.product_id = oi.product_id JOIN orders o ON oi.order_id = o.order_id WHERE o.order_status = 'Delivered' GROUP BY c.category_name ORDER BY category_revenue DESC LIMIT 10;",
  "explanation": "Sums total prices of delivered order items grouped by category name, ordered from highest to lowest revenue.",
  "recommended_chart": "bar",
  "xAxisKey": "category_name",
  "yAxisKeys": ["category_revenue"]
}
```

### Few-Shot Example 3: Customer Cohort / Ranking (Table / Bar Chart)
- **User Question:** *"Find our top 10 customers based on total spend."*
- **Model Output:**
```json
{
  "sql": "SELECT c.customer_id, c.first_name || ' ' || c.last_name AS customer_name, c.email, c.customer_segment, SUM(o.total_amount) AS total_spent FROM customers c JOIN orders o ON c.customer_id = o.customer_id WHERE o.order_status != 'Cancelled' GROUP BY c.customer_id, customer_name, c.email, c.customer_segment ORDER BY total_spent DESC LIMIT 10;",
  "explanation": "Identifies the 10 highest-spending customers by aggregating their non-cancelled orders.",
  "recommended_chart": "bar",
  "xAxisKey": "customer_name",
  "yAxisKeys": ["total_spent"]
}
```

---

## 6. Handling Ambiguity & Hallucination Prevention

### Ambiguity Resolution Strategy
- **Standard Business Presumptions**: When a user asks for *"sales"* or *"revenue"*, the prompt instructs the model to filter out cancelled orders (`order_status != 'Cancelled'`).
- **Date Handling**: If the user asks for *"this month"*, the prompt instructs the model to anchor against PostgreSQL `DATE_TRUNC('month', CURRENT_DATE)`.
- **Confidence Scoring**: If an input question is too vague (e.g., *"Show me the stats"*), the model returns a response with `"recommended_chart": "table"` and requests clarification within the `explanation` field.

### Hallucination Prevention Guardrails
1. **Schema Grounding**: The prompt contains an explicit directive: *"Use ONLY tables and columns listed in the schema. Do not invent columns like `discount_pct` or `profit_margin` if not explicitly present."*
2. **Column Extraction Check**: The AST validation step checks every extracted column against the actual column registry of that table.

---

## 7. Self-Repair & SQL Error-Correction Loop

When a generated SQL statement fails PostgreSQL syntax checking or AST validation, the system initiates an automated self-repair loop:

```mermaid
sequenceDiagram
    autonumber
    participant App as Orchestrator Service
    participant LLM as LLM Provider
    participant DB as PostgreSQL Sandbox

    App->>LLM: Generate SQL for Question
    LLM-->>App: Generated SQL: SELECT product_id, sum(revenue) FROM products ...
    App->>DB: Dry-run / AST Parse
    DB-->>App: ERROR: column "revenue" does not exist in table "products"
    
    Note over App: Attempt 1 Failed. Assemble Repair Prompt.
    App->>LLM: REPAIR PROMPT: "Your previous query failed with: 'column revenue does not exist'. Valid columns for 'products' are: [product_id, product_name, unit_price, cost_price]. Please correct."
    LLM-->>App: Corrected SQL: SELECT product_id, SUM(unit_price * stock_quantity) ...
    App->>DB: Re-verify AST & Execute
    DB-->>App: Success (Execution complete)
```

---

## 8. Result Summarization Prompt

Once the query completes and returns rows, the system feeds the question and a sample of the results (up to 10 rows) into a lightweight summarization prompt:

```markdown
You are a senior business intelligence analyst.
Summarize the following analytical finding into 2 concise, executive-level sentences.
Highlight peak values, comparisons, or significant percentages.

User Question: "{question}"
Query Result Sample:
{result_sample_json}

Summary:
```

---

## 9. Cost & Token Optimization Strategy

1. **Short-Lived Prompt Caching**: Take advantage of OpenAI and Gemini prompt caching for static schema DDL.
2. **Few-Shot Dynamic Pruning**: Include only 2 relevant few-shot examples per query category instead of large static lists.
3. **Model Tiering**: Use `gpt-4o-mini` or `gemini-1.5-flash` for initial generation; escalate to `gpt-4o` only upon self-repair failure.
4. **Result Truncation for Summarization**: When summarizing datasets with hundreds of rows, pass only summary statistics (min, max, mean, top 3 rows) rather than the entire raw payload.
