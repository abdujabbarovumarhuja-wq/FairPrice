import urllib.request
import urllib.parse
import ssl
import json
import time
import concurrent.futures
from datetime import datetime, timezone

ctx = ssl._create_unverified_context()
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Referer": "https://gopharm.uz/",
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
    cat_resp = get_json("https://gopharm.uz/api/categories?lan=ru")
    if not cat_resp:
        print("Failed to fetch GoPharm categories")
        return
    slugs = []
    seen_s = set()
    def walk(nodes):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            s = n.get("slug")
            name = (n.get("name") or "").strip()
            childs = n.get("childs") or n.get("children") or []
            if childs:
                walk(childs)
            if s and s not in seen_s:
                seen_s.add(s)
                slugs.append((s, name))
    walk(cat_resp.get("categories") or cat_resp.get("results") or [])
    print(f"GoPharm categories collected: {len(slugs)}")

    def fetch_cat(item):
        slug, cname = item
        out = []
        for page in range(1, 12):
            u = f"https://gopharm.uz/api/drugs/{urllib.parse.quote(slug)}?location=&popular=false&page={page}&lan=ru"
            d = get_json(u)
            if not d:
                break
            results = d.get("results") or d.get("data") or []
            if not isinstance(results, list) or not results:
                break
            for r in results:
                r["_cat_name"] = cname
                out.append(r)
            if not d.get("next") and len(results) < 16:
                break
        return out

    all_raw = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for batch in ex.map(fetch_cat, slugs):
            all_raw.extend(batch)

    records = []
    seen = set()
    for item in all_raw:
        pid = item.get("id") or item.get("slug")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        price = item.get("price") or 0
        try:
            price = int(round(float(price)))
        except Exception:
            continue
        if price < 500:
            continue
        discount = item.get("discount") or 0
        old_price = None
        if discount and isinstance(discount, (int, float)) and 0 < discount < 90:
            old_price = int(round(price / (1.0 - discount / 100.0)))
            if old_price <= price:
                old_price = None

        name = (item.get("name") or "").strip()
        if not name:
            continue
        mfr = ""
        if isinstance(item.get("manufacturer"), dict):
            mfr = (item["manufacturer"].get("name") or "").strip()
        country = ""
        if isinstance(item.get("country"), dict):
            country = (item["country"].get("name") or "").strip()
        qpp = str(item.get("quantity_per_pack") or "").strip()
        unit = (item.get("unit") or "").strip()
        pack = f"{qpp} {unit}".strip() if qpp else unit
        subcat = (item.get("item_category2") or item.get("item_category") or item.get("_cat_name") or "Лекарственные препараты").strip()
        slug_str = item.get("slug") or str(pid)

        records.append({
            "store_slug": "gopharm",
            "store_name": "GoPharm",
            "store_type": "pharmacy",
            "city": "Toshkent",
            "category_code": "medicine",
            "subcategory": subcat,
            "name": name,
            "pack": pack,
            "description": (item.get("international_name") or "").strip(),
            "brand": mfr,
            "country": country,
            "barcode": (item.get("barcode") or "").strip(),
            "sku": str(pid),
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": True,
            "stock_qty": None,
            "url": f"https://gopharm.uz/product/{slug_str}",
            "image": item.get("image_thumbnail") or "",
            "source_api": "https://gopharm.uz/api/drugs/",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\gopharm.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} GoPharm items to {out_path} (raw={len(all_raw)})")

if __name__ == "__main__":
    main()
