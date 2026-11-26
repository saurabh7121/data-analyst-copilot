# Development Roadmap
## Data Analyst Copilot (Text-to-SQL)

---

## 1. Roadmap Overview & Timeline

The project is structured into **10 sequential phases**, designed to deliver an end-to-end working MVP first, followed by incremental security hardening, visualization enhancement, and production readiness.

```
+-----------+    +-----------+    +-----------+    +-----------+    +-----------+
|  Phase 1  | -> |  Phase 2  | -> |  Phase 3  | -> |  Phase 4  | -> |  Phase 5  |
| Init/Env  |    | DB Design |    |  FastAPI  |    | LLM Engine|    | Security  |
+-----------+    +-----------+    +-----------+    +-----------+    +-----------+
      |
      v
+-----------+    +-----------+    +-----------+    +-----------+    +-----------+
|  Phase 6  | -> |  Phase 7  | -> |  Phase 8  | -> |  Phase 9  | -> | Phase 10  |
| Execution |    | React UI  |    | Charts/Viz|    |  Testing  |    | Docker/Ops|
+-----------+    +-----------+    +-----------+    +-----------+    +-----------+
```

---

## 2. Phase-by-Phase Execution Plan

### Phase 1: Project Initialization & Environment Setup
- **Tasks**:
  - Establish Git repository and branching guidelines (`main`, `develop`, feature branches).
  - Configure Python 3.11 virtual environment and package dependencies (`requirements.txt` / `pyproject.toml`).
  - Configure Node.js 18+ and Vite React TypeScript project.
  - Set up pre-commit hooks (Black, Flake8, ESLint, Prettier).
  - Draft `.env.example` templates.
- **Deliverables**: Working development environment with verified linting and formatting.
- **Dependencies**: None.
- **Completion Criteria**: `pytest` and `npm run build` execute without errors.
- **Potential Challenges**: Multi-platform OS compatibility (Windows PowerShell vs. Linux bash).

### Phase 2: PostgreSQL Database Design & Integration [COMPLETED]
- **Tasks**:
  - Implement `init_db.sql` schema: `customers`, `products`, `orders`, `order_items`.
  - Populate realistic business dataset generator (`seed_db.py`) covering 55 customers, 25 products, 120 orders, 250+ order items.
  - Configure read-only role (`analyst_readonly`) with `GRANT SELECT ONLY` and `statement_timeout = 5000ms`.
  - Apply performance indexes on foreign keys, order dates, statuses, categories, and customer cities.
  - Implement dynamic schema inspection endpoints (`/api/health/db`, `/api/schema`, `/api/schema/tables`, `/api/schema/tables/{table_name}`).
  - Create automated database test suite (`backend/tests/test_database.py`).
- **Deliverables**: Verified database DDL script, seeding engine, schema inspector, and test suite.
- **Completion Status**: 100% of code, scripts, endpoints, and tests implemented. Live verification ready to run as soon as PostgreSQL instance is active on port 5432.

### Phase 3: FastAPI Backend Development [COMPLETED]
- **Tasks**:
  - Implement modular FastAPI application structure: `routes/`, `services/`, `schemas/`, `utils/`.
  - Build endpoints: `GET /api/health`, `GET /api/health/db`, `GET /api/schema`, `GET /api/schema/tables`, `GET /api/schema/tables/{table_name}`, `POST /api/query/execute`.
  - Build `database_service.py` and `query_service.py` with read-only database execution.
  - Implement temporary Day 3 safety guardrails: SELECT-only enforcement, multiple statement rejection, and automatic `LIMIT <= 100` clamping.
  - Implement credential masking and standardized error handlers (`error_handler.py`).
  - Create test suites (`tests/test_health.py`, `tests/test_query.py`).
- **Deliverables**: Operational FastAPI backend with Swagger docs, schema inspection, and sandboxed SQL runner.
- **Completion Status**: 100% of code, services, schemas, error handlers, and tests implemented and verified.

### Phase 5: LLM Integration and Text-to-SQL Generation [COMPLETED]
- **Tasks**:
  - Install modern `google-genai` SDK and configure Google Gemini provider.
  - Implement modular LLM architecture in `backend/app/services/llm/`: `base.py`, `gemini_provider.py`, `prompt_builder.py`, `text_to_sql.py`.
  - Dynamic schema injection querying PostgreSQL `information_schema`.
  - Strict structured JSON response model (`LLMSQLGenerationResult`).
  - End-to-end integration: Schema -> LLM -> SQLGlot AST validation -> Read-only PostgreSQL execution.
  - Implement `POST /api/query/ask` and `POST /api/query/generate`.
  - Automated test suite (`backend/tests/test_text_to_sql.py`) with 10 analytical business queries, ambiguity detection, and malicious SQL interception.
- **Deliverables**: Working AI-powered Text-to-SQL generation engine integrated with backend and security guardrails.
- **Completion Status**: 100% completed and verified.

### Phase 4: SQL Validation and Security Implementation [COMPLETED]
- **Tasks**:
  - Integrate SQLGlot for PostgreSQL dialect AST parsing.
  - Implement `SQLValidator` in `app/services/sql_validator.py`.
  - Validate statement type: strict `Select` / `Union` root check; block `Insert`, `Update`, `Delete`, `Drop`, `Alter`, `TruncateTable`, `Create`, `Grant`, `Revoke`.
  - Implement Table Allow-List (`customers`, `products`, `orders`, `order_items`) and block system catalog access (`pg_catalog`, `information_schema`, `pg_*`).
  - Implement Column Allow-List verifying referenced columns against valid table schemas.
  - Block dangerous functions (`pg_sleep`, `pg_terminate_backend`, `dblink_exec`).
  - Automatic `LIMIT 100` injection and clamping at the AST level.
  - Implement security audit logging in `app/utils/security_logger.py`.
  - Create comprehensive security test suite in `backend/tests/test_sql_validator.py`.
- **Deliverables**: Hardened AST SQL security module, security logger, and test suite with 100% pass rate.
- **Completion Status**: 100% completed and verified.

### Phase 6: Query Execution & Result Processing
- **Tasks**:
  - Implement sandboxed execution service using the `analyst_readonly` connection pool.
  - Enforce statement timeout (`statement_timeout = '5000ms'`).
  - Implement `/api/v1/query/execute` and full-pipeline `/api/v1/query/ask` endpoints.
  - Implement result summarization prompt returning executive findings.
  - Record execution metrics into `query_history` table.
- **Deliverables**: End-to-end backend orchestration pipeline.
- **Dependencies**: Phase 5.
- **Completion Criteria**: End-to-end question processing completes in < 4 seconds.
- **Potential Challenges**: Converting decimal/datetime types into JSON-serializable payloads.

### Phase 6: React Frontend Development & Visualizations [COMPLETED]
- **Tasks**:
  - Scaffold modular React dashboard: `Sidebar.jsx`, `Header.jsx`, `QueryInput.jsx`, `AIExplanation.jsx`, `SQLPreview.jsx`, `ResultsTable.jsx`, `ChartView.jsx`, `SchemaExplorer.jsx`, `QueryHistory.jsx`.
  - Zero-bloat HTTP integration via native browser `fetch` in `frontend/src/services/`.
  - Interactive Recharts visualization with automatic Bar, Line, and Pie chart rendering.
  - Implement dynamic Schema Explorer and LocalStorage-backed Query History.
  - Deliver dual-mode serving: full Vite project in `frontend/` plus integrated, zero-dependency dashboard served directly at `http://127.0.0.1:8000/`.
- **Deliverables**: Responsive, premium SaaS analytics dashboard integrated with FastAPI backend.
- **Completion Status**: 100% completed and verified.

### Phase 8: Charts & Visualization
- **Tasks**:
  - Integrate Recharts library.
  - Build dynamic chart component supporting Bar, Line, Pie, and Area views.
  - Build automatic chart configuration builder in the backend (`chart_service.py`).
  - Implement tabular data grid with sorting, pagination, and CSV export.
  - Add executive insight card displaying the LLM summary.
- **Deliverables**: Rich visual analytics deck.
- **Dependencies**: Phase 7.
- **Completion Criteria**: Temporal data auto-renders as Line chart; categorical data renders as Bar chart.
- **Potential Challenges**: Formatting multi-series charts when aggregations return multiple metrics.

### Phase 9: Testing, Hardening & Quality Assurance
- **Tasks**:
  - Unit tests for AST parser (`test_sql_validator.py` covering 30+ injection shapes).
  - Integration tests for API endpoints with `pytest-asyncio` and `httpx`.
  - Frontend component tests using Vitest and React Testing Library.
  - Load testing with Locust (20 concurrent users).
  - Error sanitization audits (ensuring no stack traces leak).
- **Deliverables**: Test suite with >85% coverage on core security and query services.
- **Dependencies**: Phase 8.
- **Completion Criteria**: All test suites pass; zero security vulnerabilities flagged in audit.
- **Potential Challenges**: Flaky mock tests against external LLM APIs (use VCR/caching).

### Phase 10: Dockerization & Deployment
- **Tasks**:
  - Write multi-stage `Dockerfile` for FastAPI backend.
  - Write multi-stage `Dockerfile` for React frontend with NGINX.
  - Create unified `docker-compose.yml` orchestrating DB, Backend, and Frontend.
  - Configure environment variables and secret mounting.
  - Write deployment guide and runbook.
- **Deliverables**: Single-command containerized production deployment.
- **Dependencies**: Phase 9.
- **Completion Criteria**: `docker compose up --build` launches the complete application cleanly.
- **Potential Challenges**: Database initialization timing vs. backend bootup (use health checks).
