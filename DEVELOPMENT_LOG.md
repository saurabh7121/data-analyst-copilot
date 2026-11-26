# 🛠️ Development Log: Data Analyst Copilot

This document logs daily completed tasks, technical decisions, issues encountered, commands executed, and interview-ready concepts.

---

## 📅 Day 1: Project Initialization & Environment Setup

### 1. Objectives
- Inspect workspace and environment tooling (Python, Node, Docker, Git).
- Structure repository into `backend/`, `frontend/`, `docs/`.
- Initialize root `.gitignore` to prevent secret leaks and repository bloat.
- Configure backend virtual environment (`backend/venv`), dependencies (`requirements.txt`), and `.env.example`.
- Scaffold modular FastAPI structure.

### 2. Completed Actions
- **Environment Inspection**: Verified Python 3.13.3 is available.
- **Git Hygiene**: Created root `.gitignore` excluding Python bytecode (`__pycache__`), virtual environments (`venv/`), `.env` files, and `node_modules/`.
- **Backend Directory Setup**:
  - `backend/app/main.py`
  - `backend/app/config.py`
  - `backend/app/database/`
  - `backend/app/routes/`
  - `backend/app/services/`
  - `backend/app/schemas/`
  - `backend/app/utils/`
- **Backend Dependencies**: Defined `requirements.txt` with FastAPI, Uvicorn, SQLGlot, AsyncPG, Psycopg, SQLAlchemy, and Pydantic. Installed into `backend/venv`.
- **Server Health Verified**: Tested `GET /api/health` returning HTTP 200 OK.

---

## 📅 Day 2: PostgreSQL Database Design & Integration

### 1. Objectives
- Design normalized business schema: `customers`, `products`, `orders`, `order_items`.
- Implement repeatable SQL initialization script with read-only role permissions (`analyst_readonly`).
- Implement high-quality data generator (`backend/scripts/seed_db.py`) creating 55 customers, 25 products, 120 orders, and 250+ order items with calculated totals.
- Implement async SQLAlchemy connection pools and Pydantic schema models.
- Implement dynamic schema introspection (`app/database/schema_inspector.py`) querying PostgreSQL `information_schema`.
- Expose REST schema endpoints (`/api/health/db`, `/api/schema`, `/api/schema/tables`, `/api/schema/tables/{table_name}`).
- Create automated database test suite (`backend/tests/test_database.py`).

### 2. Key Technical Decisions (Interview Explanations)
- **Why Dynamic Schema Introspection instead of hardcoded JSON?**:  
  When connecting to production databases, schemas change (new columns, altered foreign keys). By querying `information_schema.tables`, `columns`, and `table_constraints` dynamically, our AI engine always receives the ground-truth schema structure without requiring manual prompt edits.
- **How is Order Integrity Enforced?**:  
  Rather than letting order total amounts drift, `orders.total_amount` is checked with `CHECK (total_amount >= 0)` and synchronized directly with the sum of line items (`quantity * unit_price`) in the seed script.
- **Why a separate `analyst_readonly` role?**:  
  Database security should not depend solely on software application code. By creating an explicit database-level role with `REVOKE ALL` and `GRANT SELECT ONLY`, write queries are blocked by PostgreSQL's own access-control kernel even if the backend application were somehow compromised.

### 3. Files Created & Modified
- `backend/scripts/init_db.sql`: DDL script with constraints, indexes, and role creation.
- `backend/scripts/seed_db.py`: Deterministic seeding script generating 55 customers, 25 products, 120 orders.
- `backend/app/database/connection.py`: SQLAlchemy async engine with separate admin and read-only connection providers.
- `backend/app/database/models.py`: SQLAlchemy ORM declarative models.
- `backend/app/database/schema_inspector.py`: Dynamic async schema introspection engine.
- `backend/app/schemas/database.py`: Pydantic response models for schema and health endpoints.
- `backend/app/routes/database.py`: FastAPI routes for `/api/health/db`, `/api/schema`, etc.
- `backend/tests/test_database.py`: Pytest suite verifying connection, data integrity, and read-only role enforcement.

---

## 📅 Day 3: FastAPI Backend Development & SQL Execution Engine

### 1. Objectives
- Implement modular FastAPI backend architecture matching target specification.
- Implement Application Health (`/api/health`) and Database Health (`/api/health/db`) routes.
- Implement Schema Inspection endpoints (`/api/schema`, `/api/schema/tables`, `/api/schema/tables/{table_name}`).
- Implement SQL Execution endpoint (`POST /api/query/execute`) with temporary Day 3 safety guardrails:
  - Rejection of multiple SQL statements (semicolon check).
  - SELECT-only restriction & blocking of destructive keywords.
  - Automatic injection or clamping of `LIMIT <= 100`.
  - Session-level execution timeouts (`statement_timeout = 5000ms`).
  - Read-only database role execution (`analyst_readonly`).
- Implement centralized error handling preventing credential or internal stack trace leakage (`app/utils/error_handler.py`).
- Implement Pydantic request/response schemas (`HealthResponse`, `QueryRequest`, `QueryResponse`, `APIErrorResponse`).
- Create automated test suites (`tests/test_health.py`, `tests/test_query.py`).

### 2. Key Technical Decisions (Interview Explanations)
- **Why Separate Service Layer (`query_service.py`, `database_service.py`) from Routes?**:  
  By separating business and execution logic from FastAPI HTTP route handlers, our code adheres to the Single Responsibility Principle. This makes unit testing straightforward (we can test SQL validation logic directly in Python without mocking HTTP requests) and allows easy swapping or enhancement of underlying logic (such as introducing SQLGlot on Day 4).
- **Why Session-Level Statement Timeouts?**:  
  In analytical workloads, poorly constructed queries (e.g., unintended Cartesian joins) can lock database worker threads. Executing `SET statement_timeout = '5000ms'` directly on the connection guarantees that PostgreSQL will cancel runaway queries after 5 seconds, protecting server availability.
- **Why Masking in Error Handlers (`sanitize_message`)?**:  
  Database connection error strings typically contain hostnames, ports, and sometimes credentials (`postgresql+asyncpg://user:pass@host/db`). Our global exception handler intercepts exceptions and sanitizes any sensitive patterns before transmitting JSON error envelopes to client browsers.

### 3. Files Created & Modified
- `backend/app/schemas/health.py`: Pydantic models for application and database health probes.
- `backend/app/schemas/query.py`: Pydantic models for SQL execution requests and structured responses.
- `backend/app/utils/error_handler.py`: Global HTTP and validation exception handlers with credential masking.
- `backend/app/services/database_service.py`: Service layer for database ping and schema inspection.
- `backend/app/services/query_service.py`: Analytical execution engine with safety guardrails and read-only connection pool.
- `backend/app/routes/health.py`: Route handler for `/api/health`.
- `backend/app/routes/database.py`: Route handlers for `/api/health/db` and `/api/schema/*`.
- `backend/app/routes/query.py`: Route handler for `POST /api/query/execute`.
- `backend/app/main.py`: Updated app factory wiring middleware, exception handlers, and all routers.
- `backend/tests/test_health.py`: Automated test for health check.
- `backend/tests/test_query.py`: Unit tests verifying SELECT-only enforcement, multi-statement rejection, and LIMIT clamping.

---

## 📅 Day 4: SQL Security, Validation & Guardrails (SQLGlot AST Engine)

### 1. Objectives
- Replace Day 3 temporary string matching with a comprehensive, AST-based security engine using **SQLGlot**.
- Enforce strict SELECT-only query root parsing (`exp.Select`, `exp.Union`).
- Reject all DDL and DML operations (`exp.Insert`, `exp.Update`, `exp.Delete`, `exp.Drop`, `exp.Alter`, `exp.TruncateTable`, `exp.Create`, etc.).
- Prevent multiple-statement injection attacks (semicolons, comments hiding destructive statements).
- Enforce strict Table Allow-List (`customers`, `products`, `orders`, `order_items`) and block system catalog access (`pg_catalog.*`, `information_schema.*`, `pg_*`).
- Enforce Column Allow-List checking qualified and unqualified column references against approved table schemas.
- Block dangerous server and sleep functions (`pg_sleep`, `pg_terminate_backend`, `dblink_exec`).
- Automatically inject or clamp `LIMIT <= 100` at the AST level without altering query semantics.
- Enforce database-side read-only transactions (`SET default_transaction_read_only = TRUE`) and statement timeouts (`SET statement_timeout = 5000ms`) on the `analyst_readonly` connection pool.
- Implement structured security audit logging (`app/utils/security_logger.py`).
- Create comprehensive security test suite (`tests/test_sql_validator.py`).

### 2. Key Technical Decisions (Interview Explanations)
- **Why Abstract Syntax Tree (AST) Parsing instead of Regex?**:  
  Attackers can easily bypass string matching using comments (`SELECT 1; /* safe */ DROP TABLE...`), Common Table Expressions (`WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d;`), or string concatenation. SQLGlot constructs a true relational syntax tree, allowing us to inspect every child node recursively and guarantee that no destructive operation exists anywhere in the statement.
- **Why Transpile the AST back into SQL?**:  
  After validating the tree, we call `expression.sql(dialect="postgres")`. This strips any injected malicious comments or abnormal SQL formatting, ensuring PostgreSQL executes only the clean, validated canonical query.
- **Defense in Depth**:  
  Even if an unknown bypass were to slip past the AST validator, PostgreSQL's own kernel blocks the query because the session executes as `analyst_readonly` with `default_transaction_read_only = TRUE`.

### 3. Files Created & Modified
- `backend/app/services/sql_validator.py`: Enterprise-grade SQL validator with AST inspection, table/column allow-lists, function blocking, and limit clamping.
- `backend/app/utils/security_logger.py`: Centralized security event logger recording query status, timestamps, and audit UUIDs without exposing PII.
- `backend/app/services/query_service.py`: Updated to integrate SQLGlot validation and read-only execution.
- `backend/tests/test_sql_validator.py`: Comprehensive security test suite covering valid queries, DDL/DML rejection, CTE attacks, system catalogs, and function blocking.
- `docs/SECURITY_DESIGN.md`: Documented the implemented 4-tier security pipeline and AST rules.
- `docs/DEVELOPMENT_ROADMAP.md`: Marked Phase 4 as completed.

---

## 📅 Day 5: LLM Integration & AI-Powered Text-to-SQL (Google Gemini)

### 1. Objectives
- Install and configure the modern `google-genai` SDK (`google-genai>=0.1.0`).
- Build a modular, provider-agnostic LLM service tier in `backend/app/services/llm/`:
  - `base.py`: Abstract `BaseLLMProvider` interface defining structured query contracts.
  - `gemini_provider.py`: Google Gemini adapter with JSON mode, low temperature (0.1), markdown-fence stripping, and quota exception handling.
  - `prompt_builder.py`: Dynamic schema formatter converting PostgreSQL `information_schema` data into a concise, DDL-like prompt, injected with business rules and JSON schema guidelines.
  - `text_to_sql.py`: Orchestrator pipeline connecting schema retrieval -> LLM generation -> SQLGlot AST validation -> read-only PostgreSQL execution -> structured response packaging.
- Implement new REST API endpoints:
  - `POST /api/query/ask`: Full end-to-end question answering pipeline returning SQL, explanation, rows, and chart suggestions.
  - `POST /api/query/generate`: SQL generation and AST validation only (dry-run preview).
- Build automated test suite (`backend/tests/test_text_to_sql.py`):
  - 10 analytical business questions tested deterministically via mocked provider.
  - Ambiguous question handling with clarification questions.
  - Interception and rejection of malicious LLM-generated operations (DROP, DELETE, UPDATE, system catalogs, pg_sleep).
  - Conditional live Gemini integration test if `GEMINI_API_KEY` is provided.

### 2. Key Technical Decisions (Interview Explanations)
- **Why Dynamic Schema Injection instead of hardcoding DDL in the prompt?**:  
  Databases evolve as new tables or columns are added. By fetching the live relational structure from PostgreSQL (`information_schema`) at runtime and building the prompt dynamically, the LLM is always synchronized with the current schema state.
- **Why the Provider-Agnostic Interface (`BaseLLMProvider`)?**:  
  AI model APIs change frequently. By isolating Gemini behind `BaseLLMProvider`, the application can easily switch or fallback to OpenAI (`gpt-4o-mini`) or Groq (`llama-3.3-70b-versatile`) without altering the core validation or database execution layers.
- **Why the LLM Must Never Execute Queries Directly**:  
  LLMs are probabilistic text generators susceptible to hallucinations, prompt injections, and invalid syntax. Decoupling SQL generation from execution guarantees that all queries pass through our SQLGlot AST security pipeline and execute strictly on the sandboxed `analyst_readonly` PostgreSQL user.

### 3. Files Created & Modified
- `backend/app/schemas/llm.py`: Pydantic models for `NaturalQueryRequest`, `NaturalQueryResponse`, and `LLMSQLGenerationResult`.
- `backend/app/services/llm/base.py`: Abstract provider interface.
- `backend/app/services/llm/gemini_provider.py`: Google Gemini API adapter with modern `google-genai` client.
- `backend/app/services/llm/prompt_builder.py`: Schema context formatter and system prompt builder.
- `backend/app/services/llm/text_to_sql.py`: Master orchestrator coordinating schema injection, generation, AST validation, and read-only execution.
- `backend/app/services/llm/__init__.py`: Clean exports for the LLM subsystem.
- `backend/app/routes/query.py`: Added `POST /api/query/ask` and `POST /api/query/generate` endpoints.
- `backend/.env.example`: Updated with `GEMINI_API_KEY`, `GEMINI_MODEL`, and database configurations.
- `backend/tests/test_text_to_sql.py`: Comprehensive test suite for 10 analytical questions, ambiguity detection, and malicious query blocking.
- `docs/DEVELOPMENT_ROADMAP.md`: Marked Phase 5 as completed.

---

## 📅 Day 6: React Dashboard Development & Full Frontend-Backend Integration

### 1. Objectives
- Implement complete React + Vite application architecture in `frontend/`:
  - `components/Sidebar.jsx`: Collapsible navigation with New Query action and system badges.
  - `components/Header.jsx`: Live PostgreSQL connection status badge with refresh probe and theme switcher.
  - `components/QueryInput.jsx`: Large natural language input with click-to-populate sample questions and Enter-to-submit support.
  - `components/AIExplanation.jsx`: Executive summary, row counts, and latency statistics.
  - `components/SQLPreview.jsx`: Syntax-highlighted SQL preview with copy-to-clipboard and collapsible display.
  - `components/ResultsTable.jsx`: Dynamic, scrollable tabular dataset grid with CSV export.
  - `components/ChartView.jsx`: Interactive data visualization supporting Bar, Line, and Pie charts with intelligent key resolution.
  - `components/SchemaExplorer.jsx`: Interactive database catalog displaying tables, columns, data types, and primary/foreign keys.
  - `components/QueryHistory.jsx`: LocalStorage-backed session history with rerun functionality.
  - `services/api.js`, `queryService.js`, `databaseService.js`: Zero-bloat HTTP clients using native browser `fetch`.
- Implement Dual-Deployment Engine:
  - Full modular React + Vite + Tailwind build structure in `frontend/`.
  - Self-contained, zero-dependency browser deployment served directly from FastAPI at `http://127.0.0.1:8000/` via `backend/app/static/index.html`. This allows immediate dashboard usage even before Node.js is installed locally.
- Validate end-to-end integration across all 5 test questions.

### 2. Key Technical Decisions (Interview Explanations)
- **Why Native `fetch` instead of Axios?**:  
  In modern browsers, the native `fetch` API handles streaming, headers, and JSON decoding natively without adding 50KB to the client bundle. Following the Ponytail Decision Ladder, standard Web APIs are preferred over third-party dependencies.
- **Intelligent Chart Key Detection (`ChartView.jsx`)**:  
  Because LLM suggestions can occasionally refer to aliased or non-standard column names, the visualization component validates the suggested `x_axis` and `y_axis` keys against actual response columns. If a suggested key is invalid, it falls back to the first categorical column for X and the first numerical column for Y, preventing chart rendering crashes.
- **LocalStorage History vs Server-Side State**:  
  By maintaining query history in browser `localStorage`, users enjoy fast, persistent session history across reloads without requiring an unauthenticated backend database table or stateful cookie sessions for the Day 6 MVP.

### 3. Files Created & Modified
- `frontend/package.json`: Vite, React 18, Tailwind CSS, Recharts dependencies.
- `frontend/vite.config.js`: Vite server and React plugin setup.
- `frontend/tailwind.config.js` & `frontend/postcss.config.js`: Styling configuration.
- `frontend/index.html`: Web entry point.
- `frontend/src/services/api.js`: Native `fetch` HTTP wrapper.
- `frontend/src/services/queryService.js`: Client for `/api/query/ask`, `/generate`, and `/execute`.
- `frontend/src/services/databaseService.js`: Client for `/api/health/db` and `/api/schema/*`.
- `frontend/src/components/Sidebar.jsx`
- `frontend/src/components/Header.jsx`
- `frontend/src/components/QueryInput.jsx`
- `frontend/src/components/AIExplanation.jsx`
- `frontend/src/components/SQLPreview.jsx`
- `frontend/src/components/ResultsTable.jsx`
- `frontend/src/components/ChartView.jsx`
- `frontend/src/components/SchemaExplorer.jsx`
- `frontend/src/components/QueryHistory.jsx`
- `frontend/src/App.jsx`
- `backend/app/static/index.html`: Zero-dependency integrated dashboard served directly by FastAPI.
- `backend/app/main.py`: Configured static file mounting and root route `/` serving.
- `docs/DEVELOPMENT_ROADMAP.md`: Marked Phase 6 as completed.

---

## 📅 Day 7: Final Verification, System Hardening & Polish

### 1. Objectives
- Run comprehensive backend security and unit test suite.
- Verify SQLGlot AST validation across edge cases (drop table, SQL injection, comment masking, pg_sleep).
- Verify LLM adapters (Groq with `openai/gpt-oss-120b`, Gemini, and OpenAI).
- Harden test assertions and skip conditions for optional external API keys.
- Polish project documentation, repository hygiene, and `.gitignore` integrity.

### 2. Completed Actions & Test Results
- **Automated Test Suite**: Executed `pytest` across all 69 SQL security and LLM unit tests (`tests/test_sql_validator.py`, `tests/test_text_to_sql.py`, `tests/test_query.py`):
  - **Status**: 68 Passed, 1 Skipped (live Gemini skipped due to active Groq provider selection), 0 Failed.
- **AST Security Enforcement**:
  - Confirmed rejection of DDL (`DROP`, `TRUNCATE`, `ALTER`), DML (`INSERT`, `UPDATE`, `DELETE`), multi-statement chaining, and unauthorized catalogs (`pg_shadow`, `pg_tables`).
  - Confirmed strict automatic `LIMIT` clamping (default 100, max 1000).
- **LLM Provider Hardening**:
  - Null-safe fallback handling in Groq adapter when queries return null SQL/explanations.
  - Model configured to `openai/gpt-oss-120b` via Groq Cloud API with JSON format enforcement.
- **Git Hygiene**:
  - Verified `backend/.env` is strictly ignored by Git.
  - Validated all 12 architectural documentation files in `docs/` and root `README.md`.

