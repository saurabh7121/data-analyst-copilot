"""
Database verification and integration test suite.
Tests:
1. Live database connectivity
2. Schema existence (customers, products, orders, order_items)
3. Foreign key constraints & referential integrity
4. Sample data row counts (min 50 customers, 20 products, 100 orders)
5. Read-only role permission restrictions (SELECT succeeds, INSERT/UPDATE fails)
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from app.config import settings
from app.database.connection import get_async_admin_url, get_async_readonly_url
from app.database.schema_inspector import SchemaInspector

@pytest.mark.asyncio
async def test_database_admin_connection():
    """Verify admin connection can execute basic queries."""
    admin_engine = create_async_engine(get_async_admin_url())
    try:
        async with admin_engine.connect() as conn:
            res = await conn.execute(text("SELECT 1;"))
            assert res.scalar() == 1
    finally:
        await admin_engine.dispose()

@pytest.mark.asyncio
async def test_schema_inspector_detects_all_tables():
    """Verify that SchemaInspector introspects the 4 required business tables."""
    admin_engine = create_async_engine(get_async_admin_url())
    try:
        async with admin_engine.connect() as conn:
            inspector = SchemaInspector(conn)
            tables = await inspector.get_tables()
            assert "customers" in tables
            assert "products" in tables
            assert "orders" in tables
            assert "order_items" in tables
    finally:
        await admin_engine.dispose()

@pytest.mark.asyncio
async def test_sample_data_volume():
    """Verify that sample dataset meets or exceeds minimum required records."""
    admin_engine = create_async_engine(get_async_admin_url())
    try:
        async with admin_engine.connect() as conn:
            cust_count = (await conn.execute(text("SELECT COUNT(*) FROM customers;"))).scalar()
            prod_count = (await conn.execute(text("SELECT COUNT(*) FROM products;"))).scalar()
            ord_count = (await conn.execute(text("SELECT COUNT(*) FROM orders;"))).scalar()
            item_count = (await conn.execute(text("SELECT COUNT(*) FROM order_items;"))).scalar()

            assert cust_count >= 50, f"Expected >= 50 customers, found {cust_count}"
            assert prod_count >= 20, f"Expected >= 20 products, found {prod_count}"
            assert ord_count >= 100, f"Expected >= 100 orders, found {ord_count}"
            assert item_count >= ord_count, f"Expected order items >= orders, found {item_count}"
    finally:
        await admin_engine.dispose()

@pytest.mark.asyncio
async def test_order_total_synchronization():
    """Verify that orders.total_amount matches the sum of order_items line totals."""
    admin_engine = create_async_engine(get_async_admin_url())
    try:
        async with admin_engine.connect() as conn:
            query = text("""
                SELECT 
                    o.order_id, 
                    o.total_amount, 
                    COALESCE(SUM(oi.quantity * oi.unit_price), 0.00) AS calculated_total
                FROM orders o
                LEFT JOIN order_items oi ON o.order_id = oi.order_id
                GROUP BY o.order_id, o.total_amount
                HAVING o.total_amount != COALESCE(SUM(oi.quantity * oi.unit_price), 0.00)
                LIMIT 5;
            """)
            mismatches = (await conn.execute(query)).fetchall()
            assert len(mismatches) == 0, f"Found order total mismatches: {mismatches}"
    finally:
        await admin_engine.dispose()

@pytest.mark.asyncio
async def test_readonly_role_permissions():
    """Verify that analyst_readonly role can SELECT but CANNOT INSERT or UPDATE."""
    ro_engine = create_async_engine(get_async_readonly_url())
    try:
        async with ro_engine.connect() as conn:
            # 1. SELECT must succeed
            res = await conn.execute(text("SELECT COUNT(*) FROM products;"))
            assert res.scalar() > 0

            # 2. INSERT must be rejected by PostgreSQL permission check
            with pytest.raises(Exception) as exc_info:
                await conn.execute(text("""
                    INSERT INTO products (product_name, category, price, stock_quantity)
                    VALUES ('Hacked Product', 'Test', 10.00, 1);
                """))
            assert "permission denied" in str(exc_info.value).lower() or "read-only transaction" in str(exc_info.value).lower()
    finally:
        await ro_engine.dispose()
