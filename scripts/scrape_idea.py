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
    cats_resp = get_json("https://api.idea.uz/api/v2/categories") or {}
    cat_map = {}
    def walk(nodes):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            cid = n.get("id")
            cname = n.get("title_name") or n.get("name") or ""
            if isinstance(cname, dict):
                cname = cname.get("ru") or cname.get("uz") or ""
            if cid:
                cat_map[cid] = cname
            for child_key in ("children", "childs", "subcategories"):
                if isinstance(n.get(child_key), list):
                    walk(n[child_key])
    walk(cats_resp.get("data", []) if isinstance(cats_resp, dict) else [])

    first = get_json("https://api.idea.uz/api/v2/products?page=1")
    if not first:
        print("Failed to fetch Idea.uz page 1")
        return
    meta = first.get("meta", {})
    last_page = int(meta.get("last_page", 1))
    print(f"Idea.uz: total={meta.get('total')}, last_page={last_page}, cats={len(cat_map)}")

    all_raw = list(first.get("data", []))
    pages = list(range(2, last_page + 1))

    def fetch_page(p):
        d = get_json(f"https://api.idea.uz/api/v2/products?page={p}")
        return d.get("data", []) if d else []

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for batch in ex.map(fetch_page, pages):
            all_raw.extend(batch)

    records = []
    seen = set()
    for item in all_raw:
        pid = item.get("id")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        price = item.get("current_price") or item.get("price") or 0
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

        name = (item.get("title_name") or item.get("name") or "").strip()
        if not name:
            continue
        brand = ""
        if isinstance(item.get("brand"), dict):
            brand = (item["brand"].get("name") or "").strip()
        subcat = ""
        if isinstance(item.get("category"), dict):
            subcat = (item["category"].get("title_name") or item["category"].get("name") or "").strip()
        if not subcat:
            subcat = cat_map.get(item.get("category_id"), "Электроника")

        records.append({
            "store_slug": "idea_uz",
            "store_name": "Idea.uz",
            "store_type": "electronics",
            "city": "Toshkent",
            "category_code": "electronics",
            "subcategory": subcat or "Электроника",
            "name": name,
            "description": "",
            "brand": brand,
            "barcode": "",
            "sku": str(item.get("sku") or pid),
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": bool(item.get("in_stock", True)),
            "stock_qty": item.get("count") if isinstance(item.get("count"), int) else None,
            "url": item.get("url") or f"https://idea.uz/product/{pid}",
            "image": item.get("img") or item.get("small_img") or "",
            "source_api": "https://api.idea.uz/api/v2/products",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\idea_uz.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Idea.uz items to {out_path}")

if __name__ == "__main__":
    main()
