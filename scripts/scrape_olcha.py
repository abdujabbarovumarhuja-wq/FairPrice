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

# Olcha categories mapped to FairPrice category_code
TARGETS = [
    ("televizory-audio-i-videotekhnika", "electronics", "Телевизоры, фото-видео и аудио", 35),
    ("noutbuki-planshety-kompyutery", "electronics", "Ноутбуки, принтеры, компьютеры", 35),
    ("telefony-gadzhety-aksessuary", "electronics", "Смартфоны, телефоны, гаджеты", 40),
    ("bytovaya-tekhnika-dlya-doma", "electronics", "Бытовая техника", 40),
    ("tekhnika-dlya-kukhni", "electronics", "Техника для кухни", 35),
    ("dlya-geymerov", "electronics", "Для геймеров", 20),
    ("elektrotransport", "electronics", "Электротранспорт", 15),
    ("krasota-i-zdorove", "medicine", "Красота и здоровье", 35),
]

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    tasks = []
    for alias, cat_code, cat_label, max_pages in TARGETS:
        # probe page 1 to see last_page
        d1 = get_json(f"https://api.olcha.uz/api/v2/products?category={alias}&per_page=20&page=1")
        if not d1 or not d1.get("data"):
            continue
        lp = int((d1["data"].get("paginator") or {}).get("last_page", 1) or 1)
        pages_to_get = min(lp, max_pages)
        print(f"Olcha {alias}: last_page={lp}, fetching {pages_to_get} pages")
        for pg in range(1, pages_to_get + 1):
            tasks.append((alias, cat_code, cat_label, pg))

    def fetch_one(t):
        alias, cat_code, cat_label, pg = t
        d = get_json(f"https://api.olcha.uz/api/v2/products?category={alias}&per_page=20&page={pg}")
        if not d or not d.get("data"):
            return []
        prods = d["data"].get("products") or []
        for p in prods:
            p["_fp_cat"] = cat_code
            p["_fp_cat_label"] = cat_label
        return prods

    all_raw = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for batch in ex.map(fetch_one, tasks):
            all_raw.extend(batch)

    records = []
    seen = set()
    for p in all_raw:
        pid = p.get("id")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        price = p.get("discount_price") or p.get("total_price") or 0
        old_price = p.get("max_price") or None
        try:
            price = int(round(float(str(price).replace(" ", ""))))
        except Exception:
            continue
        if price < 1000:
            continue
        if old_price is not None:
            try:
                old_price = int(round(float(str(old_price).replace(" ", ""))))
                if old_price <= price or old_price > price * 3:
                    old_price = None
            except Exception:
                old_price = None

        name_ru = (p.get("name_ru") or p.get("name") or "").strip()
        name_uz = (p.get("name_oz") or p.get("name_uz") or name_ru).strip()
        name_en = (p.get("name_en") or name_ru).strip()
        if not name_ru:
            continue
        cat_obj = p.get("category") if isinstance(p.get("category"), dict) else {}
        subcat = (cat_obj.get("name_ru") or p.get("_fp_cat_label") or "Электроника").strip()
        alias = p.get("alias") or str(pid)

        records.append({
            "store_slug": "olcha",
            "store_name": "Olcha.uz",
            "store_type": "marketplace",
            "city": "Toshkent",
            "category_code": p.get("_fp_cat", "electronics"),
            "subcategory": subcat,
            "name": name_ru,
            "name_uz": name_uz,
            "name_en": name_en,
            "pack": "",
            "description": (p.get("short_description_ru") or "").strip()[:300],
            "brand": "",
            "barcode": "",
            "sku": str(pid),
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": bool(p.get("in_stock", True)) and not bool(p.get("out_of_stock", False)),
            "stock_qty": p.get("quantity") if isinstance(p.get("quantity"), int) else None,
            "url": f"https://olcha.uz/ru/product/view/{alias}",
            "image": p.get("main_image") or "",
            "source_api": "https://api.olcha.uz/api/v2/products",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\olcha.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Olcha.uz items to {out_path} (raw={len(all_raw)})")

if __name__ == "__main__":
    main()
