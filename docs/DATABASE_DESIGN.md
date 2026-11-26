# Database Design Specification
## Data Analyst Copilot (Text-to-SQL)

---

## 1. Database Overview (Day 2 Implemented Schema)

The core relational dataset for **Data Analyst Copilot** models a normalized e-commerce enterprise. It contains transactional sales records, customer demographic segments, product catalog items, and order line items.

In accordance with Phase 2 implementation, the core business tables are:
1. `customers` (55 records across 50 cities)
2. `products` (25 records across 5 categories)
3. `orders` (120 orders with real e-commerce status distributions)
4. `order_items` (250+ line items synchronized with `orders.total_amount`)
5. Database security role: `analyst_readonly` with restricted `SELECT` privileges.

---

## 2. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "places"
    CATEGORIES ||--o{ PRODUCTS : "contains"
    PRODUCTS ||--o{ ORDER_ITEMS : "ordered_in"
    ORDERS ||--|{ ORDER_ITEMS : "consists_of"
    ORDERS ||--o{ PAYMENTS : "paid_by"

    CUSTOMERS {
        int customer_id PK
        varchar first_name
        varchar last_name
        varchar email
        varchar phone
        varchar city
        varchar state
        varchar country
        varchar postal_code
        varchar customer_segment
        timestamp created_at
    }

    CATEGORIES {
        int category_id PK
        varchar category_name
        varchar description
        int parent_category_id FK
    }

    PRODUCTS {
        int product_id PK
        varchar product_name
        varchar sku
        int category_id FK
        numeric unit_price
        numeric cost_price
        int stock_quantity
        boolean is_active
        timestamp created_at
    }

    ORDERS {
        int order_id PK
        int customer_id FK
        timestamp order_date
        varchar order_status
        numeric total_amount
        numeric shipping_amount
        numeric discount_amount
        varchar shipping_city
        varchar shipping_state
        varchar shipping_country
    }

    ORDER_ITEMS {
        int order_item_id PK
        int order_id FK
        int product_id FK
        int quantity
        numeric unit_price
        numeric discount
        numeric total_price
    }

    PAYMENTS {
        int payment_id PK
        int order_id FK
        timestamp payment_date
        numeric amount
        varchar payment_method
        varchar payment_status
    }

    QUERY_HISTORY {
        uuid history_id PK
        text natural_query
        text generated_sql
        boolean is_valid
        int execution_time_ms
        int row_count
        text error_message
        text chart_type
        timestamp created_at
    }
```

---

## 3. Detailed Table Schema Definitions

### 3.1 Table: `customers`
Stores customer demographics, contact information, geographic location, and commercial segmentation.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `customer_id` | `SERIAL` | `PRIMARY KEY` | Unique customer identifier |
| `first_name` | `VARCHAR(50)` | `NOT NULL` | Customer's first name |
| `last_name` | `VARCHAR(50)` | `NOT NULL` | Customer's last name |
| `email` | `VARCHAR(100)` | `NOT NULL UNIQUE` | Email address (unique) |
| `phone` | `VARCHAR(20)` | `NULL` | Contact phone number |
| `city` | `VARCHAR(50)` | `NOT NULL` | Billing/residence city |
| `state` | `VARCHAR(50)` | `NULL` | Billing/residence state or region |
| `country` | `VARCHAR(50)` | `NOT NULL DEFAULT 'USA'` | Country |
| `postal_code` | `VARCHAR(20)` | `NULL` | Postal code |
| `customer_segment` | `VARCHAR(30)` | `NOT NULL DEFAULT 'Consumer'` | Values: 'Consumer', 'Corporate', 'Small Business' |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | Account creation timestamp |

### 3.2 Table: `categories`
Hierarchical product categories for merchandise grouping.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `category_id` | `SERIAL` | `PRIMARY KEY` | Unique category identifier |
| `category_name` | `VARCHAR(50)` | `NOT NULL UNIQUE` | Category name (e.g., 'Electronics', 'Footwear') |
| `description` | `TEXT` | `NULL` | Category overview |
| `parent_category_id` | `INTEGER` | `REFERENCES categories(category_id)` | Self-referencing FK for subcategories |

### 3.3 Table: `products`
Master catalog items, including pricing, SKU codes, and inventory levels.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `product_id` | `SERIAL` | `PRIMARY KEY` | Unique product identifier |
| `product_name` | `VARCHAR(100)` | `NOT NULL` | Commercial product title |
| `sku` | `VARCHAR(50)` | `NOT NULL UNIQUE` | Stock Keeping Unit identifier |
| `category_id` | `INTEGER` | `NOT NULL REFERENCES categories(category_id)` | Foreign key to `categories` |
| `unit_price` | `NUMERIC(10,2)` | `NOT NULL CHECK (unit_price >= 0)` | Retail selling price |
| `cost_price` | `NUMERIC(10,2)` | `NOT NULL CHECK (cost_price >= 0)` | Wholesale acquisition cost |
| `stock_quantity` | `INTEGER` | `NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0)` | Current units in stock |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` | Active selling status |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | Product creation date |

### 3.4 Table: `orders`
Header-level commercial transaction data.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `order_id` | `SERIAL` | `PRIMARY KEY` | Unique order identifier |
| `customer_id` | `INTEGER` | `NOT NULL REFERENCES customers(customer_id)` | Foreign key to `customers` |
| `order_date` | `TIMESTAMPTZ` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | Timestamp order was placed |
| `order_status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'Pending'` | Values: 'Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled' |
| `total_amount` | `NUMERIC(12,2)` | `NOT NULL CHECK (total_amount >= 0)` | Gross order total |
| `shipping_amount` | `NUMERIC(8,2)` | `NOT NULL DEFAULT 0.00` | Freight charges |
| `discount_amount` | `NUMERIC(8,2)` | `NOT NULL DEFAULT 0.00` | Applied order discounts |
| `shipping_city` | `VARCHAR(50)` | `NOT NULL` | Delivery destination city |
| `shipping_state` | `VARCHAR(50)` | `NULL` | Delivery destination state |
| `shipping_country` | `VARCHAR(50)` | `NOT NULL DEFAULT 'USA'` | Delivery destination country |

### 3.5 Table: `order_items`
Line-item transactional records connecting orders with specific products.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `order_item_id` | `SERIAL` | `PRIMARY KEY` | Unique line item identifier |
| `order_id` | `INTEGER` | `NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE` | Parent order reference |
| `product_id` | `INTEGER` | `NOT NULL REFERENCES products(product_id)` | Purchased product reference |
| `quantity` | `INTEGER` | `NOT NULL CHECK (quantity > 0)` | Quantity purchased |
| `unit_price` | `NUMERIC(10,2)` | `NOT NULL CHECK (unit_price >= 0)` | Unit price at time of purchase |
| `discount` | `NUMERIC(6,2)` | `NOT NULL DEFAULT 0.00` | Item-level discount |
| `total_price` | `NUMERIC(12,2)` | `NOT NULL CHECK (total_price >= 0)` | Final line price: (quantity * unit_price) - discount |

### 3.6 Table: `payments`
Financial settlement events associated with customer orders.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `payment_id` | `SERIAL` | `PRIMARY KEY` | Unique payment identifier |
| `order_id` | `INTEGER` | `NOT NULL REFERENCES orders(order_id)` | Order associated with payment |
| `payment_date` | `TIMESTAMPTZ` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | Transaction execution timestamp |
| `amount` | `NUMERIC(12,2)` | `NOT NULL CHECK (amount > 0)` | Payment transaction amount |
| `payment_method` | `VARCHAR(30)` | `NOT NULL` | Values: 'Credit Card', 'PayPal', 'Wire Transfer', 'Apple Pay' |
| `payment_status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'Completed'` | Values: 'Pending', 'Completed', 'Failed', 'Refunded' |

### 3.7 Table: `query_history` (Application Metadata)
Stores queries generated by the AI, validation results, and execution statistics.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `history_id` | `UUID` | `PRIMARY KEY DEFAULT gen_random_uuid()` | Unique log identifier |
| `natural_query` | `TEXT` | `NOT NULL` | User's natural language input |
| `generated_sql` | `TEXT` | `NOT NULL` | SQL statement produced by the LLM |
| `is_valid` | `BOOLEAN` | `NOT NULL` | True if passed AST validation |
| `execution_time_ms` | `INTEGER` | `NULL` | Database round-trip time in milliseconds |
| `row_count` | `INTEGER` | `NULL` | Number of rows returned |
| `error_message` | `TEXT` | `NULL` | Exception details if execution failed |
| `chart_type` | `VARCHAR(20)` | `NULL` | Selected visualization (bar, line, etc.) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | Timestamp of execution |

---

## 4. Indexing & Optimization Strategy

To support fast analytical aggregations and ensure sub-second response times:

```sql
-- Indexes on Foreign Keys for high-performance JOIN operations
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_products_category_id ON products(category_id);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_order_items_product_id ON order_items(product_id);
CREATE INDEX idx_payments_order_id ON payments(order_id);

-- Indexes for Temporal & Status Filtering
CREATE INDEX idx_orders_order_date ON orders(order_date);
CREATE INDEX idx_orders_status ON orders(order_status);
CREATE INDEX idx_payments_date ON payments(payment_date);

-- Composite Index for Common Aggregation Pattern (Customer spend by date)
CREATE INDEX idx_orders_cust_date_amount ON orders(customer_id, order_date, total_amount);
```

---

## 5. Complete Database Initialization Script (`init.sql`)

```sql
-- =========================================================================
-- DATABASE INITIALIZATION SCRIPT FOR DATA ANALYST COPILOT
-- Dialect: PostgreSQL 15+
-- =========================================================================

-- Enable pgcrypto for UUID generation if needed
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Drop existing tables in reverse dependency order (for clean setup)
DROP TABLE IF EXISTS query_history CASCADE;
DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

-- 1. Customers Table
CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    phone VARCHAR(20),
    city VARCHAR(50) NOT NULL,
    state VARCHAR(50),
    country VARCHAR(50) NOT NULL DEFAULT 'USA',
    postal_code VARCHAR(20),
    customer_segment VARCHAR(30) NOT NULL DEFAULT 'Consumer',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Categories Table
CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    parent_category_id INTEGER REFERENCES categories(category_id) ON DELETE SET NULL
);

-- 3. Products Table
CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    sku VARCHAR(50) NOT NULL UNIQUE,
    category_id INTEGER NOT NULL REFERENCES categories(category_id),
    unit_price NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
    cost_price NUMERIC(10,2) NOT NULL CHECK (cost_price >= 0),
    stock_quantity INTEGER NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. Orders Table
CREATE TABLE orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    order_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    order_status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    total_amount NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
    shipping_amount NUMERIC(8,2) NOT NULL DEFAULT 0.00,
    discount_amount NUMERIC(8,2) NOT NULL DEFAULT 0.00,
    shipping_city VARCHAR(50) NOT NULL,
    shipping_state VARCHAR(50),
    shipping_country VARCHAR(50) NOT NULL DEFAULT 'USA'
);

-- 5. Order Items Table
CREATE TABLE order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
    discount NUMERIC(6,2) NOT NULL DEFAULT 0.00,
    total_price NUMERIC(12,2) NOT NULL CHECK (total_price >= 0)
);

-- 6. Payments Table
CREATE TABLE payments (
    payment_id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id),
    payment_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    payment_method VARCHAR(30) NOT NULL,
    payment_status VARCHAR(20) NOT NULL DEFAULT 'Completed'
);

-- 7. Query History Audit Table
CREATE TABLE query_history (
    history_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    natural_query TEXT NOT NULL,
    generated_sql TEXT NOT NULL,
    is_valid BOOLEAN NOT NULL,
    execution_time_ms INTEGER,
    row_count INTEGER,
    error_message TEXT,
    chart_type VARCHAR(20),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_products_category_id ON products(category_id);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_order_items_product_id ON order_items(product_id);
CREATE INDEX idx_payments_order_id ON payments(order_id);
CREATE INDEX idx_orders_order_date ON orders(order_date);
CREATE INDEX idx_orders_status ON orders(order_status);

-- =========================================================================
-- SEED SAMPLE DATASET
-- =========================================================================

-- Seed Categories
INSERT INTO categories (category_id, category_name, description) VALUES
(1, 'Electronics', 'Consumer electronic devices, computers, and accessories'),
(2, 'Footwear', 'Athletic, casual, and formal shoes'),
(3, 'Apparel', 'Men and women casual and formal clothing'),
(4, 'Home & Kitchen', 'Home appliances, cookware, and furniture');

-- Seed Products
INSERT INTO products (product_id, product_name, sku, category_id, unit_price, cost_price, stock_quantity) VALUES
(1, 'MacBook Pro 16-inch', 'TECH-MBP-16', 1, 2499.00, 1950.00, 45),
(2, 'Sony WH-1000XM5 Headphones', 'TECH-SNY-XM5', 1, 399.00, 240.00, 120),
(3, 'Dell UltraSharp 27 4K Monitor', 'TECH-DLL-U27', 1, 649.00, 480.00, 30),
(4, 'Nike Air Zoom Pegasus', 'SHOE-NKE-PEG', 2, 130.00, 55.00, 210),
(5, 'Adidas Ultraboost Light', 'SHOE-ADS-UB', 2, 190.00, 85.00, 85),
(6, 'Patagonia Better Sweater Fleece', 'APPR-PAT-BS', 3, 149.00, 60.00, 95),
(7, 'Breville Barista Touch Espresso', 'HOME-BRV-ESP', 4, 999.00, 620.00, 25),
(8, 'Dyson V15 Cordless Vacuum', 'HOME-DYS-V15', 4, 749.00, 480.00, 40);

-- Seed Customers
INSERT INTO customers (customer_id, first_name, last_name, email, city, state, country, customer_segment) VALUES
(1, 'Alice', 'Morgan', 'alice.morgan@example.com', 'New York', 'NY', 'USA', 'Corporate'),
(2, 'David', 'Chen', 'david.chen@example.com', 'San Francisco', 'CA', 'USA', 'Consumer'),
(3, 'Elena', 'Rostova', 'elena.rostova@example.com', 'Chicago', 'IL', 'USA', 'Small Business'),
(4, 'Marcus', 'Johnson', 'marcus.j@example.com', 'Austin', 'TX', 'USA', 'Consumer'),
(5, 'Sophia', 'Patel', 'sophia.patel@example.com', 'Seattle', 'WA', 'USA', 'Corporate');

-- Seed Orders
INSERT INTO orders (order_id, customer_id, order_date, order_status, total_amount, shipping_amount, discount_amount, shipping_city, shipping_state) VALUES
(101, 1, '2026-08-15 10:30:00Z', 'Delivered', 2898.00, 25.00, 100.00, 'New York', 'NY'),
(102, 2, '2026-09-02 14:15:00Z', 'Delivered', 130.00, 10.00, 0.00, 'San Francisco', 'CA'),
(103, 3, '2026-09-18 09:45:00Z', 'Delivered', 999.00, 30.00, 50.00, 'Chicago', 'IL'),
(104, 4, '2026-10-05 16:20:00Z', 'Delivered', 548.00, 15.00, 20.00, 'Austin', 'TX'),
(105, 5, '2026-10-12 11:00:00Z', 'Delivered', 3148.00, 35.00, 150.00, 'Seattle', 'WA'),
(106, 1, '2026-11-01 13:50:00Z', 'Processing', 749.00, 20.00, 0.00, 'New York', 'NY');

-- Seed Order Items
INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount, total_price) VALUES
(101, 1, 1, 2499.00, 100.00, 2399.00),
(101, 2, 1, 399.00, 0.00, 399.00),
(102, 4, 1, 130.00, 0.00, 130.00),
(103, 7, 1, 999.00, 50.00, 949.00),
(104, 2, 1, 399.00, 20.00, 379.00),
(104, 6, 1, 149.00, 0.00, 149.00),
(105, 1, 1, 2499.00, 150.00, 2349.00),
(105, 3, 1, 649.00, 0.00, 649.00),
(106, 8, 1, 749.00, 0.00, 749.00);

-- Seed Payments
INSERT INTO payments (order_id, payment_date, amount, payment_method, payment_status) VALUES
(101, '2026-08-15 10:32:00Z', 2898.00, 'Credit Card', 'Completed'),
(102, '2026-09-02 14:16:00Z', 130.00, 'PayPal', 'Completed'),
(103, '2026-09-18 09:47:00Z', 999.00, 'Wire Transfer', 'Completed'),
(104, '2026-10-05 16:21:00Z', 548.00, 'Credit Card', 'Completed'),
(105, '2026-10-12 11:02:00Z', 3148.00, 'Credit Card', 'Completed'),
(106, '2026-11-01 13:51:00Z', 749.00, 'Apple Pay', 'Completed');

-- Synchronize sequences with loaded sample IDs
SELECT setval('customers_customer_id_seq', (SELECT MAX(customer_id) FROM customers));
SELECT setval('categories_category_id_seq', (SELECT MAX(category_id) FROM categories));
SELECT setval('products_product_id_seq', (SELECT MAX(product_id) FROM products));
SELECT setval('orders_order_id_seq', (SELECT MAX(order_id) FROM orders));
