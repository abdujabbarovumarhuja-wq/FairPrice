import urllib.request
import ssl
import json
import time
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
        except Exception as e:
            if attempt == 2:
                print(f"ERR {url}: {e}")
                return None
            time.sleep(0.5 * (attempt + 1))

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    all_raw = []
    offset = 0
    limit = 100
    while True:
        d = get_json(f"https://api.makromarket.uz/api/v2/product-list/?p=1&limit={limit}&offset={offset}")
        if not d:
            break
        if isinstance(d, list):
            all_raw.extend(d)
            print(f"Makro list response: got={len(d)}")
            break
        batch = d.get("results", [])
        all_raw.extend(batch)
        print(f"Makro offset={offset}, got={len(batch)}, total={d.get('count')}")
        if not d.get("next") or not batch:
            break
        offset += limit

    records = []
    seen = set()
    for item in all_raw:
        pid = item.get("id") or item.get("code")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        price = item.get("newPrice") or item.get("oldPrice") or 0
        old_price = item.get("oldPrice") or None
        try:
            price = int(round(float(str(price).replace(" ", "").replace(",", "."))))
        except Exception:
            continue
        if price <= 0:
            continue
        if old_price is not None:
            try:
                old_price = int(round(float(str(old_price).replace(" ", "").replace(",", "."))))
                if old_price <= price:
                    old_price = None
            except Exception:
                old_price = None

        name = (item.get("title") or "").strip()
        if not name:
            continue
        subcat = (item.get("category_title") or "Продукты питания").strip()
        weight = str(item.get("weight") or "").strip()

        records.append({
            "store_slug": "makro",
            "store_name": "Makro",
            "store_type": "supermarket",
            "city": item.get("region_title") or "Toshkent",
            "category_code": "food",
            "subcategory": subcat,
            "name": name,
            "pack": weight,
            "description": "",
            "brand": "",
            "barcode": "",
            "sku": str(item.get("code") or pid),
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": True,
            "stock_qty": None,
            "url": "https://makromarket.uz/catalog",
            "image": item.get("photo_medium") or "",
            "source_api": "https://api.makromarket.uz/api/v2/product-list/",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\makro.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Makro items to {out_path}")

if __name__ == "__main__":
    main()
