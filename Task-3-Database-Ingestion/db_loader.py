import pandas as pd
from sqlalchemy import create_engine, text

# 1. Load cleaned dataset from Task 2
csv_path = "../Task-2-Data-Cleaning/cleaned_books_data.csv"
df = pd.read_csv(csv_path)

# 2. Connect to SQLite database via SQLAlchemy
db_url = "sqlite:///books_catalog.db"
engine = create_engine(db_url, echo=False)

# 3. Create structured schema with Primary Key & constraints
create_table_sql = """
CREATE TABLE IF NOT EXISTS books (
    book_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    price_gbp REAL NOT NULL CHECK (price_gbp >= 0),
    availability TEXT NOT NULL,
    in_stock BOOLEAN NOT NULL,
    cleaned_at TEXT NOT NULL,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

# 4. Idempotent Upsert SQL (Insert or Update on title conflict)
upsert_sql = """
INSERT INTO books (title, price_gbp, availability, in_stock, cleaned_at)
VALUES (:title, :price_gbp, :availability, :in_stock, :cleaned_at)
ON CONFLICT(title) DO UPDATE SET
    price_gbp = excluded.price_gbp,
    availability = excluded.availability,
    in_stock = excluded.in_stock,
    cleaned_at = excluded.cleaned_at,
    ingested_at = CURRENT_TIMESTAMP;
"""

# 5. Execute schema creation and batch upsert inside a safe transaction
records = df.to_dict(orient="records")

with engine.begin() as conn:
    conn.execute(text(create_table_sql))
    conn.execute(text(upsert_sql), records)

print(f"Transaction committed: {len(records)} records upserted into books_catalog.db.")