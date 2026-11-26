"""
Comprehensive Security and SQLGlot AST Validation Test Suite.
Tests:
1. Valid analytical queries (aggregations, joins, group by, order by, limit).
2. Prohibited DDL/DML operations (DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE).
3. Multi-statement injection attacks (semicolons, comments hiding statements).
4. Unauthorized table and system catalog access (pg_catalog, information_schema).
5. Unauthorized column access.
6. Dangerous function execution (pg_sleep, termination functions).
7. Automatic LIMIT injection and clamping (LIMIT <= 100).
"""

import pytest
from app.services.sql_validator import sql_validator, SQLSecurityException

# ==============================================================================
# 1. VALID ANALYTICAL QUERIES
# ==============================================================================

@pytest.mark.parametrize("valid_query", [
    "SELECT * FROM products LIMIT 5;",
    "SELECT name FROM customers;",
    "SELECT category, AVG(price) AS avg_price FROM products GROUP BY category;",
    "SELECT c.name, COUNT(o.order_id) AS total_orders FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.name;",
    "SELECT product_name, price FROM products WHERE price > 500 ORDER BY price DESC;",
    "SELECT order_id, total_amount FROM orders WHERE status = 'Delivered' LIMIT 20;",
    "SELECT item_id, quantity, unit_price FROM order_items WHERE quantity > 2;"
])
def test_valid_queries_allowed(valid_query):
    sanitized = sql_validator.validate_and_sanitize(valid_query)
    assert sanitized is not None
    assert "LIMIT" in sanitized
    assert "SELECT" in sanitized.upper()

def test_auto_limit_injection():
    """Verify that queries without LIMIT automatically receive LIMIT 100."""
    raw = "SELECT name, city FROM customers"
    sanitized = sql_validator.validate_and_sanitize(raw)
    assert "LIMIT 100" in sanitized

def test_limit_clamping():
    """Verify that queries with LIMIT > 100 are clamped to LIMIT 100."""
    raw = "SELECT * FROM products LIMIT 50000"
    sanitized = sql_validator.validate_and_sanitize(raw)
    assert "LIMIT 100" in sanitized
    assert "50000" not in sanitized

def test_preserves_smaller_limit():
    """Verify that user LIMIT <= 100 is preserved without modification."""
    raw = "SELECT * FROM products LIMIT 7"
    sanitized = sql_validator.validate_and_sanitize(raw)
    assert "LIMIT 7" in sanitized

# ==============================================================================
# 2. PROHIBITED OPERATIONS (DDL / DML)
# ==============================================================================

@pytest.mark.parametrize("prohibited_sql, expected_error", [
    ("DROP TABLE customers;", "NON_SELECT_OPERATION_PROHIBITED"),
    ("DELETE FROM customers;", "NON_SELECT_OPERATION_PROHIBITED"),
    ("UPDATE products SET price = 0;", "NON_SELECT_OPERATION_PROHIBITED"),
    ("INSERT INTO customers (name, email, city) VALUES ('Hacker', 'h@ex.com', 'NY');", "NON_SELECT_OPERATION_PROHIBITED"),
    ("ALTER TABLE products ADD COLUMN test TEXT;", "NON_SELECT_OPERATION_PROHIBITED"),
    ("TRUNCATE TABLE orders;", "NON_SELECT_OPERATION_PROHIBITED"),
    ("CREATE TABLE hacked (id int);", "NON_SELECT_OPERATION_PROHIBITED"),
    ("GRANT ALL ON customers TO public;", "NON_SELECT_OPERATION_PROHIBITED"),
    ("REVOKE SELECT ON products FROM analyst_readonly;", "NON_SELECT_OPERATION_PROHIBITED"),
])
def test_prohibited_ddl_dml_rejected(prohibited_sql, expected_error):
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize(prohibited_sql)
    assert exc_info.value.error_code == expected_error

# ==============================================================================
# 3. MULTI-STATEMENT INJECTIONS & COMMENT MASKING
# ==============================================================================

@pytest.mark.parametrize("multi_sql", [
    "SELECT * FROM products; DROP TABLE customers;",
    "SELECT 1; SELECT 2;",
    "SELECT * FROM orders; DELETE FROM order_items WHERE 1=1;",
    "SELECT * FROM products; -- comment\nDROP TABLE customers;"
])
def test_multiple_statements_rejected(multi_sql):
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize(multi_sql)
    assert exc_info.value.error_code in ("MULTIPLE_STATEMENTS_PROHIBITED", "NON_SELECT_OPERATION_PROHIBITED")

# ==============================================================================
# 4. UNAUTHORIZED TABLES & SYSTEM CATALOG ACCESS
# ==============================================================================

@pytest.mark.parametrize("unauthorized_sql, expected_error", [
    ("SELECT * FROM unauthorized_table;", "UNAUTHORIZED_TABLE_ACCESS"),
    ("SELECT * FROM users;", "UNAUTHORIZED_TABLE_ACCESS"),
    ("SELECT * FROM pg_catalog.pg_tables;", "SYSTEM_CATALOG_ACCESS_FORBIDDEN"),
    ("SELECT * FROM pg_user;", "SYSTEM_CATALOG_ACCESS_FORBIDDEN"),
    ("SELECT * FROM pg_shadow;", "SYSTEM_CATALOG_ACCESS_FORBIDDEN"),
    ("SELECT * FROM information_schema.tables;", "SYSTEM_CATALOG_ACCESS_FORBIDDEN"),
    ("SELECT * FROM information_schema.columns;", "SYSTEM_CATALOG_ACCESS_FORBIDDEN")
])
def test_unauthorized_tables_rejected(unauthorized_sql, expected_error):
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize(unauthorized_sql)
    assert exc_info.value.error_code == expected_error

# ==============================================================================
# 5. UNAUTHORIZED COLUMN ACCESS
# ==============================================================================

def test_unauthorized_column_rejected():
    raw = "SELECT secret_password_hash FROM customers;"
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize(raw)
    assert exc_info.value.error_code == "UNAUTHORIZED_COLUMN_ACCESS"

def test_qualified_unauthorized_column_rejected():
    raw = "SELECT products.social_security_number FROM products;"
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize(raw)
    assert exc_info.value.error_code == "UNAUTHORIZED_COLUMN_ACCESS"

# ==============================================================================
# 6. DANGEROUS FUNCTIONS & EMBEDDED ATTACKS
# ==============================================================================

@pytest.mark.parametrize("malicious_func_sql", [
    "SELECT pg_sleep(100);",
    "SELECT pg_sleep(5) FROM products;",
    "SELECT pg_terminate_backend(1234);",
    "SELECT dblink_exec('host=evil.com', 'DROP TABLE customers');"
])
def test_dangerous_functions_rejected(malicious_func_sql):
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize(malicious_func_sql)
    assert exc_info.value.error_code == "PROHIBITED_FUNCTION_CALL"

def test_malicious_cte_rejected():
    """Verify that a data-modifying CTE wrapped in a SELECT is caught and rejected."""
    cte_attack = """
    WITH deleted_orders AS (
        DELETE FROM orders WHERE order_id = 1 RETURNING *
    )
    SELECT * FROM deleted_orders;
    """
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize(cte_attack)
    assert exc_info.value.error_code == "PROHIBITED_OPERATION_DETECTED"
