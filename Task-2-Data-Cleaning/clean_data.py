import pandas as pd
from datetime import datetime

# 1. Load raw scraped dataset from Task 1
raw_path = "../Task-1-Web-Scraper/books_data.csv"
df = pd.read_csv(raw_path)

initial_rows = len(df)
initial_nulls = df.isnull().sum().to_dict()

# 2. Handle missing values & remove duplicates
df = df.dropna(subset=["title", "price"]).copy()
df["availability"] = df["availability"].fillna("Unknown")

before_dedup = len(df)
df = df.drop_duplicates(subset=["title"], keep="first").copy()
duplicates_removed = before_dedup - len(df)

# 3. Clean string formatting & normalize currency (fix 'Â£' encoding artifact)
df["title"] = df["title"].astype(str).str.strip()
df["price_gbp"] = (
    df["price"]
    .astype(str)
    .str.replace("Â", "", regex=False)
    .str.replace("£", "", regex=False)
    .str.strip()
    .astype(float)
)

# 4. Normalize availability & add standardized ISO ingestion timestamp
df["availability"] = df["availability"].astype(str).str.strip()
df["in_stock"] = df["availability"].apply(lambda x: x.lower() == "in stock").astype(bool)
df["cleaned_at"] = pd.to_datetime(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

# 5. Enforce final column schema and data types
cleaned_df = df[["title", "price_gbp", "availability", "in_stock", "cleaned_at"]].astype({
    "title": "string",
    "price_gbp": "float64",
    "availability": "string",
    "in_stock": "bool"
})

# 6. Export cleaned dataset
output_csv = "cleaned_books_data.csv"
cleaned_df.to_csv(output_csv, index=False, encoding="utf-8")

# 7. Generate automated validation log report
log_report = f"""=== DATA CLEANING & SCHEMA VALIDATION REPORT ===
Run Timestamp       : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Source File         : {raw_path}
Output File         : {output_csv}

--- ROW & DUPLICATE METRICS ---
Initial Row Count   : {initial_rows}
Duplicates Removed  : {duplicates_removed}
Final Clean Rows    : {len(cleaned_df)}

--- NULL VALUE SUMMARY ---
Initial Nulls       : {initial_nulls}
Post-Clean Nulls    : {cleaned_df.isnull().sum().to_dict()}

--- ENFORCED SCHEMA & TYPES ---
{cleaned_df.dtypes.to_string()}

--- PRICE SUMMARY (GBP) ---
Min Price           : £{cleaned_df['price_gbp'].min():.2f}
Max Price           : £{cleaned_df['price_gbp'].max():.2f}
Mean Price          : £{cleaned_df['price_gbp'].mean():.2f}
================================================
"""

with open("validation_log.txt", "w", encoding="utf-8") as log_file:
    log_file.write(log_report)

print("Data cleaning and schema validation completed successfully!")
print(log_report)