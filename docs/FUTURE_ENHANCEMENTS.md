# Future Enhancements & Evolution Roadmap
## Data Analyst Copilot (Text-to-SQL)

---

## 1. Overview & Long-Term Vision

While the baseline **Data Analyst Copilot** provides a robust, secure, and interactive Text-to-SQL experience over single PostgreSQL instances, modern data ecosystems require cross-source connectivity, multi-modal collaboration, and predictive intelligence. This document defines key future architecture iterations.

---

## 2. Planned Functional Enhancements

### 2.1 Multi-Database & Multi-Dialect Support
- **Current State**: PostgreSQL 15+ support via `asyncpg`.
- **Target Enhancement**:
  - Connectors for MySQL 8+, SQLite, Snowflake, Google BigQuery, and DuckDB.
  - Pluggable dialect transpiler using `sqlglot.transpile()`, ensuring that prompts and AST validation adapt to vendor-specific SQL functions (e.g., `IFNULL` vs. `COALESCE`, `STRFTIME` vs. `TO_CHAR`).

### 2.2 Ad-Hoc CSV, Parquet & Excel Uploads
- **Current State**: Queries execute strictly against pre-existing database tables.
- **Target Enhancement**:
  - Allow users to drag-and-drop a CSV or Excel file onto the dashboard.
  - Automatically load the file into an in-memory DuckDB table or temporary PostgreSQL staging schema.
  - Enable instantaneous natural language exploration over uploaded spreadsheets without prior DBA intervention.

### 2.3 Conversational Multi-Turn Analytics (Chat Threading)
- **Current State**: Each prompt is processed independently (single-turn).
- **Target Enhancement**:
  - Maintain conversation memory and context across turns.
  - Support follow-up questions referencing previous results:
    - *User:* "Show the top 5 products by revenue."
    - *Follow-up:* "Now filter that down to only Corporate customers."
    - *Follow-up:* "Show this as a donut chart instead."
  - Implemented via session state tokens holding previous AST query structures and conversational history.

### 2.4 Automated Executive Report Generation & Scheduled Delivery
- **Current State**: On-demand user querying via web UI.
- **Target Enhancement**:
  - Build scheduled reporting pipelines (cron or Celery/Redis).
  - Automatically run morning briefings (e.g., *"Daily Gross Sales & Refund Summary"*) and generate formatted PDF / HTML reports delivered via Slack or Email.

### 2.5 Role-Based Access Control (RBAC) & Column-Level Masking
- **Current State**: Single allow-list shared across all connected users.
- **Target Enhancement**:
  - Integrate Enterprise SSO (OAuth2 / OIDC / SAML).
  - Introduce fine-grained user groups (e.g., `Marketing`, `Finance`, `Executive`).
  - Enforce dynamic column masking (e.g., non-finance users cannot view `cost_price` or raw customer PII such as `email` and `phone`).

### 2.6 Proactive Query Optimization & Index Recommendations
- **Current State**: Executes queries as generated; enforces timeouts on slow queries.
- **Target Enhancement**:
  - Run `EXPLAIN (ANALYZE, BUFFERS)` in dry-run mode on generated queries.
  - Detect high-cost sequential scans and recommend missing indexes to database administrators.

### 2.7 Export to Multi-Format Presentations
- **Current State**: Live web chart display and CSV raw table export.
- **Target Enhancement**:
  - Single-click export of the entire analysis (Executive Insight + Recharts Chart + Data Table) into PowerPoint (`.pptx`) slides or publication-ready PDF documents.

---

## 3. Technology Evolution Matrix

| Capability | Current Baseline | Version 2.0 Target | Version 3.0 Enterprise |
| :--- | :--- | :--- | :--- |
| **Data Engine** | Single PostgreSQL | PostgreSQL + DuckDB + MySQL | Snowflake, BigQuery, ClickHouse |
| **Query Memory** | Single-turn independent | Multi-turn conversational | Collaborative shared team workspaces |
| **Security Layer**| AST allow-list + Read-Only role | Dynamic row/column masking | User-group RBAC + LDAP/Okta SSO |
| **Visualization**| Recharts (4 chart types) | Recharts + Pivot Tables | Interactive Geo-Maps + Sankey Diagrams |
| **AI Orchestration**| Direct provider prompts | Agentic self-reflection loop | Fine-tuned open-source local LLMs (Ollama) |
