import sqlite3
import json
import csv
import glob
import os

DB_DIR = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\db"

conn = sqlite3.connect(os.path.join(DB_DIR, "fairprice_master.sqlite"))
cur = conn.cursor()

stores_cnt = cur.execute("SELECT COUNT(*) FROM stores").fetchone()[0]
families_cnt = cur.execute("SELECT COUNT(*) FROM families").fetchone()[0]
offers_cnt = cur.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
bad_prices = cur.execute("SELECT COUNT(*) FROM offers WHERE price IS NULL OR price < 500").fetchone()[0]
elec_up = cur.execute("SELECT COUNT(*) FROM offers WHERE category_code='electronics' AND unit_price IS NOT NULL").fetchone()[0]
cat_up = cur.execute("SELECT category_code, COUNT(*) FROM offers WHERE unit_price IS NOT NULL GROUP BY category_code").fetchall()
cat_stats = cur.execute("SELECT category_code, COUNT(*), MIN(price), CAST(AVG(price) AS INT), MAX(price) FROM offers GROUP BY category_code").fetchall()
conn.close()

with open(os.path.join(DB_DIR, "summary_stats.json"), encoding="utf-8") as f:
    summary = json.load(f)

with open(os.path.join(DB_DIR, "fairprice_catalog.json"), encoding="utf-8") as f:
    catalog = json.load(f)

jsonl_lines = sum(1 for _ in open(os.path.join(DB_DIR, "offers_all.jsonl"), encoding="utf-8"))
csvs = sorted(glob.glob(os.path.join(DB_DIR, "seller_import_csv", "*.csv")))
max_csv_rows = 0
for c in csvs:
    with open(c, encoding="utf-8", newline="") as f:
        r = list(csv.reader(f))
        assert r[0] == ["nom", "tur", "soni", "narx", "foiz"], f"Bad CSV header in {c}"
        max_csv_rows = max(max_csv_rows, len(r) - 1)

assert bad_prices == 0, f"Found {bad_prices} bad prices"
assert elec_up == 0, f"Found {elec_up} electronics items with unit_price"
assert offers_cnt == jsonl_lines == summary["meta"]["total_offers"], "Offer count mismatch"
assert families_cnt == len(catalog["products"]) == summary["meta"]["total_families"], "Family count mismatch"
assert max_csv_rows <= 500, f"CSV row limit exceeded: {max_csv_rows}"

print("VERIFICATION PASSED 100%")
print(f"Stores: {stores_cnt}, Families: {families_cnt}, Offers: {offers_cnt}")
print(f"Bad prices: {bad_prices}, Electronics unit_price: {elec_up}")
print(f"Unit price counts by category: {cat_up}")
print(f"Category price stats (cat, count, min, avg, max): {cat_stats}")
print(f"with_barcode={summary['with_barcode']}, with_unit_price={summary['with_unit_price']}, with_brand={summary['with_brand']}")
print(f"Discounts: {summary['discount_stats']}")
print(f"Seller CSVs: {len(csvs)}, max rows/file: {max_csv_rows}")
for p in sorted(glob.glob(os.path.join(DB_DIR, "*.*"))):
    print(f"  {os.path.basename(p)}: {os.path.getsize(p)/1024/1024:.2f} MB")
