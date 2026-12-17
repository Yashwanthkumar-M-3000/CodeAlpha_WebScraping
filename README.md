# CodeAlpha_WebScraping

Task 1 (Web Scraping) of my Data Analytics internship at CodeAlpha.

I built a Python scraper that collects the complete book catalogue from
[Books to Scrape](https://books.toscrape.com), a demo bookstore that was made
for practising web scraping, and turns it into a clean CSV dataset that can be
used for later analysis.

## What it collects

The site has 1000 books spread over 50 pages. For each book the scraper gets:

| Column | Description |
|---|---|
| title | Full book title |
| category | Genre (Poetry, Travel, Mystery, etc.) |
| price | Price in GBP |
| rating | Star rating, 1 to 5 |
| in_stock | True / False |
| stock_count | Number of copies available |
| upc | Unique product code |
| product_type | Product type from the info table |
| price_excl_tax, price_incl_tax, tax | Price breakdown |
| num_reviews | Number of reviews |
| description | Book description (blank for a few books that have none) |
| product_url | Link to the book page |
| image_url | Link to the cover image |

## Tools used

- Python 3
- `requests` for downloading the pages
- `BeautifulSoup` (bs4) for reading the HTML
- `pandas` for building the dataset and saving it as CSV

## How it works

1. Start from page 1 of the catalogue and keep following the "next" button
   until there is no next page (50 pages in total). From every listing page it
   reads title, price, rating, stock status and the book link.
2. Open every individual book page to get the details that are not on the
   listing page: category, UPC, tax details, stock count, number of reviews
   and the description.
3. Remove duplicates, arrange the columns and save everything to
   `books_dataset.csv`. `make_excel.py` then converts it into
   `books_dataset.xlsx`, a formatted Excel file with filter buttons (so it can be
   searched and sorted), a fixed header row, clickable links and a Summary sheet. A short summary (missing values, price statistics,
   rating counts) is printed at the end.

## How to run

```
pip install -r requirements.txt
python scraper.py
```

The full run visits around 1050 pages with a small delay between requests, so
it takes roughly 10 minutes.

Other options:

```
python scraper.py --pages 3        # quick test with the first 3 listing pages
python scraper.py --no-details     # only listing page data, much faster
```

To run the tests for the parsing functions (these work offline):

```
python -m unittest tests/test_parser.py
```

## Things I had to handle

- **Relative links.** Links on the site are relative (`../media/...`,
  `page-2.html`), so I used `urljoin` to build proper full URLs.
- **Truncated titles.** The title text on listing pages is cut off with "...",
  so I read the full title from the `title` attribute of the link instead.
- **Encoding.** The server doesn't send a charset, which made the pound sign
  show up as `Â£`. Setting the response encoding to UTF-8 and stripping
  everything except digits and the decimal point from the price fixed it.
- **Star ratings.** The rating is not text, it is a CSS class
  (`star-rating Three`), so I mapped the words One to Five to numbers.
- **Missing data.** A few books have no description, so the scraper checks
  before reading it instead of crashing.
- **Failed requests.** Each request is retried up to 3 times before that page
  is skipped, and there is a 0.5 second delay between requests to avoid
  overloading the server.

## Project structure

```
CodeAlpha_WebScraping/
├── scraper.py          main scraping script
├── make_excel.py       builds the formatted Excel file from the CSV
├── CodeAlpha_WebScraping.ipynb   same scraper as a notebook (Google Colab)
├── requirements.txt
├── tests/
│   └── test_parser.py  offline tests for the parsing functions
├── books_dataset.csv   output (created after running scraper.py)
├── books_dataset.xlsx  formatted Excel version of the dataset
└── README.md
```

## Note

The website is a sandbox made specifically for scraping practice. The prices
and ratings on it are randomly assigned, so the data is only for learning.
