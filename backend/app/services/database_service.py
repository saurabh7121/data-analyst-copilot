"""
Database inspection and connectivity service.
Encapsulates database operations for health checks and schema exploration.
"""

import csv
import io
import re
from typing import List, Dict, Any, Optional, Set
from urllib.parse import quote_plus
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy import text
from app.database.connection import engine, get_async_readonly_url
from app.database.schema_inspector import SchemaInspector
from app.config import settings

class DatabaseService:
    def __init__(self, db_engine: AsyncEngine = engine):
        self.default_engine = db_engine
        self.engine = db_engine
        self.active_db_name = settings.DB_NAME
        self.active_schema_map: Optional[Dict[str, Set[str]]] = None
        self.custom_readonly_url: Optional[str] = None
        self.uploaded_tables: Dict[str, Set[str]] = {}

    def get_effective_schema_map(self) -> Optional[Dict[str, Set[str]]]:
        """Returns active schema allow-list including any uploaded CSV tables."""
        if self.active_schema_map is None and not self.uploaded_tables:
            return None
        from app.services.sql_validator import SCHEMA_ALLOW_LIST
        base = dict(self.active_schema_map if self.active_schema_map is not None else SCHEMA_ALLOW_LIST)
        base.update(self.uploaded_tables)
        return base

    async def check_connection(self) -> Dict[str, Any]:
        """Tests live database ping and counts accessible tables."""
        async with self.engine.connect() as conn:
            await conn.execute(text("SELECT 1;"))
            inspector = SchemaInspector(conn)
            tables = await inspector.get_tables()
            return {
                "status": "connected",
                "database": self.active_db_name,
                "tables_found": len(tables)
            }

    async def connect_custom_database(
        self, host: str, port: int, database: str, username: str, password: str
    ) -> Dict[str, Any]:
        """Tests and switches to a user-provided PostgreSQL database."""
        safe_user = quote_plus(username)
        safe_pass = quote_plus(password)
        url = f"postgresql+asyncpg://{safe_user}:{safe_pass}@{host}:{port}/{database}"
        test_engine = create_async_engine(url, echo=False, pool_size=3, max_overflow=3, pool_pre_ping=True)
        try:
            async with test_engine.connect() as conn:
                await conn.execute(text("SELECT 1;"))
                inspector = SchemaInspector(conn)
                full_schema = await inspector.get_full_schema()
        except Exception:
            await test_engine.dispose()
            raise

        schema_map: Dict[str, Set[str]] = {}
        for tbl in full_schema.get("tables", []):
            t_name = tbl["table_name"].lower()
            schema_map[t_name] = {c["column_name"].lower() for c in tbl.get("columns", [])}

        self.engine = test_engine
        self.active_db_name = database
        self.active_schema_map = schema_map
        self.custom_readonly_url = url
        return {
            "status": "connected",
            "database": database,
            "tables_found": len(schema_map),
        }

    async def reset_to_default(self) -> Dict[str, Any]:
        """Restores the default configured PostgreSQL database."""
        if self.engine is not self.default_engine:
            await self.engine.dispose()
        self.engine = self.default_engine
        self.active_db_name = settings.DB_NAME
        self.active_schema_map = None
        self.custom_readonly_url = None
        return await self.check_connection()

    async def upload_csv_table(self, table_name: str, csv_bytes: bytes) -> Dict[str, Any]:
        """Parses a CSV file, creates a PostgreSQL table, inserts rows, and grants read-only access."""
        clean_table = re.sub(r"[^a-z0-9_]", "_", table_name.strip().lower()).strip("_")
        if not clean_table or clean_table[0].isdigit() or clean_table in {"users", "password_reset_tokens"}:
            raise ValueError("Invalid table name. Use letters/underscores (cannot be 'users').")

        text_content = csv_bytes.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text_content))
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row.")

        rows = list(reader)
        if not rows:
            raise ValueError("CSV file contains no data rows.")
        if len(rows) > 10000:
            raise ValueError("CSV upload is limited to 10,000 rows.")

        col_map: Dict[str, str] = {}
        for idx, raw_col in enumerate(reader.fieldnames):
            c = re.sub(r"[^a-z0-9_]", "_", (raw_col or f"col_{idx}").strip().lower()).strip("_")
            if not c or c[0].isdigit():
                c = f"col_{c or idx}"
            col_map[raw_col] = c

        # Infer PostgreSQL column types from sample values
        col_types: Dict[str, str] = {}
        for raw_col, clean_col in col_map.items():
            samples = [r.get(raw_col, "").strip() for r in rows[:100] if r.get(raw_col, "").strip() != ""]
            if samples and all(re.fullmatch(r"-?\d+", s) for s in samples):
                col_types[clean_col] = "BIGINT"
            elif samples and all(re.fullmatch(r"-?\d+(\.\d+)?", s) for s in samples):
                col_types[clean_col] = "DOUBLE PRECISION"
            else:
                col_types[clean_col] = "TEXT"

        cols_ddl = ", ".join(f'"{c}" {t}' for c, t in col_types.items())
        col_names_list = list(col_types.keys())
        placeholders = ", ".join(f":p{i}" for i in range(len(col_names_list)))
        cols_insert = ", ".join(f'"{c}"' for c in col_names_list)

        async with self.engine.begin() as conn:
            await conn.execute(text(f'DROP TABLE IF EXISTS "{clean_table}";'))
            await conn.execute(text(f'CREATE TABLE "{clean_table}" ({cols_ddl});'))

            batch = []
            for r in rows:
                params = {}
                for i, (raw_col, clean_col) in enumerate(col_map.items()):
                    val = (r.get(raw_col) or "").strip()
                    if val == "":
                        params[f"p{i}"] = None
                    elif col_types[clean_col] == "BIGINT":
                        params[f"p{i}"] = int(val)
                    elif col_types[clean_col] == "DOUBLE PRECISION":
                        params[f"p{i}"] = float(val)
                    else:
                        params[f"p{i}"] = val
                batch.append(params)

            await conn.execute(
                text(f'INSERT INTO "{clean_table}" ({cols_insert}) VALUES ({placeholders});'),
                batch,
            )
            await conn.execute(text(f'GRANT SELECT ON "{clean_table}" TO analyst_readonly;'))

        self.uploaded_tables[clean_table] = set(col_names_list)
        return {"table_name": clean_table, "columns": col_names_list, "rows_inserted": len(rows)}

    async def delete_table(self, table_name: str) -> Dict[str, Any]:
        """Drops a user-uploaded table from PostgreSQL."""
        clean_table = re.sub(r"[^a-z0-9_]", "_", table_name.strip().lower()).strip("_")
        if clean_table in {"users", "password_reset_tokens"}:
            raise ValueError("Cannot delete internal authentication tables.")
        async with self.engine.begin() as conn:
            await conn.execute(text(f'DROP TABLE IF EXISTS "{clean_table}" CASCADE;'))
        self.uploaded_tables.pop(clean_table, None)
        return {"success": True, "deleted_table": clean_table}

    async def get_full_schema(self) -> Dict[str, Any]:
        """Retrieves full relational schema catalog."""
        async with self.engine.connect() as conn:
            inspector = SchemaInspector(conn)
            return await inspector.get_full_schema(extra_tables=set(self.uploaded_tables.keys()))

    async def list_tables(self) -> List[str]:
        """Returns list of allowed business table names."""
        async with self.engine.connect() as conn:
            inspector = SchemaInspector(conn)
            return await inspector.get_tables(extra_tables=set(self.uploaded_tables.keys()))

    async def get_table_info(self, table_name: str) -> Optional[Dict[str, Any]]:
        """Retrieves single table definition if within allowed tables."""
        if table_name.lower() not in settings.allowed_tables_set:
            return None
        async with self.engine.connect() as conn:
            inspector = SchemaInspector(conn)
            return await inspector.get_table_details(table_name.lower())

database_service = DatabaseService()
