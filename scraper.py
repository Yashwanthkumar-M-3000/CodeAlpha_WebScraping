"""
CodeAlpha Data Analytics Internship - Task 1 (Web Scraping)

Scrapes the full catalogue of books.toscrape.com (a practice website made
for scraping) and saves it as a CSV dataset (plus a formatted Excel version).

For every book we collect:
    title, category, price, rating, stock status, stock count, UPC,
    product type, price excl/incl tax, tax, number of reviews,
    description, product url, image url

Usage:
    python scraper.py                  # all 50 pages + every book page (1000 books)
    python scraper.py --pages 3        # quick test run, only first 3 listing pages
    python scraper.py --no-details     # only listing page data (much faster)
"""

import argparse
import re
import time
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
OUTPUT_FILE = "books_dataset.csv"
DELAY = 0.5  # seconds to wait between requests, so we don't hammer the server

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "CodeAlpha-Internship-Scraper/1.0"
}

# the rating is stored as a css class name like "star-rating Three"
RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

session = requests.Session()
session.headers.update(HEADERS)


def get_html(url, retries=3):
    """Download a page and return its html text. Returns None if it keeps failing."""
    for attempt in range(1, retries + 1):
        try:
            response = session.get(url, timeout=15)
            response.raise_for_status()
            # the site doesn't send the charset, without this the pound sign
            # comes out as "Â£"
            response.encoding = "utf-8"
            return response.text
        except requests.RequestException as err:
            print(f"  [!] {url} failed (attempt {attempt}/{retries}): {err}")
            time.sleep(2 * attempt)
    return None


def clean_price(text):
    """'£51.77' -> 51.77"""
    if not text:
        return None
    number = re.sub(r"[^\d.]", "", text)
    return float(number) if number else None


def get_rating(tag):
    """Read the star rating (1-5) from the <p class="star-rating Three"> tag."""
    if tag is None:
        return None
    for css_class in tag.get("class", []):
        if css_class in RATING_MAP:
            return RATING_MAP[css_class]
    return None


def parse_listing_page(html, page_url):
    """
    Pull the basic details of every book on one listing page.
    Returns (list_of_books, url_of_next_page_or_None)
    """
    soup = BeautifulSoup(html, "html.parser")
    books = []

    for item in soup.select("article.product_pod"):
        link = item.select_one("h3 a")
        image = item.select_one("img")
        availability = item.select_one("p.availability")

        books.append({
            # the title shown on the page is cut short, the full one is in the title attribute
            "title": link["title"].strip(),
            "price": clean_price(item.select_one("p.price_color").text),
            "rating": get_rating(item.select_one("p.star-rating")),
            "in_stock": "in stock" in availability.text.lower() if availability else None,
            "product_url": urljoin(page_url, link["href"]),
            "image_url": urljoin(page_url, image["src"]) if image else None,
        })

    next_btn = soup.select_one("li.next a")
    next_url = urljoin(page_url, next_btn["href"]) if next_btn else None
    return books, next_url


def parse_detail_page(html):
    """Pull the extra details from a single book page."""
    soup = BeautifulSoup(html, "html.parser")
    details = {}

    # breadcrumb is Home > Books > <category> > <title>
    crumbs = soup.select("ul.breadcrumb li a")
    details["category"] = crumbs[-1].text.strip() if len(crumbs) >= 3 else None

    # description is the <p> right after the "Product Description" heading
    # (a few books don't have one)
    desc_heading = soup.find("div", id="product_description")
    desc_tag = desc_heading.find_next_sibling("p") if desc_heading else None
    details["description"] = desc_tag.text.strip() if desc_tag else None

    # the "Product Information" table
    table = {}
    for row in soup.select("table.table-striped tr"):
        key = row.find("th").text.strip()
        value = row.find("td").text.strip()
        table[key] = value

    details["upc"] = table.get("UPC")
    details["product_type"] = table.get("Product Type")
    details["price_excl_tax"] = clean_price(table.get("Price (excl. tax)"))
    details["price_incl_tax"] = clean_price(table.get("Price (incl. tax)"))
    details["tax"] = clean_price(table.get("Tax"))

    # "In stock (22 available)" -> 22
    match = re.search(r"\((\d+) available\)", table.get("Availability", ""))
    details["stock_count"] = int(match.group(1)) if match else None

    reviews = table.get("Number of reviews")
    details["num_reviews"] = int(reviews) if reviews and reviews.isdigit() else None

    return details


def scrape_books(max_pages=None, get_details=True):
    all_books = []
    url = START_URL
    page_no = 0

    # step 1: go through the listing pages using the "next" button
    while url:
        if max_pages and page_no >= max_pages:
            break

        page_no += 1
        print(f"Listing page {page_no}: {url}")
        html = get_html(url)
        if html is None:
            print("  skipping this page, could not load it")
            break

        books, url = parse_listing_page(html, url)
        all_books.extend(books)
        time.sleep(DELAY)

    print(f"\nFound {len(all_books)} books on {page_no} pages.")

    # step 2: open every book's own page for the remaining fields
    if get_details:
        print("Now visiting each book page...\n")
        for i, book in enumerate(all_books, start=1):
            html = get_html(book["product_url"])
            if html is not None:
                book.update(parse_detail_page(html))
            if i % 50 == 0 or i == len(all_books):
                print(f"  {i}/{len(all_books)} book pages done")
            time.sleep(DELAY)

    return all_books


def main():
    parser = argparse.ArgumentParser(description="Scrape books.toscrape.com")
    parser.add_argument("--pages", type=int, default=None,
                        help="only scrape this many listing pages (default: all)")
    parser.add_argument("--no-details", action="store_true",
                        help="skip the individual book pages")
    args = parser.parse_args()

    books = scrape_books(max_pages=args.pages, get_details=not args.no_details)
    if not books:
        print("Nothing was scraped, check your internet connection.")
        return

    df = pd.DataFrame(books)

    # arrange columns in a sensible order
    wanted = ["title", "category", "price", "rating", "in_stock", "stock_count",
              "upc", "product_type", "price_excl_tax", "price_incl_tax", "tax",
              "num_reviews", "description", "product_url", "image_url"]
    df = df[[c for c in wanted if c in df.columns]]

    # same book should never appear twice
    before = len(df)
    df = df.drop_duplicates(subset="product_url")
    if len(df) != before:
        print(f"Removed {before - len(df)} duplicate rows")

    # utf-8-sig so that Excel opens it without messing up the characters
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print(f"\nSaved {len(df)} rows x {df.shape[1]} columns to {OUTPUT_FILE}")
    print("\nMissing values per column:")
    print(df.isnull().sum())
    print("\nPrice summary (GBP):")
    print(df["price"].describe().round(2))
    print("\nBooks per rating:")
    print(df["rating"].value_counts().sort_index())

    # also make a formatted excel version (filters, summary sheet)
    try:
        from make_excel import create_excel
        create_excel(OUTPUT_FILE, OUTPUT_FILE.replace(".csv", ".xlsx"))
    except Exception as err:
        print(f"Could not create the excel file: {err}")


if __name__ == "__main__":
    main()
