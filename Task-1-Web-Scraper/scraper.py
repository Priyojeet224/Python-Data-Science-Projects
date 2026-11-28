import requests
from bs4 import BeautifulSoup
import csv
import json
import time

# Website to scrape (practice website)
BASE_URL = "https://books.toscrape.com/catalogue/page-{}.html"

# Store extracted records
all_books = []

# Scrape multiple pages
for page in range(1, 6):

    url = BASE_URL.format(page)

    print("Scraping page:", page)

    response = requests.get(url, timeout=15)

    if response.status_code != 200:
        print("Failed to load page:", page)
        continue

    soup = BeautifulSoup(response.text, "html.parser")

    books = soup.select("article.product_pod")

    for book in books:

        title = book.h3.a["title"]
        price = book.select_one(".price_color").text
        availability = book.select_one(".availability").text.strip()

        all_books.append({
            "title": title,
            "price": price,
            "availability": availability
        })

    time.sleep(1)

# Save data as CSV
with open("books_data.csv", "w", newline="", encoding="utf-8") as file:

    writer = csv.DictWriter(
        file,
        fieldnames=["title", "price", "availability"]
    )

    writer.writeheader()
    writer.writerows(all_books)

# Save data as JSON
with open("books_data.json", "w", encoding="utf-8") as file:
    json.dump(all_books, file, indent=4)

print("Scraping completed!")
print("Total books extracted:", len(all_books))
