"""
Schema introspection utility.
Queries PostgreSQL's standard `information_schema` and `pg_catalog` asynchronously
to introspect tables, columns, data types, nullability, primary keys, and foreign keys.
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy import text
from app.config import settings

class SchemaInspector:
    def __init__(self, connection: AsyncConnection):
        self.connection = connection

    async def get_tables(self, extra_tables: Optional[set] = None) -> List[str]:
        """Retrieves list of user tables, excluding internal auth tables."""
        query = text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
              AND table_type = 'BASE TABLE'
            ORDER BY table_name;
        """)
        result = await self.connection.execute(query)
        all_tables = [row[0] for row in result.fetchall()]
        internal_tables = {"users", "password_reset_tokens"}
        return [t for t in all_tables if t not in internal_tables]

    async def get_table_details(self, table_name: str) -> Optional[Dict[str, Any]]:
        """Retrieves full column, primary key, and foreign key details for a specific table."""
        # 1. Fetch column metadata
        col_query = text("""
            SELECT 
                column_name, 
                data_type, 
                is_nullable, 
                column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' 
              AND table_name = :table_name
            ORDER BY ordinal_position;
        """)
        col_res = await self.connection.execute(col_query, {"table_name": table_name})
        col_rows = col_res.fetchall()
        if not col_rows:
            return None

        # 2. Fetch Primary Keys
        pk_query = text("""
            SELECT kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'PRIMARY KEY'
              AND tc.table_schema = 'public'
              AND tc.table_name = :table_name;
        """)
        pk_res = await self.connection.execute(pk_query, {"table_name": table_name})
        primary_keys = {row[0] for row in pk_res.fetchall()}

        # 3. Fetch Foreign Keys
        fk_query = text("""
            SELECT
                kcu.column_name,
                ccu.table_name AS foreign_table_name,
                ccu.column_name AS foreign_column_name
            FROM information_schema.table_constraints AS tc
            JOIN information_schema.key_column_usage AS kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage AS ccu
              ON ccu.constraint_name = tc.constraint_name
              AND ccu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY'
              AND tc.table_schema = 'public'
              AND tc.table_name = :table_name;
        """)
        fk_res = await self.connection.execute(fk_query, {"table_name": table_name})
        foreign_keys = [
            {
                "column": row[0],
                "foreign_table": row[1],
                "foreign_column": row[2]
            }
            for row in fk_res.fetchall()
        ]

        columns = []
        for r in col_rows:
            col_name = r[0]
            columns.append({
                "column_name": col_name,
                "data_type": r[1],
                "is_nullable": r[2] == "YES",
                "is_primary_key": col_name in primary_keys,
                "default": r[3]
            })

        return {
            "table_name": table_name,
            "columns": columns,
            "primary_keys": list(primary_keys),
            "foreign_keys": foreign_keys
        }

    async def get_full_schema(self, extra_tables: Optional[set] = None) -> Dict[str, Any]:
        """Introspects all allowed tables to build the full schema catalog."""
        tables = await self.get_tables(extra_tables=extra_tables)
        schema_catalog = []
        for tbl in tables:
            details = await self.get_table_details(tbl)
            if details:
                schema_catalog.append(details)
        return {
            "database": settings.DB_NAME,
            "tables_count": len(schema_catalog),
            "tables": schema_catalog
        }
