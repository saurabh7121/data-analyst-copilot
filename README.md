# Data Analyst Copilot (Text-to-SQL)

> An enterprise-grade, AI-powered conversational analytics application that translates natural language inquiries into secure, executable PostgreSQL queries, interactive visualizations, and plain-English executive insights.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python: 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React: 18+](https://img.shields.io/badge/React-18+-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-336791?logo=postgresql&logoColor=white)](https://postgresql.org)
[![Security: AST Guardrails](https://img.shields.io/badge/Security-AST%20Guardrails-emerald)](#security-highlights)

---

## 🌟 Key Highlights

- 🗣️ **Conversational Business Intelligence**: Ask questions in plain English (*"Show top 5 products by revenue this month"*), and get instant insights without writing SQL.
- 🛡️ **Zero-Mutation Security Architecture**: Rigorous 4-tier security pipeline enforcing Abstract Syntax Tree (AST) validation via `sqlglot`, table/column allow-lists, strict `LIMIT` enforcement, and PostgreSQL read-only database sandboxing.
- 🤖 **Provider-Agnostic LLM Engine**: Native support for **Groq** (`openai/gpt-oss-120b`, `llama-3.3-70b-versatile`), **Google Gemini** (`gemini-1.5-flash`), and **OpenAI** (`gpt-4o-mini`).
- 📊 **Dynamic Auto-Visualization**: Intelligently recommends and renders interactive **Recharts / Chart.js** (Bar, Line, Area, Pie) and virtualized data tables.
- 💡 **Dual Explanations**: Generates a technical explanation of how the SQL functions, alongside a high-level executive summary of what the numbers mean.
- ⚡ **Dual-Role PostgreSQL Isolation**: Complete physical separation between administrative tasks and user query execution via restricted roles.
- 🚀 **Dual-Mode Frontend Deployment**: Includes both a modular React 18 + Vite development client and a zero-dependency dashboard served directly at `http://localhost:8000/`.

---

## 📸 Interface Preview (Conceptual Wireframe)

```
+----------------------------------------------------------------------------------------+
|  [Logo] Data Analyst Copilot   [DB: Connected]  [Model: GPT-4o-mini]       [🌙 Theme]  |
+----------------------------------------------------------------------------------------+
| [History] |                                                       | [Schema Catalog]    |
| > Today   |  +-------------------------------------------------+  |                     |
| - Top 5.. |  |  Ask a question about your business data...     |  | > customers         |
| - Monthly |  +-------------------------------------------------+  | > orders            |
|           |         [ ✨ Generate Analysis ] [ ⚡ Quick Examples ]| > products          |
| > Older   |                                                       | > payments          |
|           |  +-------------------------------------------------+  |                     |
|           |  | 💡 Insight: Top 5 products drove 78% of revenue |  |                     |
|           |  +-------------------------------------------------+  |                     |
|           |  [ 📊 Visual Chart ]  [ 📋 Data Table ]  [ 💻 SQL ]   |                     |
|           |  +-------------------------------------------------+  |                     |
|           |  |          [ Interactive Recharts View ]          |  |                     |
|           |  +-------------------------------------------------+  |                     |
+----------------------------------------------------------------------------------------+
```

---

## 🏗️ Architecture Overview

The application follows a decoupled, security-first service architecture:

```mermaid
graph LR
    User["Web Browser"] <--> Frontend["React + Vite + Recharts"]
    Frontend <--> API["FastAPI Application"]
    API <--> LLM["LLM Engine (OpenAI / Gemini)"]
    API <--> Guardrail["AST SQL Validator (sqlglot)"]
    Guardrail --> Executor["Read-Only DB Runner"]
    Executor --> DB[(PostgreSQL 15+)]
```

### Defense-in-Depth Pipeline:
1. **Schema-Aware Prompting**: Synthesizes SQL using strictly injected table DDL and few-shot templates.
2. **AST Static Analysis**: Parses queries with `sqlglot` to verify that the root expression is strictly `SELECT`, rejects multiple statements, and disallows destructive DML/DDL nodes.
3. **Table Allow-List**: Rejects any query referencing unapproved or internal tables (`pg_*`, `information_schema.*`).
4. **PostgreSQL Sandbox**: Executes queries under a dedicated `analyst_readonly` role with `SET statement_timeout = 5000` and `default_transaction_read_only = TRUE`.

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11, FastAPI, SQLAlchemy 2.0 (async), `asyncpg`, `sqlglot`, Pydantic v2 |
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS, Recharts, TanStack Query |
| **Database** | PostgreSQL 15+ (Dual-role: `app_admin` and `analyst_readonly`) |
| **AI Providers** | OpenAI API (`gpt-4o-mini`, `gpt-4o`), Google Gemini API (`gemini-1.5-flash`, `gemini-1.5-pro`) |
| **DevOps** | Docker, Docker Compose, NGINX, GitHub Actions |

---

## 🚀 Quick Start (Docker Compose)

The fastest way to launch the entire stack (Database, Backend, and Frontend):

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-org/DataAnalystCopilot.git
   cd DataAnalystCopilot
   ```

2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Add your `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env`.

3. **Start with Docker Compose:**
   ```bash
   docker compose up -d --build
   ```

4. **Access the application:**
   - **Frontend UI**: [http://localhost](http://localhost)
   - **Interactive API Documentation (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 💻 Local Development Setup (Manual)

### 1. Database Setup
```bash
# Create database and seed tables
createdb -U postgres analytics_db
psql -U postgres -d analytics_db -f sql/init.sql
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
# Linux/macOS:
source venv/bin/activate
# Windows:
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

---

## 🔒 Security Highlights

- **No Blind Prefix Checking**: We do not rely on naive `sql.startswith("SELECT")` checks. Full AST analysis prevents comment-masking, destructive CTEs, and multi-statement injection attacks.
- **Database Role Sandboxing**: PostgreSQL's kernel enforces read-only access. Even if AST parsing were bypassed, the database role lacks permission to execute `INSERT`, `UPDATE`, `DELETE`, or `DROP`.
- **Resource Protection**: Hard statement timeouts (5,000 ms) and result clamping (`LIMIT 1000`) prevent runaway Cartesian joins and memory exhaustion.
- **Credential Hygiene**: Zero hardcoded secrets; credentials are injected via environment variables.

---

## 📚 Complete Documentation Index

All architectural blueprints and technical specifications are located in the [`docs/`](docs/) directory:

1. [**Project Overview**](docs/PROJECT_OVERVIEW.md): Problem statement, objectives, scope, and target audience.
2. [**Software Requirements Specification (SRS)**](docs/SRS.md): IEEE-standard functional and non-functional requirements.
3. [**System Architecture**](docs/SYSTEM_ARCHITECTURE.md): Component diagrams, data flows, and sequence diagrams.
4. [**Database Design**](docs/DATABASE_DESIGN.md): ERD, schemas, sample dataset, indexing strategy, and `init.sql`.
5. [**API Documentation**](docs/API_DOCUMENTATION.md): Complete REST endpoint specifications and payloads.
6. [**AI & LLM Design**](docs/AI_LLM_DESIGN.md): Schema-aware prompt engineering, few-shot templates, and self-repair loops.
7. [**Security & SQL Guardrails**](docs/SECURITY_DESIGN.md): Threat modeling, AST validation rules, and PostgreSQL permission setup.
8. [**UI/UX Design Specification**](docs/UI_UX_DESIGN.md): Design system, layout wireframes, user flows, and charts.
9. [**Development Roadmap**](docs/DEVELOPMENT_ROADMAP.md): 10-phase engineering roadmap with deliverables and criteria.
10. [**Testing Strategy**](docs/TESTING_STRATEGY.md): Unit, integration, security test cases, and UAT matrix.
11. [**Deployment & Setup Guide**](docs/DEPLOYMENT_GUIDE.md): Local environment setup, Docker Compose, and troubleshooting.
12. [**Future Enhancements**](docs/FUTURE_ENHANCEMENTS.md): Multi-database support, conversational chat, and RBAC.

---

## 🤝 Contribution & License

- **License**: Distributed under the MIT License.
- **Contributions**: Pull requests are welcome. For major architectural modifications, please open an issue first to discuss the proposed change.
