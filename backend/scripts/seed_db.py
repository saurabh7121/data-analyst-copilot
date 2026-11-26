"""
Seed script for Data Analyst Copilot e-commerce database.
Generates:
- 55 realistic customers across various cities
- 25 realistic products across 5 categories
- 120 realistic orders distributed across 6 months
- 250+ realistic order items with accurate unit prices and order total synchronizations.
"""

import os
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import psycopg

# Database connection URL (Admin credentials for seeding)
DB_ADMIN_URL = os.getenv(
    "DATABASE_ADMIN_URL",
    "postgresql://postgres:postgres@localhost:5432/analytics_db"
)

CUSTOMERS_DATA = [
    ("Alice Morgan", "alice.morgan@example.com", "New York", "USA"),
    ("David Chen", "david.chen@example.com", "San Francisco", "USA"),
    ("Elena Rostova", "elena.rostova@example.com", "Chicago", "USA"),
    ("Marcus Johnson", "marcus.j@example.com", "Austin", "USA"),
    ("Sophia Patel", "sophia.patel@example.com", "Seattle", "USA"),
    ("Liam Wilson", "liam.wilson@example.com", "Boston", "USA"),
    ("Olivia Taylor", "olivia.taylor@example.com", "Denver", "USA"),
    ("Noah Anderson", "noah.anderson@example.com", "Atlanta", "USA"),
    ("Emma Thomas", "emma.thomas@example.com", "Miami", "USA"),
    ("James Jackson", "james.jackson@example.com", "Dallas", "USA"),
    ("Ava White", "ava.white@example.com", "Phoenix", "USA"),
    ("William Harris", "william.harris@example.com", "San Diego", "USA"),
    ("Isabella Martin", "isabella.martin@example.com", "Portland", "USA"),
    ("Benjamin Clark", "benjamin.clark@example.com", "Minneapolis", "USA"),
    ("Mia Rodriguez", "mia.rodriguez@example.com", "Houston", "USA"),
    ("Lucas Lewis", "lucas.lewis@example.com", "Detroit", "USA"),
    ("Charlotte Lee", "charlotte.lee@example.com", "Philadelphia", "USA"),
    ("Henry Walker", "henry.walker@example.com", "Nashville", "USA"),
    ("Amelia Hall", "amelia.hall@example.com", "Salt Lake City", "USA"),
    ("Alexander Allen", "alexander.allen@example.com", "Charlotte", "USA"),
    ("Harper Young", "harper.young@example.com", "Las Vegas", "USA"),
    ("Daniel Hernandez", "daniel.hernandez@example.com", "Orlando", "USA"),
    ("Evelyn King", "evelyn.king@example.com", "Raleigh", "USA"),
    ("Matthew Wright", "matthew.wright@example.com", "Indianapolis", "USA"),
    ("Abigail Lopez", "abigail.lopez@example.com", "Kansas City", "USA"),
    ("Samuel Scott", "samuel.scott@example.com", "Columbus", "USA"),
    ("Emily Green", "emily.green@example.com", "San Jose", "USA"),
    ("Sebastian Adams", "sebastian.adams@example.com", "Pittsburgh", "USA"),
    ("Elizabeth Baker", "elizabeth.baker@example.com", "Cincinnati", "USA"),
    ("Jack Gonzalez", "jack.gonzalez@example.com", "Cleveland", "USA"),
    ("Sofia Nelson", "sofia.nelson@example.com", "Tampa", "USA"),
    ("Owen Carter", "owen.carter@example.com", "Richmond", "USA"),
    ("Avery Mitchell", "avery.mitchell@example.com", "St. Louis", "USA"),
    ("Jackson Perez", "jackson.perez@example.com", "Baltimore", "USA"),
    ("Ella Roberts", "ella.roberts@example.com", "Milwaukee", "USA"),
    ("Aiden Turner", "aiden.turner@example.com", "Oklahoma City", "USA"),
    ("Scarlett Phillips", "scarlett.phillips@example.com", "Louisville", "USA"),
    ("Gabriel Campbell", "gabriel.campbell@example.com", "Albuquerque", "USA"),
    ("Chloe Parker", "chloe.parker@example.com", "Tucson", "USA"),
    ("Julian Evans", "julian.evans@example.com", "Fresno", "USA"),
    ("Grace Edwards", "grace.edwards@example.com", "Sacramento", "USA"),
    ("Levi Collins", "levi.collins@example.com", "Mesa", "USA"),
    ("Victoria Stewart", "victoria.stewart@example.com", "Omaha", "USA"),
    ("David Sanchez", "david.sanchez@example.com", "Colorado Springs", "USA"),
    ("Penelope Morris", "penelope.morris@example.com", "Virginia Beach", "USA"),
    ("Wyatt Rogers", "wyatt.rogers@example.com", "Oakland", "USA"),
    ("Riley Reed", "riley.reed@example.com", "Bakersfield", "USA"),
    ("Carter Cook", "carter.cook@example.com", "Tulsa", "USA"),
    ("Zoey Morgan", "zoey.morgan@example.com", "Arlington", "USA"),
    ("Luke Bell", "luke.bell@example.com", "New Orleans", "USA"),
    ("Nora Murphy", "nora.murphy@example.com", "Wichita", "USA"),
    ("Isaac Bailey", "isaac.bailey@example.com", "Santa Ana", "USA"),
    ("Lily Rivera", "lily.rivera@example.com", "Honolulu", "USA"),
    ("Jayden Cooper", "jayden.cooper@example.com", "Anaheim", "USA"),
    ("Hannah Richardson", "hannah.richardson@example.com", "Lexington", "USA")
]

PRODUCTS_DATA = [
    # Electronics
    ("MacBook Pro 16-inch", "Electronics", Decimal("2499.00"), 45),
    ("Dell UltraSharp 27 4K Monitor", "Electronics", Decimal("649.00"), 35),
    ("Sony WH-1000XM5 Wireless Headphones", "Electronics", Decimal("399.00"), 120),
    ("Logitech MX Master 3S Mouse", "Electronics", Decimal("99.00"), 250),
    ("Keychron Q1 Mechanical Keyboard", "Electronics", Decimal("189.00"), 90),
    ("Samsung T7 Shield 2TB Portable SSD", "Electronics", Decimal("179.00"), 160),
    # Office & Furniture
    ("Herman Miller Aeron Ergonomic Chair", "Office & Furniture", Decimal("1495.00"), 20),
    ("Fully Jarvis Standing Desk", "Office & Furniture", Decimal("799.00"), 25),
    ("BenQ ScreenBar LED Monitor Light", "Office & Furniture", Decimal("109.00"), 85),
    ("Steelcase Gesture Office Chair", "Office & Furniture", Decimal("1350.00"), 15),
    ("Grovemade Wood Desk Shelf", "Office & Furniture", Decimal("240.00"), 50),
    # Appliances
    ("Breville Barista Touch Espresso Machine", "Appliances", Decimal("999.00"), 30),
    ("Dyson V15 Detect Cordless Vacuum", "Appliances", Decimal("749.00"), 40),
    ("Fellow Stagg EKG Electric Kettle", "Appliances", Decimal("165.00"), 110),
    ("Philips Sonicare 9900 Toothbrush", "Appliances", Decimal("299.00"), 75),
    ("Anova Precision Sous Vide Cooker", "Appliances", Decimal("199.00"), 65),
    # Apparel
    ("Patagonia Better Sweater Fleece Jacket", "Apparel", Decimal("149.00"), 140),
    ("Arc'teryx Atom LT Hoody", "Apparel", Decimal("260.00"), 70),
    ("Lululemon ABC Classic-Fit Pant", "Apparel", Decimal("128.00"), 180),
    ("Vuori Kore Athletic Shorts", "Apparel", Decimal("68.00"), 220),
    ("Smartwool Merino Wool Base Layer", "Apparel", Decimal("115.00"), 95),
    # Footwear
    ("Nike Air Zoom Pegasus 40", "Footwear", Decimal("130.00"), 210),
    ("Adidas Ultraboost Light Running Shoes", "Footwear", Decimal("190.00"), 95),
    ("On Cloudmonster Road Running Shoes", "Footwear", Decimal("170.00"), 80),
    ("Hoka Clifton 9 Running Shoes", "Footwear", Decimal("145.00"), 115)
]

STATUSES = ["Delivered", "Shipped", "Processing", "Pending", "Cancelled"]
STATUS_WEIGHTS = [0.65, 0.15, 0.10, 0.05, 0.05]  # Realistic e-commerce distribution

def seed_database(connection_url: str = DB_ADMIN_URL):
    random.seed(42)  # Deterministic seed for reproducible testing
    
    print(f"Connecting to database at {connection_url.split('@')[-1]}...")
    with psycopg.connect(connection_url, autocommit=False) as conn:
        with conn.cursor() as cur:
            # 1. Reset tables
            print("Resetting tables...")
            cur.execute("""
                TRUNCATE TABLE order_items, orders, products, customers RESTART IDENTITY CASCADE;
            """)

            # 2. Insert Customers
            print(f"Inserting {len(CUSTOMERS_DATA)} customers...")
            base_date = datetime(2026, 1, 1, tzinfo=timezone.utc)
            customer_ids = []
            for name, email, city, country in CUSTOMERS_DATA:
                created_at = base_date + timedelta(days=random.randint(0, 180))
                cur.execute(
                    """
                    INSERT INTO customers (name, email, city, country, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING customer_id;
                    """,
                    (name, email, city, country, created_at)
                )
                customer_ids.append(cur.fetchone()[0])

            # 3. Insert Products
            print(f"Inserting {len(PRODUCTS_DATA)} products...")
            product_records = []  # list of tuples: (product_id, price)
            for product_name, category, price, stock in PRODUCTS_DATA:
                created_at = base_date + timedelta(days=random.randint(0, 30))
                cur.execute(
                    """
                    INSERT INTO products (product_name, category, price, stock_quantity, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING product_id, price;
                    """,
                    (product_name, category, price, stock, created_at)
                )
                product_records.append(cur.fetchone())

            # 4. Insert 120 Orders & Order Items
            print("Generating 120 orders with line items...")
            orders_count = 120
            total_items_count = 0

            for i in range(orders_count):
                customer_id = random.choice(customer_ids)
                order_date = base_date + timedelta(days=random.randint(30, 320), hours=random.randint(8, 20))
                status = random.choices(STATUSES, weights=STATUS_WEIGHTS)[0]
                
                # Create order header with initial 0 amount
                cur.execute(
                    """
                    INSERT INTO orders (customer_id, order_date, status, total_amount)
                    VALUES (%s, %s, %s, 0.00)
                    RETURNING order_id;
                    """,
                    (customer_id, order_date, status)
                )
                order_id = cur.fetchone()[0]

                # Select 1 to 4 distinct products for this order
                num_items = random.randint(1, 4)
                chosen_products = random.sample(product_records, num_items)
                order_total = Decimal("0.00")

                for product_id, unit_price in chosen_products:
                    quantity = random.randint(1, 3)
                    cur.execute(
                        """
                        INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                        VALUES (%s, %s, %s, %s);
                        """,
                        (order_id, product_id, quantity, unit_price)
                    )
                    order_total += Decimal(quantity) * Decimal(unit_price)
                    total_items_count += 1

                # Synchronize total_amount on order header
                cur.execute(
                    """
                    UPDATE orders SET total_amount = %s WHERE order_id = %s;
                    """,
                    (order_total, order_id)
                )

            conn.commit()
            print(f"SUCCESS: Seeded {len(customer_ids)} customers, {len(product_records)} products, {orders_count} orders, and {total_items_count} order items.")

if __name__ == "__main__":
    seed_database()
