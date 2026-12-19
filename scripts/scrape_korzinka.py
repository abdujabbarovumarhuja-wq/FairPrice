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
    "Content-Type": "application/json",
    "Origin": "https://korzinka.uz",
    "Referer": "https://korzinka.uz/",
}

def req_json(url, data=None):
    for attempt in range(3):
        try:
            body = json.dumps(data).encode("utf-8") if data is not None else None
            req = urllib.request.Request(url, data=body, headers=HEADERS, method="POST" if data is not None else "GET")
            with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if attempt == 2:
                return None
            time.sleep(0.5 * (attempt + 1))

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    cats_list = req_json("https://catalog.korzinka.uz/api/mobile/catalogs-list")
    if not cats_list:
        print("Failed to get Korzinka catalogs-list")
        return
    catalogs = cats_list.get("data", [])
    tasks = []
    seen_gp = set()
    for c in catalogs:
        cname = c.get("title_ru") or c.get("title") or ""
        for cat in c.get("categories") or []:
            gp = cat.get("get_products")
            if gp and gp not in seen_gp:
                seen_gp.add(gp)
                scname = cat.get("title_ru") or cat.get("title") or cname
                tasks.append((gp, scname, cname))

    print(f"Korzinka catalogs={len(catalogs)}, unique category product groups={len(tasks)}")

    def fetch_gp(t):
        gp, scname, cname = t
        resp = req_json("https://catalog.korzinka.uz/api/mobile/catalogs/category/products", {"get_products": gp})
        items = resp.get("data", []) if (resp and isinstance(resp.get("data"), list)) else []
        for p in items:
            p["_cat_name"] = scname
            p["_catalog_name"] = cname
        return items

    all_raw = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for batch in ex.map(fetch_gp, tasks):
            all_raw.extend(batch)

    records = []
    seen = set()
    for item in all_raw:
        if item.get("is_banner"):
            continue
        pid = item.get("vendor_code") or item.get("id")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        prices = item.get("prices") or {}
        if isinstance(prices, list) and prices:
            prices = prices[0]
        if not isinstance(prices, dict):
            continue
        price = prices.get("actual_price") or prices.get("price") or 0
        old_price = prices.get("old_price") or None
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

        name_ru = (item.get("title_ru") or item.get("title") or "").strip()
        name_uz = (item.get("title_uz") or name_ru).strip()
        name_en = (item.get("title_en") or name_ru).strip()
        if not name_ru:
            continue
        weight = (item.get("weight_param") or "").strip()
        subcat = (item.get("category_tag_ru") or item.get("_cat_name") or "Продукты питания").strip()

        records.append({
            "store_slug": "korzinka",
            "store_name": "Korzinka",
            "store_type": "supermarket",
            "city": "Toshkent",
            "category_code": "food",
            "subcategory": subcat,
            "name": name_ru,
            "name_uz": name_uz,
            "name_en": name_en,
            "pack": weight,
            "description": "",
            "brand": "",
            "barcode": "",
            "sku": str(item.get("vendor_code") or item.get("id")),
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": True,
            "stock_qty": None,
            "url": item.get("product_url") or "https://korzinka.uz/ru/catalog",
            "image": item.get("small_image_url") or "",
            "source_api": "https://catalog.korzinka.uz/api/mobile/catalogs/category/products",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\korzinka.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Korzinka items to {out_path} (raw={len(all_raw)})")

if __name__ == "__main__":
    main()
