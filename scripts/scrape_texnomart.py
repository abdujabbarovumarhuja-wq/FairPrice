import urllib.request
import urllib.parse
import ssl
import json
import time
import concurrent.futures
from datetime import datetime, timezone

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "ru",
}

def get_json(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if attempt == 2:
                return None
            time.sleep(0.5 * (attempt + 1))

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    cat_resp = get_json("https://gw.texnomart.uz/api/web/v1/header/popup-menu-catalog")
    if not cat_resp:
        print("Failed to fetch Texnomart categories")
        return

    slugs = []
    seen_slugs = set()
    def walk(nodes):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            slug = n.get("slug")
            name = (n.get("name") or "").strip()
            childs = n.get("childs") or []
            if childs:
                walk(childs)
            elif slug and slug not in seen_slugs:
                seen_slugs.add(slug)
                slugs.append((slug, name))
    walk(cat_resp.get("data", {}).get("data", []))
    print(f"Texnomart leaf categories found: {len(slugs)}")

    def fetch_category(item):
        slug, cname = item
        out = []
        url1 = f"https://gw.texnomart.uz/api/common/v1/search/filters?category_all={urllib.parse.quote(slug)}&sort=-popular&page=1"
        d1 = get_json(url1)
        if not d1 or not d1.get("data"):
            return out
        data1 = d1["data"]
        for p in data1.get("products", []):
            p["_cat_name"] = cname
            p["_cat_slug"] = slug
            out.append(p)
        total_pages = int(data1.get("pagination", {}).get("total_page", 1) or 1)
        # Cap at 15 pages per leaf category (300 items/leaf) to cover huge breadth quickly
        for pg in range(2, min(total_pages, 15) + 1):
            dp = get_json(f"https://gw.texnomart.uz/api/common/v1/search/filters?category_all={urllib.parse.quote(slug)}&sort=-popular&page={pg}")
            if not dp or not dp.get("data"):
                break
            for p in dp["data"].get("products", []):
                p["_cat_name"] = cname
                p["_cat_slug"] = slug
                out.append(p)
        return out

    all_raw = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for batch in ex.map(fetch_category, slugs):
            all_raw.extend(batch)

    records = []
    seen = set()
    for item in all_raw:
        pid = item.get("id")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        price = item.get("sale_price") or 0
        old_price = item.get("old_price") or None
        try:
            price = int(round(float(price)))
        except Exception:
            continue
        if price <= 0:
            continue
        if old_price is not None:
            try:
                old_price = int(round(float(old_price)))
                if old_price <= price:
                    old_price = None
            except Exception:
                old_price = None

        name = (item.get("name") or "").strip()
        if not name:
            continue

        records.append({
            "store_slug": "texnomart",
            "store_name": "Texnomart",
            "store_type": "electronics",
            "city": "Toshkent",
            "category_code": "electronics",
            "subcategory": item.get("_cat_name") or "Техника",
            "name": name,
            "description": "",
            "brand": "",
            "barcode": "",
            "sku": str(item.get("code") or pid),
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": (item.get("availability") == "openToCart") or bool(item.get("all_count", 0)),
            "stock_qty": item.get("all_count"),
            "url": f"https://texnomart.uz/ru/product/detail/{pid}/",
            "image": item.get("image") or "",
            "source_api": "https://gw.texnomart.uz/api/common/v1/search/filters",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\texnomart.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Texnomart items to {out_path}")

if __name__ == "__main__":
    main()
