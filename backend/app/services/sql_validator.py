"""
Enterprise-grade SQL validation and security guardrail engine.
Uses SQLGlot to parse incoming SQL into an Abstract Syntax Tree (AST),
inspecting statements, tables, columns, expressions, and functions before
allowing any query near PostgreSQL.
"""

from typing import Set, Dict, Any, List, Optional
import sqlglot
from sqlglot import exp
from app.config import settings
from app.utils.security_logger import log_security_event

class SQLSecurityException(Exception):
    def __init__(self, message: str, error_code: str = "SQL_SECURITY_VIOLATION"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code

# Strict Schema Allow-List: Table -> Set of approved column names
SCHEMA_ALLOW_LIST: Dict[str, Set[str]] = {
    "customers": {
        "customer_id", "name", "email", "city", "country", "created_at"
    },
    "products": {
        "product_id", "product_name", "category", "price", "stock_quantity", "created_at"
    },
    "orders": {
        "order_id", "customer_id", "order_date", "status", "total_amount"
    },
    "order_items": {
        "item_id", "order_id", "product_id", "quantity", "unit_price"
    }
}

ALLOWED_TABLES: Set[str] = set(SCHEMA_ALLOW_LIST.keys())

# Dangerous PostgreSQL functions and system calls that must be blocked
BLOCKED_FUNCTIONS: Set[str] = {
    "pg_sleep",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_rotate_logfile",
    "dblink_exec",
    "query_to_xml",
    "lo_export",
    "lo_import",
    "lo_unlink",
    "current_setting",
    "set_config"
}

# Blocked AST Node Types (Data Definition, Data Manipulation, Admin commands)
PROHIBITED_AST_NODES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    getattr(exp, "TruncateTable", exp.Command),
    exp.Command,
    exp.Transaction,
    exp.Commit,
    exp.Rollback,
    exp.Grant,
    exp.Revoke,
    exp.Schema,
    exp.Pragma
)

class SQLValidator:
    """
    AST-based SQL Validator using SQLGlot for PostgreSQL dialect.
    """

    def parse_sql(self, raw_sql: str) -> List[exp.Expression]:
        """Parses raw SQL text into a list of SQLGlot AST expressions."""
        if not raw_sql or not raw_sql.strip():
            raise SQLSecurityException("SQL query cannot be empty.", "EMPTY_QUERY")

        try:
            # Parse using PostgreSQL dialect
            statements = sqlglot.parse(raw_sql.strip(), read="postgres")
            # Filter out empty or None expressions (e.g. from trailing semicolons)
            valid_statements = [s for s in statements if s is not None]
            if not valid_statements:
                raise SQLSecurityException("No valid SQL expression found.", "EMPTY_QUERY")
            return valid_statements
        except sqlglot.errors.ParseError as e:
            raise SQLSecurityException(
                f"SQL Syntax Error: Unable to parse query. Details: {str(e)}",
                "SQL_SYNTAX_ERROR"
            )
        except Exception as e:
            raise SQLSecurityException(
                f"SQL Parsing Error: {str(e)}",
                "SQL_PARSING_FAILED"
            )

    def validate_single_statement(self, statements: List[exp.Expression]) -> exp.Expression:
        """Enforces that exactly ONE SQL statement is submitted (prevents chained attacks)."""
        if len(statements) > 1:
            raise SQLSecurityException(
                "Multiple SQL statements are strictly prohibited.",
                "MULTIPLE_STATEMENTS_PROHIBITED"
            )
        return statements[0]

    def validate_statement_type(self, expression: exp.Expression) -> None:
        """Verifies that the statement root is strictly a SELECT or UNION of SELECTs."""
        if not isinstance(expression, (exp.Select, exp.Union)):
            root_name = expression.key.upper() if hasattr(expression, "key") else "UNKNOWN"
            raise SQLSecurityException(
                f"Security Violation: Query root must be a SELECT statement. Got prohibited operation '{root_name}'.",
                "NON_SELECT_OPERATION_PROHIBITED"
            )

        # Walk the AST tree to ensure no prohibited DML/DDL nodes are embedded inside subqueries or CTEs
        for node in expression.walk():
            if isinstance(node, PROHIBITED_AST_NODES):
                op_name = node.key.upper() if hasattr(node, "key") else "PROHIBITED"
                raise SQLSecurityException(
                    f"Security Violation: Prohibited operation '{op_name}' detected inside query.",
                    "PROHIBITED_OPERATION_DETECTED"
                )

            # Block dangerous functions
            if isinstance(node, exp.Anonymous):
                func_name = node.name.lower()
                if func_name in BLOCKED_FUNCTIONS:
                    raise SQLSecurityException(
                        f"Security Violation: Prohibited function call '{func_name}' is not permitted.",
                        "PROHIBITED_FUNCTION_CALL"
                    )

    def validate_tables(self, expression: exp.Expression, allowed_tables: Optional[Set[str]] = None) -> Set[str]:
        """
        Extracts all tables referenced across the AST and checks them against the allow-list.
        Rejects system catalogs (pg_*, information_schema) and unapproved relations.
        """
        valid_tables = allowed_tables if allowed_tables is not None else ALLOWED_TABLES
        # Find all Table expressions
        table_nodes = expression.find_all(exp.Table)
        referenced_tables: Set[str] = set()

        for t in table_nodes:
            tbl_name = t.name.lower()
            tbl_db = t.db.lower() if t.db else None

            # Block explicit schema access to system catalogs
            if tbl_db and tbl_db in ("pg_catalog", "information_schema"):
                raise SQLSecurityException(
                    f"Security Violation: Access to system catalog schema '{tbl_db}' is forbidden.",
                    "SYSTEM_CATALOG_ACCESS_FORBIDDEN"
                )

            # Block pg_* prefix tables
            if tbl_name.startswith("pg_"):
                raise SQLSecurityException(
                    f"Security Violation: Access to system catalog table '{tbl_name}' is forbidden.",
                    "SYSTEM_CATALOG_ACCESS_FORBIDDEN"
                )

            # Check against approved table allow-list
            if tbl_name not in valid_tables:
                raise SQLSecurityException(
                    f"Security Violation: Table '{tbl_name}' is not in the approved analytics allow-list.",
                    "UNAUTHORIZED_TABLE_ACCESS"
                )

            referenced_tables.add(tbl_name)

        if not referenced_tables:
            # Standalone expressions like SELECT 1; are allowed, but if tables are referenced they must be valid
            pass

        return referenced_tables

    def validate_columns(
        self,
        expression: exp.Expression,
        referenced_tables: Set[str],
        schema_allow_list: Optional[Dict[str, Set[str]]] = None,
    ) -> None:
        """
        Inspects referenced Column nodes in the AST to verify they belong to approved tables.
        Handles qualified columns (e.g., products.price, p.price) and aliases cleanly.
        """
        active_schema = schema_allow_list if schema_allow_list is not None else SCHEMA_ALLOW_LIST
        # Build map of table aliases to table names
        alias_to_table: Dict[str, str] = {}
        for t in expression.find_all(exp.Table):
            t_name = t.name.lower()
            alias = t.alias.lower() if t.alias else t_name
            alias_to_table[alias] = t_name
            alias_to_table[t_name] = t_name

        # Inspect all Column expressions
        for col in expression.find_all(exp.Column):
            col_name = col.name.lower()
            col_table_ref = col.table.lower() if col.table else None

            # Wildcard '*' is permitted
            if col_name == "*":
                continue

            # If column is qualified with a table/alias (e.g. products.price or p.price)
            if col_table_ref:
                target_table = alias_to_table.get(col_table_ref)
                if not target_table:
                    # Could be CTE alias or unknown table
                    continue
                valid_cols = active_schema.get(target_table, set())
                if col_name not in valid_cols:
                    raise SQLSecurityException(
                        f"Security Violation: Column '{col_name}' does not exist on table '{target_table}'.",
                        "UNAUTHORIZED_COLUMN_ACCESS"
                    )
            else:
                # Unqualified column name: verify it exists in at least one of the referenced tables
                if referenced_tables:
                    exists_in_any = any(
                        col_name in active_schema.get(t, set())
                        for t in referenced_tables
                    )
                    # If not found in base schema, check if it is defined as an alias in SELECT or CTE
                    # to prevent false positives on generated aliases (e.g. SUM(...) AS total_revenue)
                    if not exists_in_any:
                        # Check aliases in the AST
                        known_aliases = {
                            a.alias.lower()
                            for a in expression.find_all(exp.Alias)
                            if a.alias
                        }
                        if col_name not in known_aliases:
                            raise SQLSecurityException(
                                f"Security Violation: Column '{col_name}' is not recognized in approved tables: {referenced_tables}.",
                                "UNAUTHORIZED_COLUMN_ACCESS"
                            )

    def validate_query_limit(self, expression: exp.Expression, max_rows: int = 100) -> exp.Expression:
        """
        Ensures the query has a LIMIT clause.
        If missing, appends LIMIT 100. If exceeding max_rows, clamps to max_rows.
        Returns modified AST expression.
        """
        limit_node = expression.find(exp.Limit)

        if limit_node is None:
            # Append LIMIT 100
            expression = expression.limit(max_rows)
        else:
            try:
                current_limit_val = int(limit_node.expression.this)
                if current_limit_val > max_rows:
                    limit_node.set("expression", exp.Literal.number(max_rows))
            except (ValueError, TypeError, AttributeError):
                limit_node.set("expression", exp.Literal.number(max_rows))

        return expression

    def validate_and_sanitize(
        self,
        raw_sql: str,
        dynamic_schema: Optional[Dict[str, Set[str]]] = None,
    ) -> str:
        """
        Master validation pipeline:
        1. Parse into AST
        2. Validate single statement
        3. Validate statement type (SELECT-only root, no DDL/DML)
        4. Validate table allow-list
        5. Validate column allow-list
        6. Apply/clamp LIMIT <= 100
        7. Transpile back into safe PostgreSQL SQL
        """
        try:
            statements = self.parse_sql(raw_sql)
            expression = self.validate_single_statement(statements)
            self.validate_statement_type(expression)
            allowed_tables = set(dynamic_schema.keys()) if dynamic_schema is not None else None
            referenced_tables = self.validate_tables(expression, allowed_tables=allowed_tables)
            self.validate_columns(expression, referenced_tables, schema_allow_list=dynamic_schema)
            bounded_expression = self.validate_query_limit(expression, max_rows=100)

            # Generate sanitized SQL string for PostgreSQL dialect
            sanitized_sql = bounded_expression.sql(dialect="postgres")
            log_security_event("SQL_VALIDATION", True, raw_sql)
            return sanitized_sql

        except SQLSecurityException as se:
            log_security_event("SQL_VALIDATION", False, raw_sql, rejection_reason=se.message)
            raise se
        except Exception as e:
            log_security_event("SQL_VALIDATION", False, raw_sql, rejection_reason=str(e))
            raise SQLSecurityException(f"SQL validation error: {str(e)}", "SQL_VALIDATION_ERROR")

sql_validator = SQLValidator()
