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

### Phase 2: PostgreSQL Database Design & Integration
- **Tasks**:
  - Implement `init.sql` schema: `customers`, `categories`, `products`, `orders`, `order_items`, `payments`, `query_history`.
  - Populate realistic mock data covering various analytical query shapes.
  - Create database users: `app_admin` (migration/audit) and `analyst_readonly` (query execution).
  - Apply performance indexes on foreign keys, order dates, and statuses.
- **Deliverables**: Verified PostgreSQL database container with seeded data and role isolation.
- **Dependencies**: Phase 1.
- **Completion Criteria**: Read-only user can run aggregations; write attempts by read-only user throw permission errors.
- **Potential Challenges**: Setting granular PostgreSQL privileges across sequences and future tables.

### Phase 3: FastAPI Backend Development
- **Tasks**:
  - Scaffold FastAPI application structure (routers, services, models, core settings).
  - Implement async SQLAlchemy connection pools for admin and read-only roles.
  - Build schema introspection service querying `information_schema`.
  - Build endpoints: `/api/v1/health`, `/api/v1/schema`.
- **Deliverables**: Functional REST API running on Uvicorn with database connectivity.
- **Dependencies**: Phase 2.
- **Completion Criteria**: `/api/v1/schema` returns valid JSON of all analytical tables.
- **Potential Challenges**: Handling async connection pool lifecycle during app reload.

### Phase 4: LLM Integration & Text-to-SQL Generation
- **Tasks**:
  - Define `BaseLLMProvider` interface.
  - Implement `OpenAIProvider` (`gpt-4o`, `gpt-4o-mini`) with JSON structured output.
  - Implement `GeminiProvider` (`gemini-1.5-pro`, `gemini-1.5-flash`).
  - Design schema-aware system prompt and curate few-shot demonstration examples.
  - Implement `/api/v1/query/generate` endpoint.
- **Deliverables**: Working text-to-SQL generation pipeline returning queries and explanations.
- **Dependencies**: Phase 3.
- **Completion Criteria**: 10 standard analytical questions produce valid PostgreSQL queries.
- **Potential Challenges**: LLM hallucinations involving non-existent columns.

### Phase 5: SQL Validation & Security Implementation
- **Tasks**:
  - Integrate `sqlglot` for PostgreSQL AST parsing.
  - Build validation rules: SELECT-only root check, multi-statement rejection, DML/DDL detection.
  - Implement table and column allow-list filter.
  - Implement auto-limit injection (`LIMIT 100` if missing, clamp to `1000`).
  - Implement self-repair retry loop for syntax corrections.
  - Build `/api/v1/query/validate` endpoint.
- **Deliverables**: Robust, deterministic SQL security guardrail module.
- **Dependencies**: Phase 4.
- **Completion Criteria**: 100% of malicious/destructive test queries are intercepted and blocked.
- **Potential Challenges**: Complex nested subqueries and CTEs parsed without false positives.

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

### Phase 7: React Frontend Development
- **Tasks**:
  - Set up Tailwind CSS styling, dark/light mode toggles, and base layout.
  - Implement `QueryBar` with multi-line input and quick-prompt chips.
  - Implement `SQLViewer` with Monaco editor / PrismJS syntax highlighting.
  - Implement `SchemaExplorer` sidebar rendering tables and columns.
  - Implement `QueryHistory` sidebar with state restore on click.
- **Deliverables**: Fully interactive, responsive frontend application.
- **Dependencies**: Phase 6.
- **Completion Criteria**: User can type questions, inspect SQL, and view table results.
- **Potential Challenges**: State management across history items and query editing.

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
