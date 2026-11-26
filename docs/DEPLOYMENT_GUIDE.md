# Deployment and Setup Guide
## Data Analyst Copilot (Text-to-SQL)

---

## 1. Prerequisites & Environment Requirements

### Hardware Requirements
- **Development**: 4 CPU cores, 8 GB RAM, 10 GB free disk space.
- **Production Host**: 2 vCPUs, 4 GB RAM minimum (AWS t3.medium or DigitalOcean Basic Droplet).

### Software Requirements
- **Python**: 3.11 or higher
- **Node.js**: 18.x or 20.x LTS & npm 9+
- **PostgreSQL**: 15.x or 16.x
- **Docker & Docker Compose**: v2.20+ (for containerized deployment)
- **API Keys**: Valid OpenAI API Key (`sk-...`) or Google Gemini API Key (`AIza...`)

---

## 2. Local Development Setup (Without Docker)

### Step 2.1: Clone & Repository Structure
```bash
git clone https://github.com/your-org/DataAnalystCopilot.git
cd DataAnalystCopilot
```

### Step 2.2: Database Setup & Seeding
1. Ensure PostgreSQL is running locally on port 5432.
2. Create the database and seed the schema:
```bash
# Create the database
createdb -U postgres analytics_db

# Run initialization script (creates tables, users, and seeds records)
psql -U postgres -d analytics_db -f docs/DATABASE_DESIGN.md # (or sql/init.sql)
```
3. Create the dedicated read-only role:
```sql
-- Connect via psql -U postgres -d analytics_db
CREATE ROLE analyst_readonly WITH LOGIN PASSWORD 'readonly_secret_pass';
GRANT CONNECT ON DATABASE analytics_db TO analyst_readonly;
GRANT USAGE ON SCHEMA public TO analyst_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst_readonly;
ALTER ROLE analyst_readonly SET default_transaction_read_only = TRUE;
ALTER ROLE analyst_readonly SET statement_timeout = '5000ms';
```

### Step 2.3: Backend Setup (FastAPI)
1. Navigate to the backend directory and set up a virtual environment:
```bash
cd backend
python -m venv venv

# On Linux/macOS:
source venv/bin/activate
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
```
2. Install Python dependencies:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```
3. Configure environment variables:
```bash
cp .env.example .env
```
*Edit `.env` with your values:*
```ini
# Application Core
ENVIRONMENT=development
DEBUG=True
PORT=8000

# AI Provider ("groq", "openai", or "gemini")
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Alternative Providers:
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4o-mini
# GEMINI_API_KEY=AIzaSy...
# GEMINI_MODEL=gemini-1.5-flash

# Database Connection (Read-Only Runner)
DATABASE_RO_URL=postgresql+asyncpg://analyst_readonly:readonly_secret_pass@localhost:5432/analytics_db

# Database Connection (Admin / History Logger)
DATABASE_ADMIN_URL=postgresql+asyncpg://postgres:postgres_password@localhost:5432/analytics_db

# Security & Guardrails
QUERY_TIMEOUT_SECONDS=5
MAX_RESULT_ROWS=1000
ALLOWED_TABLES=customers,categories,products,orders,order_items,payments
```
4. Start the FastAPI backend server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
*API documentation will be accessible at: `http://localhost:8000/docs`*

### Step 2.4: Frontend Setup (React + Vite)
1. Open a new terminal and navigate to the frontend directory:
```bash
cd frontend
npm install
```
2. Configure frontend environment variables:
```bash
cp .env.example .env
```
*Contents of `.env`:*
```ini
VITE_API_BASE_URL=http://localhost:8000/api/v1
```
3. Start the Vite development server:
```bash
npm run dev
```
*Frontend UI will be accessible at: `http://localhost:5173`*

---

## 3. Production Deployment with Docker Compose

For automated, self-contained deployment, use the provided Docker Compose configuration.

### Directory Structure for Deployment:
```
DataAnalystCopilot/
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── Dockerfile
│   └── nginx.conf
├── sql/
│   └── init.sql
└── .env
```

### Docker Compose File (`docker-compose.yml`)
```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    container_name: copilot-postgres
    restart: always
    environment:
      POSTGRES_DB: analytics_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${POSTGRES_ADMIN_PASSWORD:-AdminPass123!}
      POSTGRES_READONLY_PASSWORD: ${POSTGRES_READONLY_PASSWORD:-ReadOnlyPass123!}
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./sql/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d analytics_db"]
      interval: 5s
      timeout: 5s
      retries: 5
    networks:
      - copilot-net

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: copilot-backend
    restart: always
    depends_on:
      db:
        condition: service_healthy
    environment:
      - ENVIRONMENT=production
      - LLM_PROVIDER=${LLM_PROVIDER:-openai}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - GEMINI_API_KEY=${GEMINI_API_KEY}
      - DATABASE_RO_URL=postgresql+asyncpg://analyst_readonly:${POSTGRES_READONLY_PASSWORD:-ReadOnlyPass123!}@db:5432/analytics_db
      - DATABASE_ADMIN_URL=postgresql+asyncpg://postgres:${POSTGRES_ADMIN_PASSWORD:-AdminPass123!}@db:5432/analytics_db
      - ALLOWED_TABLES=customers,categories,products,orders,order_items,payments
    ports:
      - "8000:8000"
    networks:
      - copilot-net

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: copilot-frontend
    restart: always
    depends_on:
      - backend
    ports:
      - "80:80"
    networks:
      - copilot-net

volumes:
  pgdata:

networks:
  copilot-net:
    driver: bridge
```

### Launching the Stack:
```bash
# 1. Provide your environment keys in .env
# 2. Build and launch all containers
docker compose up -d --build

# 3. View logs
docker compose logs -f
```
The entire suite is immediately live:
- **Web Application**: `http://localhost`
- **Backend API Docs**: `http://localhost:8000/docs`

---

## 4. Troubleshooting Guide

### Issue 1: Database Permission Denied on `query_history`
- **Symptom**: `asyncpg.exceptions.InsufficientPrivilegeError: permission denied for table query_history`.
- **Cause**: The application attempted to write audit logs using the `analyst_readonly` connection pool.
- **Solution**: Verify that `DATABASE_ADMIN_URL` (configured with `postgres` or `app_admin`) is used for the history logging service, keeping `DATABASE_RO_URL` strictly for dynamic query execution.

### Issue 2: Query Cancelled Due to Timeout
- **Symptom**: HTTP 400/408 error: *"Statement execution exceeded timeout limit."*
- **Cause**: The generated query performed an unindexed scan or Cartesian join exceeding 5.0 seconds.
- **Solution**: Check indexing on date or foreign key columns. If legitimate analytical workloads take longer, adjust `statement_timeout` in `.env` (`QUERY_TIMEOUT_SECONDS=10`).

### Issue 3: LLM Returns Syntax Error or Hallucinated Columns
- **Symptom**: `column "xyz" does not exist in table ...`.
- **Cause**: Stale schema cache or ambiguous prompt.
- **Solution**: Call `GET /api/v1/schema` to trigger cache refresh, or inspect `AI_LLM_DESIGN.md` few-shot examples to add targeted domain guidance.
