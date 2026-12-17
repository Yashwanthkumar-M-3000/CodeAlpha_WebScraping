"""
Turns books_dataset.csv into a neat Excel file (books_dataset.xlsx)

- styled header row that stays visible while scrolling
- filter buttons on every column, so the data can be searched, sorted and filtered
- proper price format, column widths and clickable links
- a Summary sheet with totals, average price, books per rating and per category

Usage:
    python make_excel.py
"""

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

CSV_FILE = "books_dataset.csv"
XLSX_FILE = "books_dataset.xlsx"

FONT = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="1F3864")

# nicer column names and widths for the sheet
COLUMNS = {
    "title": ("Title", 48),
    "category": ("Category", 18),
    "price": ("Price (GBP)", 12),
    "rating": ("Rating (1-5)", 12),
    "in_stock": ("In Stock", 10),
    "stock_count": ("Stock Count", 12),
    "upc": ("UPC", 20),
    "product_type": ("Product Type", 14),
    "price_excl_tax": ("Price excl. Tax", 15),
    "price_incl_tax": ("Price incl. Tax", 15),
    "tax": ("Tax", 8),
    "num_reviews": ("Reviews", 10),
    "description": ("Description", 70),
    "product_url": ("Book Link", 45),
    "image_url": ("Image Link", 45),
}
MONEY_COLUMNS = ["price", "price_excl_tax", "price_incl_tax", "tax"]


def build_data_sheet(ws, df):
    cols = [c for c in COLUMNS if c in df.columns]

    # header
    for j, col in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=j, value=COLUMNS[col][0])
        cell.font = Font(name=FONT, bold=True, color="FFFFFF", size=11)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = COLUMNS[col][1]
    ws.row_dimensions[1].height = 24

    # data rows
    for i, row in enumerate(df[cols].itertuples(index=False), start=2):
        for j, (col, value) in enumerate(zip(cols, row), start=1):
            if pd.isnull(value):
                value = None
            elif col == "in_stock":
                value = "Yes" if bool(value) else "No"
            cell = ws.cell(row=i, column=j, value=value)
            cell.font = Font(name=FONT, size=10)

            if col in MONEY_COLUMNS:
                cell.number_format = '"£"#,##0.00'
            elif col in ("rating", "stock_count", "num_reviews", "in_stock"):
                cell.alignment = Alignment(horizontal="center")
            elif col in ("product_url", "image_url") and value:
                cell.hyperlink = value
                cell.font = Font(name=FONT, size=10, color="0563C1", underline="single")

    last_col = get_column_letter(len(cols))
    last_row = len(df) + 1

    # turning the range into an Excel table gives filter buttons + banded rows
    table = Table(displayName="Books", ref=f"A1:{last_col}{last_row}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(table)
    ws.freeze_panes = "B2"   # header + title column stay in place
    return cols, last_row


def build_summary_sheet(ws, df, cols, last_row):
    def rng(col):
        letter = get_column_letter(cols.index(col) + 1)
        return f"Books!${letter}$2:${letter}${last_row}"

    def put(cell, value, bold=False, fmt=None, color="000000"):
        c = ws[cell]
        c.value = value
        c.font = Font(name=FONT, size=11, bold=bold, color=color)
        if fmt:
            c.number_format = fmt
        return c

    put("A1", "Books to Scrape - Dataset Summary", bold=True, color="1F3864").font = Font(
        name=FONT, size=15, bold=True, color="1F3864")

    put("A3", "Overall", bold=True)
    put("A4", "Total books");        put("B4", f"=COUNTA({rng('title')})")
    put("A5", "Average price");      put("B5", f"=AVERAGE({rng('price')})", fmt='"£"#,##0.00')
    put("A6", "Cheapest book");      put("B6", f"=MIN({rng('price')})", fmt='"£"#,##0.00')
    put("A7", "Most expensive book"); put("B7", f"=MAX({rng('price')})", fmt='"£"#,##0.00')
    put("A8", "Average rating");     put("B8", f"=AVERAGE({rng('rating')})", fmt="0.00")

    put("A10", "Books per rating", bold=True)
    for k, stars in enumerate(range(1, 6)):
        r = 11 + k
        put(f"A{r}", f"{stars} star" + ("s" if stars > 1 else ""))
        put(f"B{r}", f"=COUNTIF({rng('rating')},{stars})")

    if "category" in cols:
        put("D3", "Books per category", bold=True)
        counts = df["category"].value_counts()
        for k, name in enumerate(counts.index):
            r = 4 + k
            put(f"D{r}", name)
            put(f"E{r}", f'=COUNTIF({rng("category")},D{r})')

    for letter, width in (("A", 24), ("B", 14), ("C", 4), ("D", 22), ("E", 10)):
        ws.column_dimensions[letter].width = width


def create_excel(csv_file=CSV_FILE, xlsx_file=XLSX_FILE):
    df = pd.read_csv(csv_file, encoding="utf-8-sig")
    wb = Workbook()
    data_ws = wb.active
    data_ws.title = "Books"
    cols, last_row = build_data_sheet(data_ws, df)
    build_summary_sheet(wb.create_sheet("Summary"), df, cols, last_row)
    wb.save(xlsx_file)
    print(f"Saved {len(df)} books to {xlsx_file}")


if __name__ == "__main__":
    create_excel()
