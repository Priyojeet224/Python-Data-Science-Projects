import subprocess
from sqlalchemy import create_engine, text

engine = create_engine("sqlite:///books_catalog.db")

def run_queries(label):
    with engine.connect() as conn:
        total_rows = conn.execute(text("SELECT COUNT(*) FROM books;")).scalar()
        avg_price = conn.execute(text("SELECT ROUND(AVG(price_gbp), 2) FROM books;")).scalar()
        in_stock_count = conn.execute(text("SELECT COUNT(*) FROM books WHERE in_stock = 1;")).scalar()
        top_expensive = conn.execute(
            text("SELECT book_id, title, price_gbp FROM books ORDER BY price_gbp DESC LIMIT 3;")
        ).fetchall()

    print(f"\n--- {label} ---")
    print(f"Total Rows in DB   : {total_rows}")
    print(f"In-Stock Count     : {in_stock_count}")
    print(f"Average Price (GBP): £{avg_price}")
    print("Top 3 Most Expensive Books:")
    for row in top_expensive:
        print(f"  ID {row[0]} | {row[1]} | £{row[2]:.2f}")

# 1. Verify initial ingestion
run_queries("INITIAL INGESTION CHECK")

# 2. Re-run db_loader.py to prove idempotency (row count must remain 100, no duplicates)
subprocess.run(["python", "db_loader.py"], check=True)
run_queries("POST-UPSERT IDEMPOTENCY CHECK")