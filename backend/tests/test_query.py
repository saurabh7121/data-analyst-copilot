import pytest
from app.services.sql_validator import sql_validator, SQLSecurityException

def test_query_service_allows_clean_select():
    sql = "SELECT product_name, price FROM products"
    safe_sql = sql_validator.validate_and_sanitize(sql)
    assert "LIMIT 100" in safe_sql
    assert "SELECT" in safe_sql.upper()

def test_query_service_clamps_excessive_limit():
    sql = "SELECT * FROM orders LIMIT 5000"
    safe_sql = sql_validator.validate_and_sanitize(sql)
    assert "LIMIT 100" in safe_sql
    assert "5000" not in safe_sql

def test_query_service_preserves_smaller_limit():
    sql = "SELECT * FROM orders LIMIT 5"
    safe_sql = sql_validator.validate_and_sanitize(sql)
    assert "LIMIT 5" in safe_sql

def test_query_service_rejects_empty_sql():
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize("   ")
    assert exc_info.value.error_code == "EMPTY_QUERY"

def test_query_service_rejects_multiple_statements():
    with pytest.raises(SQLSecurityException) as exc_info:
        sql_validator.validate_and_sanitize("SELECT 1; DROP TABLE customers;")
    assert exc_info.value.error_code in ("MULTIPLE_STATEMENTS_PROHIBITED", "NON_SELECT_OPERATION_PROHIBITED")

@pytest.mark.parametrize("malicious_sql", [
    "INSERT INTO customers (name, email, city) VALUES ('Bad', 'b@ex.com', 'NY');",
    "UPDATE products SET price = 0;",
    "DELETE FROM orders WHERE order_id = 1;",
    "DROP TABLE order_items;",
    "TRUNCATE TABLE customers;",
    "ALTER TABLE products ADD COLUMN test TEXT;",
    "SELECT pg_sleep(10);"
])
def test_query_service_rejects_non_select_operations(malicious_sql):
    with pytest.raises(SQLSecurityException):
        sql_validator.validate_and_sanitize(malicious_sql)
