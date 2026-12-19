import urllib.request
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
}

def get_json(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if attempt == 2:
                return None
            time.sleep(0.5 * (attempt + 1))

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    cats_raw = get_json("https://api.radius.uz/api/v1/categories") or []
    cat_map = {}
    def walk(nodes, parent=""):
        for n in nodes:
            cid = n.get("id")
            cname = n.get("name", "")
            full = f"{parent} / {cname}" if parent else cname
            if cid:
                cat_map[cid] = cname
            if n.get("children"):
                walk(n["children"], cname)
    if isinstance(cats_raw, list):
        walk(cats_raw)

    first = get_json("https://api.radius.uz/api/v1/products?page=1&limit=50")
    if not first:
        print("Failed to fetch Radius page 1")
        return
    last_page = int(first.get("last_page", 1))
    print(f"Radius Market: count={first.get('count')}, last_page={last_page}, cats={len(cat_map)}")

    all_raw = list(first.get("data", []))
    pages = list(range(2, last_page + 1))

    def fetch_page(p):
        d = get_json(f"https://api.radius.uz/api/v1/products?page={p}&limit=50")
        return d.get("data", []) if d else []

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for batch in ex.map(fetch_page, pages):
            all_raw.extend(batch)

    records = []
    seen = set()
    for item in all_raw:
        pid = item.get("id") or item.get("product_id")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        price = item.get("current_price") or item.get("price") or 0
        old_price = item.get("price") if (item.get("current_price") and item.get("price") and item["price"] > item["current_price"]) else None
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
        cid = item.get("category_id")
        subcat = cat_map.get(cid, "") if cid else ""
        photos = item.get("photos") or []
        img = f"https://api.radius.uz/storage/{photos[0]}" if photos and isinstance(photos[0], str) and not photos[0].startswith("http") else (photos[0] if photos else "")

        records.append({
            "store_slug": "radius_market",
            "store_name": "Radius Market",
            "store_type": "supermarket",
            "city": "Toshkent",
            "category_code": "food",
            "subcategory": subcat or "Продукты питания",
            "name": name,
            "description": (item.get("description") or "").strip()[:300],
            "brand": (item.get("producer") or "").strip(),
            "barcode": (item.get("barcode") or "").strip(),
            "sku": str(pid),
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": bool(item.get("is_active", True) and (item.get("stock_qty") is None or item.get("stock_qty", 1) > 0)),
            "stock_qty": item.get("stock_qty"),
            "url": f"https://radius.uz/product/{pid}",
            "image": img,
            "source_api": "https://api.radius.uz/api/v1/products",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\radius_market.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Radius Market items to {out_path}")

if __name__ == "__main__":
    main()
