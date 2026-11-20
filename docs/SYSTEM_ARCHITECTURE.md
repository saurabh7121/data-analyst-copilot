# System Architecture Specification
## Data Analyst Copilot (Text-to-SQL)

---

## 1. High-Level Architecture Overview

**Data Analyst Copilot** follows a decoupled, service-oriented architecture with clean boundaries separating user interaction, intelligent query generation, structural security validation, sandboxed database execution, and data visualization.

### Key Architectural Principles
1. **Separation of Concerns**: The LLM *only proposes* SQL; it is never granted execution authority. The AST validation layer *verifies structure*; it does not alter business logic. The execution engine *runs isolated queries*; it cannot modify data.
2. **Defense in Depth**: Security is enforced at three distinct tiers: Prompt Engineering (System Rules), Backend AST Static Analysis (`sqlglot`), and Database Role Enforcement (`REVOKE ALL` + Read-Only user).
3. **Provider-Agnostic AI Tier**: AI interaction occurs through an abstract interface (`LLMProvider`), allowing runtime switching between OpenAI and Google Gemini without altering downstream services.

---

## 2. High-Level System Architecture Diagram

```mermaid
graph TD
    subgraph Client ["Frontend Layer (Browser)"]
        UI["React 18 + Vite SPA"]
        UI --> NLQ["Query Input Bar"]
        UI --> Editor["SQL Preview / Editor"]
        UI --> Visualizer["Recharts / Data Grid Deck"]
        UI --> SchemaViewer["Schema Catalog Viewer"]
    end

    subgraph Gateway ["API & Orchestration Tier (FastAPI)"]
        Router["FastAPI REST Router (/api/v1)"]
        Orchestrator["Analysis Orchestration Service"]
        SchemaService["Schema Discovery & Cache"]
        LLMAdapter["LLM Provider Adapter Engine"]
        Validator["AST SQL Guardrail & Validator (sqlglot)"]
        Executor["Sandboxed Database Execution Service"]
        ChartEngine["Visualization Recommendation Engine"]
        HistoryService["Audit & History Service"]
    end

    subgraph AICloud ["External AI Services"]
        OpenAI["OpenAI API (GPT-4o)"]
        Gemini["Google Gemini API (1.5 Pro)"]
    end

    subgraph DataTier ["PostgreSQL Database Tier"]
        DB[(PostgreSQL 15+)]
        MetaSchema["System & Audit Tables"]
        BusinessSchema["Analytical Business Schema"]
        RO_Role["Role: analyst_readonly"]
        RW_Role["Role: app_admin"]
    end

    %% Communications
    UI -- "JSON / HTTPS" --> Router
    Router --> Orchestrator
    Orchestrator --> SchemaService
    SchemaService -. "Introspects" .-> BusinessSchema
    Orchestrator --> LLMAdapter
    LLMAdapter --> OpenAI
    LLMAdapter --> Gemini
    Orchestrator --> Validator
    Validator --> Executor
    Executor -- "Read-Only Connection" --> RO_Role
    RO_Role --> BusinessSchema
    Orchestrator --> ChartEngine
    Orchestrator --> HistoryService
    HistoryService -- "Read/Write" --> RW_Role
    RW_Role --> MetaSchema
```

---

## 3. Component Architecture & Responsibilities

### 3.1 Frontend Architecture (React + Vite)
- **State Management**: Lightweight state with React Hooks and TanStack Query (React Query) for server-state synchronization and caching.
- **Components**:
  - `QueryBar`: Captures multi-line natural language text with preset sample queries.
  - `SQLViewer`: Syntax-highlighted query inspection drawer with an "Execute Custom" button.
  - `VisualizationDeck`: Tabbed interface switching dynamically between Recharts (Bar/Line/Pie/Area) and an interactive data table.
  - `InsightCard`: Displays executive summaries and plain-English breakdown of query logic.
  - `SchemaExplorer`: Tree-view representation of tables, columns, and foreign keys.
  - `QueryHistorySidebar`: Drawer providing quick replay of previous questions.

### 3.2 Backend Service Architecture (FastAPI)
The backend is structured as a modular asynchronous Python service:

```
app/
├── api/                  # FastAPI Routers & Endpoints
│   └── v1/
│       ├── query.py      # /ask, /generate-sql, /execute
│       ├── schema.py     # /schema, /tables
│       └── history.py    # /history
├── core/                 # App Core Config & Lifecycle
│   ├── config.py         # Pydantic Settings & ENV loading
│   ├── security.py       # Security checks & token handling
│   └── exceptions.py     # Custom Application Exceptions
├── services/             # Core Business Logic
│   ├── orchestrator.py   # Coordinates full NLP -> SQL -> Run -> Chart pipeline
│   ├── schema_service.py # Database introspection & DDL caching
│   ├── llm_service.py    # LLM Provider factory & prompt builder
│   ├── sql_validator.py  # AST parser & security guardrails (sqlglot)
│   ├── db_executor.py    # Async connection pool & query execution
│   └── chart_service.py  # Chart recommendation & Recharts config builder
├── providers/            # Abstract LLM Providers
│   ├── base.py           # BaseLLMProvider Interface
│   ├── openai_provider.py# OpenAI implementation
│   └── gemini_provider.py# Google Gemini implementation
└── models/               # Pydantic Schemas & SQLAlchemy ORM
    ├── domain.py         # Request / Response DTOs
    └── history.py        # History ORM model
```

---

## 4. End-to-End Request Lifecycle & Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as User (Browser)
    participant Client as React Client
    participant API as FastAPI Router
    participant Orch as Orchestration Service
    participant Schema as Schema Cache
    participant LLM as LLM Provider (OpenAI/Gemini)
    participant Guard as AST SQL Validator (sqlglot)
    participant DB as PostgreSQL (analyst_readonly)

    User->>Client: Enters question: "Top 5 products by revenue"
    Client->>API: POST /api/v1/query/ask { question: "..." }
    API->>Orch: process_question(question)
    
    Orch->>Schema: get_active_schema()
    Schema-->>Orch: Formatted schema DDL & sample values
    
    Orch->>LLM: generate_sql(question, schema, few_shots)
    LLM-->>Orch: Returns { sql, explanation, chart_type }
    
    Orch->>Guard: validate_sql(sql)
    alt SQL contains DML / Disallowed Table / Syntax Error
        Guard-->>Orch: Validation Failed (e.g., Non-SELECT detected)
        Orch-->>API: 400 Bad Request / Security Error
        API-->>Client: Displays error message safely
    else SQL is Valid & Read-Only
        Guard-->>Orch: Validation Passed (Sanitized SQL)
        
        Orch->>DB: execute_query(sql, timeout=5s, limit=1000)
        DB-->>Orch: Tabular RecordSet (columns + rows)
        
        Orch->>LLM: summarize_results(question, recordset_sample)
        LLM-->>Orch: Returns executive insight text
        
        Orch-->>API: Packaged QueryResponse (sql, data, chart_config, insight)
        API-->>Client: HTTP 200 OK with full payload
        Client->>User: Renders Bar Chart, Table, and Insights
    end
```

---

## 5. SQL Generation Workflow & Self-Repair Loop

```mermaid
flowchart TD
    Start([User Question Received]) --> FetchSchema[Fetch Cached Schema DDL]
    FetchSchema --> BuildPrompt[Build Schema-Aware Few-Shot Prompt]
    BuildPrompt --> CallLLM[Call LLM Provider API]
    CallLLM --> ExtractJSON[Extract SQL & Metadata from JSON]
    ExtractJSON --> ASTParse[Parse Query with sqlglot AST]
    
    ASTParse --> SyntaxCheck{Syntax Valid?}
    SyntaxCheck -- No --> RepairCounter{Retries < 2?}
    RepairCounter -- Yes --> RePrompt[Feed Syntax Error Back to LLM]
    RePrompt --> CallLLM
    RepairCounter -- No --> AbortFail([Return Syntax Error])

    SyntaxCheck -- Yes --> RootCheck{Root is strictly SELECT?}
    RootCheck -- No --> AbortSec([Reject: Non-SELECT Prohibited])
    
    RootCheck -- Yes --> TableCheck{All tables in Allow-list?}
    TableCheck -- No --> AbortAllow([Reject: Prohibited Table Access])
    
    TableCheck -- Yes --> InjectLimit[Inject/Enforce LIMIT Clause <= 1000]
    InjectLimit --> ReadyToExec([Hand Over to Read-Only Executor])
```

---

## 6. SQL Validation & Guardrail Pipeline

The SQL validation pipeline is an isolated, deterministic filter that performs the following checks in order:

1. **Dialect Sanitization**: Ensures string is non-empty and normalizes whitespace.
2. **Multi-Statement Check**: Disallows semicolons that create multiple executable statements (`SELECT 1; DROP TABLE users;`).
3. **AST Decomposition**: Parses SQL into an Abstract Syntax Tree via `sqlglot.parse_one(sql, read="postgres")`.
4. **Statement Type Verification**:
   - Asserts `isinstance(expression, exp.Select)` or `isinstance(expression, exp.Union)`.
   - Explicitly rejects `Insert`, `Update`, `Delete`, `Drop`, `Alter`, `Create`, `Truncate`, `Merge`, etc.
5. **AST Table & Schema Extraction**: Traverses all `exp.Table` nodes in the tree to extract every referenced relation name.
6. **Allow-List Matching**: Compares extracted table names against `settings.ALLOWED_TABLES` (e.g., `['customers', 'orders', 'order_items', 'products', 'categories', 'payments']`). Rejection triggers immediately if system tables (`pg_*`, `information_schema.*`) or unauthorized tables are present.
7. **Prohibited Functions Check**: Verifies that dangerous functions (e.g., `pg_sleep`, `pg_terminate_backend`, `dblink_exec`, `copy_to`) are not invoked.
8. **Row Limit Enforcement**: Inspects the presence of `exp.Limit`. If missing, appends `LIMIT 100`. If exceeding 1,000, rewrites to `LIMIT 1000`.

---

## 7. Database Architecture & Dual-User Isolation

To prevent privilege escalation even in the event of an application-layer vulnerability, PostgreSQL enforces dual-user separation:

```mermaid
graph LR
    subgraph AppConnectionPools ["FastAPI Application"]
        AdminPool["Admin Pool (Migration & History)"]
        AnalystPool["Analyst Pool (Text-to-SQL Runner)"]
    end

    subgraph PostgreSQLInstance ["PostgreSQL Server"]
        subgraph Roles ["Database Roles"]
            AdminRole["Role: app_admin<br/>(Full read/write on meta schema)"]
            ReadOnlyRole["Role: analyst_readonly<br/>(Strictly SELECT on analytical tables)"]
        end
        
        subgraph Tables ["Tables & Schemas"]
            MetaTables["query_history<br/>user_preferences"]
            BizTables["customers, orders<br/>products, payments"]
        end
    end

    AdminPool --> AdminRole
    AnalystPool --> ReadOnlyRole
    
    AdminRole -- "Read / Write" --> MetaTables
    AdminRole -- "Read Only" --> BizTables
    ReadOnlyRole -- "SELECT ONLY" --> BizTables
    ReadOnlyRole -. "ACCESS DENIED" .-> MetaTables
```

### Read-Only User Security Configuration
```sql
-- Create dedicated read-only role
CREATE ROLE analyst_readonly WITH LOGIN PASSWORD 'strong_ro_password' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;

-- Grant connect and schema usage
GRANT CONNECT ON DATABASE analytics_db TO analyst_readonly;
GRANT USAGE ON SCHEMA public TO analyst_readonly;

-- Grant strictly SELECT on approved analytical tables
GRANT SELECT ON customers, orders, order_items, products, categories, payments TO analyst_readonly;

-- Revoke all default privileges on future tables and meta tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLES FROM analyst_readonly;
REVOKE ALL ON TABLE query_history FROM analyst_readonly;
```

---

## 8. Error-Handling & Resilience Architecture

The system standardizes error management to prevent information leakage while offering actionable feedback:

| Error Category | Root Cause | Handling Strategy | User Response |
| :--- | :--- | :--- | :--- |
| **Validation Error** | LLM generated non-SELECT or invalid table | Block before DB. Retry loop once with error context. | *"Query was rejected because it requested unapproved tables or non-read operations."* |
| **Syntax Error** | Generated SQL has dialect error | Pass syntax error to LLM in self-repair prompt. | *"Unable to generate valid SQL for this question. Please rephrase."* |
| **Timeout Error** | Query took >5 seconds to execute | Database cancels query automatically via `statement_timeout`. | *"The query took too long to compute. Try requesting a narrower date range or fewer records."* |
| **AI Provider Outage** | External API rate limit or HTTP 5xx | Catch provider exception; fallback to alternate provider if configured. | *"The AI analytics service is currently experiencing high latency. Please retry shortly."* |
| **Empty Results** | Query executed but returned 0 rows | Normal execution lifecycle. | *"No records matched your criteria. (0 rows returned)."* |

---

## 9. Deployment Architecture

```mermaid
graph TD
    subgraph Host ["Production Host / Cloud VM"]
        subgraph DockerNet ["Docker Bridge Network (copilot-net)"]
            Nginx["NGINX Reverse Proxy / Static Frontend<br/>Port: 80 / 443"]
            FastAPIService["FastAPI App (Uvicorn)<br/>Port: 8000"]
            PostgresService["PostgreSQL Database Server<br/>Port: 5432"]
        end
        
        VolumeData[("pgdata Docker Volume")]
    end

    Internet((Internet / End Users)) -->|HTTPS / Port 443| Nginx
    Nginx -->|Proxy /api/v1| FastAPIService
    Nginx -->|Serve Static SPA| Nginx
    FastAPIService -->|Internal TCP:5432| PostgresService
    PostgresService --- VolumeData
    FastAPIService -->|Outbound HTTPS:443| ExternalLLM["External AI APIs (OpenAI / Gemini)"]
```

The system uses containerized orchestration:
- **`frontend` container**: Multi-stage build compiling React into static assets served via NGINX.
- **`backend` container**: Python 3.11-slim image running FastAPI with Uvicorn workers.
- **`database` container**: Official PostgreSQL 15 image mounted on persistent host storage.
