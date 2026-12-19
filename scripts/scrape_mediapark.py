import urllib.request
import ssl
import json
import re
import time
import concurrent.futures
from datetime import datetime, timezone

ctx = ssl._create_unverified_context()
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9",
}

def get_html(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception:
            if attempt == 2:
                return ""
            time.sleep(0.5 * (attempt + 1))

def extract_ld_products(body):
    out = []
    for m in re.finditer(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', body, re.S | re.I):
        try:
            data = json.loads(m.group(1))
        except Exception:
            continue
        objs = data if isinstance(data, list) else [data]
        expanded = []
        for obj in objs:
            if isinstance(obj, dict) and isinstance(obj.get("@graph"), list):
                expanded.extend(obj["@graph"])
            else:
                expanded.append(obj)
        for obj in expanded:
            if not isinstance(obj, dict):
                continue
            if obj.get("@type") == "ItemList" and isinstance(obj.get("itemListElement"), list):
                for el in obj["itemListElement"]:
                    it = el.get("item") if isinstance(el, dict) else None
                    if isinstance(it, dict) and it.get("@type") == "Product":
                        out.append(it)
            elif obj.get("@type") == "Product":
                out.append(obj)
    return out

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    home = get_html("https://mediapark.uz/")
    cat_paths = sorted(set(re.findall(r'/products/category/[a-z0-9-]+', home)))
    print(f"Mediapark categories found: {len(cat_paths)}")

    def fetch_cat(path):
        items = []
        cat_label = path.split("/")[-1]
        for page in range(1, 7):
            url = f"https://mediapark.uz{path}" if page == 1 else f"https://mediapark.uz{path}?page={page}"
            body = get_html(url)
            if not body:
                break
            h1_m = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S | re.I)
            cname = re.sub(r'<[^>]+>', '', h1_m.group(1)).strip() if h1_m else cat_label
            prods = extract_ld_products(body)
            if not prods:
                break
            for p in prods:
                p["_cat_name"] = cname
                items.append(p)
            if len(prods) < 12:
                break
        return items

    all_raw = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for batch in ex.map(fetch_cat, cat_paths):
            all_raw.extend(batch)

    records = []
    seen = set()
    for p in all_raw:
        sku = str(p.get("sku") or p.get("url") or "")
        if not sku or sku in seen:
            continue
        seen.add(sku)
        offers = p.get("offers") or {}
        if isinstance(offers, list) and offers:
            offers = offers[0]
        if not isinstance(offers, dict):
            continue
        price = offers.get("price") or 0
        try:
            price = int(round(float(str(price).replace(" ", "").replace(",", "."))))
        except Exception:
            continue
        if price <= 0:
            continue
        name = (p.get("name") or "").strip()
        if not name:
            continue
        brand = ""
        if isinstance(p.get("brand"), dict):
            brand = (p["brand"].get("name") or "").strip()
        elif isinstance(p.get("brand"), str):
            brand = p["brand"].strip()
        img = p.get("image") or ""
        if isinstance(img, list):
            img = img[0] if img else ""

        records.append({
            "store_slug": "mediapark",
            "store_name": "Mediapark",
            "store_type": "electronics",
            "city": "Toshkent",
            "category_code": "electronics",
            "subcategory": p.get("_cat_name") or "Электроника",
            "name": name,
            "pack": "",
            "description": "",
            "brand": brand,
            "barcode": "",
            "sku": sku,
            "price": price,
            "old_price": None,
            "currency": "UZS",
            "in_stock": "InStock" in str(offers.get("availability", "InStock")),
            "stock_qty": None,
            "url": p.get("url") or offers.get("url") or "https://mediapark.uz/",
            "image": img,
            "source_api": "https://mediapark.uz/products/category/ (JSON-LD)",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\mediapark.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Mediapark items to {out_path}")

if __name__ == "__main__":
    main()
