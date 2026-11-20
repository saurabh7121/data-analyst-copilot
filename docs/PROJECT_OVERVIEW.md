# Data Analyst Copilot (Text-to-SQL) - Project Overview

## 1. Executive Summary

**Data Analyst Copilot** is an enterprise-grade AI analytics solution designed to bridge the gap between business inquiries and relational databases. By leveraging state-of-the-art Large Language Models (LLMs) paired with schema-aware prompting, rigid AST-based SQL validation, and a read-only PostgreSQL execution sandbox, the application enables non-technical stakeholders to ask questions in natural language and receive verified SQL queries, tabular datasets, interactive data visualizations, and contextual natural-language summaries.

---

## 2. Problem Statement

Modern data-driven organizations face significant bottlenecks in business intelligence (BI) and reporting:

1. **SQL Dependency & Analyst Backlog**: Business stakeholders (product managers, operations leads, marketing directors) depend heavily on data analysts or engineering teams to write SQL for ad-hoc questions. Simple analytical questions often languish in backlog queues for days.
2. **Technical Barrier for Business Users**: Direct SQL query interfaces are inaccessible to non-technical users who do not know relational algebra, dialect nuances (e.g., PostgreSQL date functions, window aggregations), or the exact database schema nomenclature.
3. **Risks of Unconstrained AI**: Naive "text-to-SQL" tools often risk data corruption (accidental `DROP`, `UPDATE`, or `DELETE`), resource exhaustion (cartesian products, queries scanning billions of rows without timeouts), or privacy breaches via SQL injection.
4. **Lack of Interpretability**: Raw SQL results (tables of numbers) frequently lack clear executive interpretation, trends highlight, or immediate visual representation.

---

## 3. Proposed Solution

**Data Analyst Copilot** solves these issues through a controlled, 4-tier pipeline:

```
[User Natural Query] 
        ↓
[1. Schema-Aware LLM Engine] ──> Structured SQL Proposal + Explanation
        ↓
[2. AST Security & Allow-list Guardrail] ──> Rejects non-SELECT, DDL, DML, multi-statement, or prohibited tables
        ↓
[3. Read-Only PostgreSQL Sandbox] ──> Strict timeouts, row capping (e.g., 1000 rows max), zero write access
        ↓
[4. Visualization & Synthesis Layer] ──> Auto-configured Recharts + Tabular Grid + Natural Language Insights
```

---

## 4. Project Objectives

- **Democratize Data Access**: Allow business users to query PostgreSQL databases without writing a single line of SQL.
- **Enforce Absolute Security**: Guarantee that no destructive query (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `EXEC`, multiple statements) can execute under any circumstance.
- **Ensure Accuracy & Determinism**: Use AST parsing (`sqlglot`), schema-aware dynamic metadata injection, few-shot prompt tuning, and an automated retry-repair loop on syntax errors.
- **Deliver Actionable Insights**: Automatically suggest and render appropriate visualization formats (Bar, Line, Pie/Donut, Area, or Data Table) along with an executive-level summary of the findings.
- **Maintain Provider Independence**: Decouple the core engine from proprietary LLMs, supporting OpenAI (GPT-4o / GPT-4o-mini) and Google Gemini (Gemini 1.5 Pro / Flash) through a unified adapter interface.

---

## 5. Key Features

| Feature | Description |
| :--- | :--- |
| **Natural Language Querying** | Accepts colloquial and business questions (e.g., *"Which products generated the highest profit margin in Q3?"*). |
| **Dynamic Schema Injection** | Extracts live schema, primary/foreign key relationships, column types, and descriptions to guide the LLM. |
| **Multi-Stage Security Validation** | Combines AST parsing (`sqlglot`), table/column allow-lists, query structure limits, and database role isolation. |
| **Zero-Mutation Guarantee** | Enforced at the PostgreSQL permission layer (`REVOKE ALL`, `GRANT SELECT ONLY`) and backend parsing layer. |
| **Auto-Visualization Engine** | Automatically detects data characteristics (e.g., temporal vs. categorical) and recommends optimal Recharts configurations. |
| **Dual Explanation Output** | Provides both a plain-English explanation of *what the SQL query does* and an analytical summary of *what the data reveals*. |
| **Interactive Query Refinement** | Allows users to review, manually tweak the generated SQL, and re-execute safely. |
| **Query History & Audit Trail** | Persists questions, generated SQL, execution latency, row counts, and timestamps for governance and auditability. |

---

## 6. Target Audience

- **Business Analysts & Operations Managers**: Requiring quick answers to operational questions without waiting on data engineering sprints.
- **Product Managers & Executives**: Needing real-time metric tracking, cohort analysis, and trend identification.
- **Data Analysts & Engineers**: Seeking an acceleration tool to quickly draft complex joins, aggregations, and window functions.
- **Small-to-Medium Businesses (SMBs)**: Organizations lacking dedicated BI engineering teams that want immediate reporting over production read-replicas.

---

## 7. Real-World Applications & Use Cases

1. **E-Commerce & Retail Analytics**:
   - Tracking daily/monthly recurring revenue, average order value (AOV), refund rates, and high-value customer cohorts.
   - Example: *"Show me the top 10 customers based on total purchases in 2026."*
2. **SaaS & Subscription Performance**:
   - Measuring churn, expansion revenue, trial conversion rates, and MRR breakdown by subscription tier.
   - Example: *"What is the retention rate of customers onboarded in January compared to March?"*
3. **Supply Chain & Inventory Management**:
   - Monitoring out-of-stock risks, warehouse delivery turnarounds, and vendor fulfillment rates.
   - Example: *"List products with stock levels below 20 units where open orders exceed existing inventory."*
4. **Marketing Campaign ROI**:
   - Analyzing lead conversion efficiency across organic vs. paid acquisition channels.
   - Example: *"Compare monthly customer acquisitions across marketing channels for the last 6 months."*

---

## 8. Technology Stack

### Backend
- **Framework**: Python 3.11+ / FastAPI (high-performance asynchronous REST API)
- **Database Access & ORM**: SQLAlchemy 2.0 (asyncio engine) + `asyncpg` / `psycopg3`
- **SQL Parsing & Validation**: `sqlglot` (Abstract Syntax Tree generation, dialect-aware parsing, table/column extraction)
- **Data Manipulation**: `pandas` / `polars` (lightweight result serialization and summary statistics)
- **Configuration & Validation**: `pydantic` v2 & `pydantic-settings`

### Database
- **Engine**: PostgreSQL 15+ (production-grade relational database)
- **Access Model**: Dual-user configuration (Admin user for migration/internal metadata; dedicated restricted `analyst_readonly` role for user query execution)

### Artificial Intelligence & LLM
- **Supported Providers**: OpenAI (`gpt-4o`, `gpt-4o-mini`) and Google Gemini (`gemini-1.5-pro`, `gemini-1.5-flash`)
- **Integration Layer**: Provider-agnostic factory pattern with fallback capabilities
- **Techniques**: Schema injection, in-context few-shot learning, system guardrails, dynamic error-repair prompts

### Frontend
- **Framework**: React 18+ with Vite (TypeScript)
- **Styling**: Tailwind CSS + `lucide-react` icons
- **Data Visualization**: Recharts (responsive composable charts)
- **State Management & Data Fetching**: TanStack Query (React Query) + Axios / native `fetch`
- **Code & SQL Editor**: `@monaco-editor/react` or PrismJS syntax-highlighted editor

### Infrastructure & Deployment
- **Containerization**: Docker & Docker Compose (multi-stage builds for backend and frontend)
- **Process Management & Web Server**: Uvicorn / NGINX reverse proxy
- **Security Sandboxing**: Non-root container execution, environment variable secret injection, network isolation

---

## 9. Expected Outcomes

- **Reduction in Ad-hoc Reporting Time**: Lower time-to-insight from hours/days to under 5 seconds.
- **Zero Security Breaches**: 100% rejection rate for destructive DDL/DML, multi-statement injection, and unapproved schema access.
- **High Query Accuracy**: Target >90% first-pass accuracy on standard operational reporting questions over clean relational schemas.
- **Developer-Friendly Extensibility**: Clear modularity allowing teams to plug in new databases, fine-tuned models, or alternative chart libraries with minimal code modifications.

---

## 10. Project Scope

### In-Scope (Phase 1 MVP & Foundation)
- Read-only natural language querying over single PostgreSQL instances.
- Core business entities: Customers, Products, Categories, Orders, Order Items, and Payments.
- Automated SQL generation, AST validation, execution, and tabular rendering.
- Automatic chart type selection (Bar, Line, Pie, Area) based on query result data types.
- Query history persistence and session caching.
- Dedicated read-only database user sandboxing with statement timeouts.

### Out-of-Scope (Deferred to Future Releases)
- Direct modification or mutation of database records (`INSERT`, `UPDATE`, `DELETE`).
- Native support for NoSQL databases (MongoDB, DynamoDB) or unstructured document stores.
- Real-time cross-database federated queries (e.g., joining PostgreSQL with Snowflake or BigQuery in a single prompt).
- Direct arbitrary voice-input processing (text input only in baseline release).
- Autonomous database administration or index re-tuning tasks.

---

## 11. Known Limitations & Constraints

1. **Schema Context Window**: Extremely large databases (hundreds of tables and thousands of columns) cannot fit into a single prompt context window. Dynamic schema pruning / vector retrieval of relevant table schemas must be employed.
2. **Ambiguity in Natural Language**: Subjective terms (e.g., *"Who are our best customers?"*) require clear domain definitions (e.g., highest gross spend vs. highest order frequency). The system must detect and flag ambiguities.
3. **Data Freshness & LLM Knowledge Cutoff**: The LLM does not store or "know" the actual live data values; it only knows the database structure and metadata. It relies strictly on PostgreSQL to execute queries against live data.
4. **Execution Timeouts**: Complex analytical queries spanning millions of rows may hit the strict backend execution timeout (default: 5.0 seconds) to protect database resources.
