# Software Requirements Specification (SRS)
## Data Analyst Copilot (Text-to-SQL)

**Document Version:** 1.0.0  
**Status:** Approved Architecture Draft  
**Standard Compliance:** IEEE 830-1998 / ISO/IEC/IEEE 29148:2018 Standards

---

## Table of Contents
1. [Introduction](#1-introduction)
   - 1.1 Purpose
   - 1.2 Document Conventions
   - 1.3 Intended Audience and Reading Suggestions
   - 1.4 Product Scope
   - 1.5 References
2. [Overall Description](#2-overall-description)
   - 2.1 Product Perspective
   - 2.2 Product Functions
   - 2.3 User Classes and Characteristics
   - 2.4 Operating Environment
   - 2.5 Design and Implementation Constraints
   - 2.6 User Documentation
   - 2.7 Assumptions and Dependencies
3. [External Interface Requirements](#3-external-interface-requirements)
   - 3.1 User Interfaces
   - 3.2 Hardware Interfaces
   - 3.3 Software Interfaces
   - 3.4 Communications Interfaces
4. [System Features & Functional Requirements](#4-system-features--functional-requirements)
   - 4.1 Natural Language Processing & Prompt Formulation
   - 4.2 SQL Generation Module
   - 4.3 Security, AST Parsing & Guardrail Pipeline
   - 4.4 Sandboxed Query Execution Engine
   - 4.5 Data Visualization & Natural Language Summarization
   - 4.6 Schema Inspection & Discovery
   - 4.7 Query History & Audit Logging
5. [Non-Functional Requirements](#5-non-functional-requirements)
   - 5.1 Performance Requirements
   - 5.2 Safety & Security Requirements
   - 5.3 Reliability & Availability
   - 5.4 Software Quality Attributes
6. [Verification & Acceptance Criteria](#6-verification--acceptance-criteria)

---

## 1. Introduction

### 1.1 Purpose
This document specifies the software requirements for the **Data Analyst Copilot** system. It details functional and non-functional requirements, external interfaces, performance thresholds, and security constraints governing the transformation of natural-language analytical questions into secure, executable PostgreSQL queries with interactive visualizations.

### 1.2 Document Conventions
- **Requirement Identifiers**:
  - `FR-xxx`: Functional Requirement
  - `NFR-xxx`: Non-Functional Requirement
  - `SEC-xxx`: Security Requirement
  - `EIR-xxx`: External Interface Requirement
- **Priority**: High (Must-have for MVP), Medium (Core operational feature), Low (Enhancement).
- **Modal Verbs**:
  - *Shall*: Mandatory system requirement.
  - *Should*: Highly recommended best-practice requirement.
  - *May*: Optional or discretionary feature.

### 1.3 Intended Audience and Reading Suggestions
This specification is intended for:
- **Backend and Frontend Software Engineers**: Direct implementation guide.
- **QA & Security Engineers**: Basis for test plan and vulnerability verification.
- **Project Stakeholders & Solution Architects**: High-level capability and boundary verification.

### 1.4 Product Scope
Data Analyst Copilot is a web-based, AI-driven business intelligence utility. It ingests natural language business inquiries, inspects relational schema metadata, generates ANSI-compliant PostgreSQL queries via an LLM, sanitizes and validates queries through an Abstract Syntax Tree (AST) security filter, executes them against a read-only database instance, and delivers tabular, visual (charts), and textual analytical explanations.

### 1.5 References
- IEEE Std 830-1998: Recommended Practice for Software Requirements Specifications.
- PostgreSQL 15 Documentation (Security, Roles, and Privileges).
- OWASP Top 10: 2021 (Injection Vulnerabilities A03:2021).
- `sqlglot` AST Parser Specification (dialect-aware SQL transpilation and parsing).

---

## 2. Overall Description

### 2.1 Product Perspective
Data Analyst Copilot operates as an intermediary middleware tier positioned between user browser sessions, large language model inference APIs (OpenAI / Google Gemini), and PostgreSQL databases:

```
[Web Client (React)] <──HTTP/REST──> [FastAPI Middleware] <──HTTPS──> [LLM API]
                                             │
                                         SQL/TCP (Read-Only)
                                             ↓
                                     [PostgreSQL Database]
```

### 2.2 Product Functions
- Automated translation of plain English queries into valid PostgreSQL queries.
- Automatic injection of relational table structures, data types, constraints, and sample values into prompts.
- AST query parsing to guarantee that only `SELECT` statements are executed.
- Strict enforcement of table and column allow-lists.
- Enforcement of execution safety guards (statement timeouts, result set row limits).
- Dynamic recommendation of chart types (Bar, Line, Pie, Area) based on data shapes.
- Plain-English summarization of tabular query results.
- Historical logging of questions, generated SQL, execution times, and row outputs.

### 2.3 User Classes and Characteristics
| User Class | Technical Skill Level | Primary Responsibilities |
| :--- | :--- | :--- |
| **Business User / Executive** | Non-technical | Submits natural-language questions; views charts, KPIs, and summaries. |
| **Data Analyst** | Moderate to Advanced | Verifies generated SQL; edits SQL queries manually; extracts datasets. |
| **System Administrator** | Advanced | Configures database connections, manages API keys, sets table allow-lists. |

### 2.4 Operating Environment
- **Server OS**: Linux (Ubuntu 22.04 LTS recommended) or Containerized Linux (Alpine/Debian-slim).
- **Runtime Environment**: Python 3.11+, Node.js 18+ (Vite build).
- **Database Engine**: PostgreSQL 14, 15, or 16.
- **Client Browsers**: Modern ECMAScript-compliant web browsers (Chrome 100+, Firefox 100+, Safari 15+, Edge 100+).

### 2.5 Design and Implementation Constraints
1. **Zero Data Mutation**: Under no circumstance shall the system execute write, update, or structural change queries against the connected business database.
2. **Provider Independence**: Core AI modules must rely on abstract interfaces, ensuring zero tight coupling to a single proprietary LLM provider.
3. **Stateless API Core**: The FastAPI application layer must be stateless to permit horizontal scaling behind standard load balancers.
4. **Latency Budget**: End-to-end question processing (LLM inference + validation + query execution + summarization) must complete within target SLA bounds (< 4.5 seconds under standard load).

### 2.6 User Documentation
- Interactive Swagger/OpenAPI documentation auto-generated at `/docs`.
- Contextual tooltips, sample queries, and schema documentation embedded within the user interface.

### 2.7 Assumptions and Dependencies
- The target PostgreSQL instance is network-reachable from the FastAPI host.
- The PostgreSQL instance has a pre-configured dedicated role with `SELECT` privileges only.
- Valid API keys for OpenAI or Google Gemini are provided via environment variables.

---

## 3. External Interface Requirements

### 3.1 User Interfaces
- **UI-1 (Query Bar)**: Prominent auto-expanding text input field accepting multi-line natural language text.
- **UI-2 (SQL Inspection & Editor Drawer)**: Collapsible syntax-highlighted code editor allowing inspection and manual editing of the generated SQL query.
- **UI-3 (Results Visualization Deck)**: Multi-tab display panel providing switching between:
  - Dynamic Chart View (Recharts: Line, Bar, Pie, Area).
  - Tabular Data Grid (Paginated, sortable, exportable to CSV).
  - Natural Language Explanation & Analysis Panel.
- **UI-4 (Schema Browser)**: Side panel rendering accessible database tables, column names, data types, and primary/foreign keys.
- **UI-5 (Query History)**: Chronological drawer showing recent prompts, execution timestamps, execution durations, and status badges.

### 3.2 Hardware Interfaces
No dedicated hardware interfaces required. The system runs on standard cloud or virtualized x86_64 / arm64 architecture.

### 3.3 Software Interfaces
- **PostgreSQL Database**: Connected via async SQLAlchemy / `asyncpg` over TCP port 5432 with TLS/SSL encryption.
- **OpenAI API**: REST client communicating over HTTPS via `openai` Python SDK.
- **Google Gemini API**: REST client communicating over HTTPS via `google-generativeai` Python SDK.

### 3.4 Communications Interfaces
- Client-Server communication via HTTP/2 or HTTP/1.1 with TLS 1.3 encryption.
- API payloads serialized strictly using standard `application/json` specifications.
- REST endpoints with CORS policies restricted to trusted frontend origins.

---

## 4. System Features & Functional Requirements

### 4.1 Natural Language Processing & Prompt Formulation
- **FR-1.1**: The system shall accept natural language input strings up to 1,000 characters in length.
- **FR-1.2**: The system shall prune and match available schema metadata against the user query to build a focused schema context.
- **FR-1.3**: The system shall compile system instructions, database schema definition (DDL), business rules, few-shot demonstration examples, and the user's inquiry into a structured prompt.
- **FR-1.4**: The system shall explicitly instruct the LLM to output structured JSON containing the SQL query, explanation, and recommended chart type.

### 4.2 SQL Generation Module
- **FR-2.1**: The system shall generate PostgreSQL-compliant SQL queries using the selected LLM provider.
- **FR-2.2**: The system shall strictly prevent the LLM from executing SQL directly.
- **FR-2.3**: If the generated SQL fails validation or syntax checks, the system shall initiate an automatic self-repair cycle by feeding the error back to the LLM (maximum 2 retries).

### 4.3 Security, AST Parsing & Guardrail Pipeline
- **FR-3.1**: The system shall parse all generated SQL queries into an Abstract Syntax Tree (AST) using `sqlglot`.
- **FR-3.2**: The system shall verify that the root AST expression is strictly a `Select` node (or `Union` of `Select` statements).
- **FR-3.3**: The system shall reject any query containing non-SELECT expressions, including but not limited to `Insert`, `Update`, `Delete`, `Drop`, `Alter`, `Truncate`, `Create`, `Grant`, `Revoke`, `Call`, and `Execute`.
- **FR-3.4**: The system shall reject queries containing multiple statements separated by semicolons.
- **FR-3.5**: The system shall inspect all table names referenced in the AST against a configurable database allow-list. If any unlisted table is referenced, execution shall be aborted immediately.
- **FR-3.6**: The system shall automatically inject or enforce a `LIMIT` clause (default: 100 rows, maximum: 1,000 rows) if absent.

### 4.4 Sandboxed Query Execution Engine
- **FR-4.1**: The system shall execute SQL queries against PostgreSQL using a dedicated, unprivileged database role (`analyst_readonly`).
- **FR-4.2**: The system shall enforce a strict backend statement timeout of 5,000 milliseconds (`SET statement_timeout = 5000`).
- **FR-4.3**: The system shall catch database execution exceptions and map them to sanitized user-friendly error messages without leaking internal server paths or full connection strings.

### 4.5 Data Visualization & Natural Language Summarization
- **FR-5.1**: The system shall evaluate the returned result set schema (column names and data types) to determine compatibility with visualization charts.
- **FR-5.2**: The system shall format chart configurations for Recharts (specifying `chartType`, `xAxisKey`, `yAxisKeys`, and series labels).
- **FR-5.3**: The system shall pass the executed query result summary back to the LLM to generate an executive natural-language finding (e.g., *"Total sales in November peaked at $42,500, representing an 18% increase month-over-month."*).

### 4.6 Schema Inspection & Discovery
- **FR-6.1**: The system shall query PostgreSQL `information_schema` to dynamically introspect available tables, column definitions, data types, and foreign key relations.
- **FR-6.2**: The system shall cache schema metadata in memory with a configurable Time-To-Live (TTL: 1 hour) to avoid repetitive metadata queries.
- **FR-6.3**: The system shall expose a schema endpoint (`/api/v1/schema`) for the frontend to render the database catalog.

### 4.7 Query History & Audit Logging
- **FR-7.1**: The system shall record all user inquiries, generated SQL, execution outcomes (success/failure), execution durations (ms), and row counts.
- **FR-7.2**: The system shall expose query history via a paginated REST endpoint (`/api/v1/history`).

---

## 5. Non-Functional Requirements

### 5.1 Performance Requirements
- **NFR-1.1 (Latency)**: 90% of simple natural-language queries (excluding LLM provider cold starts) shall complete full pipeline processing in under 4.0 seconds.
- **NFR-1.2 (Query Execution Timeout)**: PostgreSQL query execution shall abort if execution duration exceeds 5.0 seconds.
- **NFR-1.3 (AST Parse Overhead)**: AST parsing and validation via `sqlglot` shall complete within 25 milliseconds per query.
- **NFR-1.4 (Concurrency)**: The backend shall support a minimum of 20 concurrent query generation requests without degradation on a standard 2 vCPU / 4 GB RAM container instance.

### 5.2 Safety & Security Requirements
- **SEC-2.1 (Principle of Least Privilege)**: PostgreSQL connection strings for query execution must bind to a user stripped of all table write, update, sequence, and administrative privileges.
- **SEC-2.2 (Credential Isolation)**: Database credentials, JWT secrets, and AI API keys must be loaded solely from environment variables (`.env` or container secret mounts). Hardcoding credentials in code is strictly prohibited.
- **SEC-2.3 (Injection Prevention)**: All dynamic SQL queries are parsed as AST trees. No string interpolation or concatenation of raw user input into SQL clauses shall ever take place.
- **SEC-2.4 (Information Disclosure)**: Internal system stack traces, database server IP addresses, and database engine error traces shall never be transmitted in API error responses to clients.

### 5.3 Reliability & Availability
- **NFR-3.1 (Uptime)**: The API application shall maintain 99.5% service availability, excluding external AI API outages.
- **NFR-3.2 (Graceful Degradation)**: In the event of primary LLM provider downtime or quota exhaustion, the system shall provide clear diagnostic messaging or optionally switch to a configured secondary provider.

### 5.4 Software Quality Attributes
- **Maintainability**: Codebase must adhere to PEP 8 standards for Python and ESLint/Prettier standards for TypeScript/React.
- **Portability**: All system tiers (FastAPI backend, React frontend, PostgreSQL database) must be fully reproducible via standard Docker Compose configurations.
- **Testability**: Automated test coverage shall exceed 85% for the SQL parsing, validation, and security modules.

---

## 6. Verification & Acceptance Criteria

| Requirement ID | Verification Method | Acceptance Standard |
| :--- | :--- | :--- |
| **FR-3.2 / FR-3.3** | Automated Unit Tests | Any generated query containing `INSERT`, `UPDATE`, `DELETE`, `DROP`, or `ALTER` is intercepted and blocked with HTTP 400. |
| **FR-3.4** | Automated Unit Tests | A query containing `SELECT 1; DROP TABLE customers;` is rejected with an explicit multi-statement error. |
| **FR-4.1** | Security Integration Test | Attempting to execute an `UPDATE` through the execution engine fails at the database level even if AST validation were bypassed. |
| **FR-4.2** | Integration Test | A synthetic query executing `pg_sleep(10)` is terminated within 5.0 seconds, returning a timeout error. |
| **FR-5.2** | Automated UI / API Test | A query grouping by month and summing revenue produces valid Recharts JSON metadata with `xAxisKey` and `yAxisKeys`. |
| **NFR-1.3** | Benchmark Test | `sqlglot` parses and analyzes 1,000 synthetic queries in under 25 seconds total. |
