import urllib.request
import urllib.parse
import ssl
import json
import re
import html as html_mod
import concurrent.futures
from datetime import datetime, timezone

ctx = ssl._create_unverified_context()
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9",
}

def get_html(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        return r.read().decode("utf-8", "ignore")

STORES = [
    ("baraka", "Baraka Market", "supermarket"),
    ("store-5", "Сырная лавка", "supermarket"),
    ("korzinka", "Korzinka", "supermarket"),
    ("makro", "Makro", "supermarket"),
]

def parse_cards(body, store_slug, store_name, store_type, scraped_at):
    out = []
    articles = re.findall(r'<article class="card pc">(.*?)</article>', body, re.S)
    for art in articles:
        link_m = re.search(r'<h3><a href="([^"]+)">(.*?)</a></h3>', art, re.S)
        if not link_m:
            continue
        href = link_m.group(1)
        title = html_mod.unescape(re.sub(r'<[^>]+>', '', link_m.group(2))).strip()
        if not title:
            continue

        now_m = re.search(r'<span class="now price">(.*?)</span>', art, re.S)
        if not now_m:
            continue
        now_txt = html_mod.unescape(re.sub(r'<[^>]+>', '', now_m.group(1)))
        now_digits = re.sub(r'\D', '', now_txt)
        if not now_digits:
            continue
        price = int(now_digits)
        if price <= 0:
            continue

        old_price = None
        old_m = re.search(r'<span class="old price">(.*?)</span>', art, re.S)
        if old_m:
            old_digits = re.sub(r'\D', '', html_mod.unescape(re.sub(r'<[^>]+>', '', old_m.group(1))))
            if old_digits:
                op = int(old_digits)
                if op > price:
                    old_price = op

        brand = ""
        bm = re.search(r'<p class="small muted"[^>]*>(.*?)</p>', art, re.S)
        if bm:
            btxt = html_mod.unescape(re.sub(r'<[^>]+>', '', bm.group(1))).strip()
            parts = [x.strip() for x in btxt.split("·")]
            if parts and "магазин" not in parts[0].lower():
                brand = parts[0]

        pack = ""
        um = re.search(r'<span class="unitp">(.*?)</span>', art, re.S)
        if um:
            utxt = html_mod.unescape(re.sub(r'<[^>]+>', '', um.group(1))).strip()
            pack = utxt.split("·")[0].strip()

        img = ""
        im = re.search(r'/_next/image\?url=([^&"]+)', art)
        if im:
            img = urllib.parse.unquote(im.group(1))

        slug_id = href.rstrip("/").split("/")[-1]
        out.append({
            "store_slug": store_slug if store_slug != "store-5" else "syrnaya_lavka",
            "store_name": store_name,
            "store_type": store_type,
            "city": "Toshkent",
            "category_code": "food",
            "subcategory": "Продукты питания",
            "name": title,
            "pack": pack,
            "description": "",
            "brand": brand,
            "barcode": "",
            "sku": f"shopuz_{store_slug}_{slug_id}",
            "price": price,
            "old_price": old_price,
            "currency": "UZS",
            "in_stock": True,
            "stock_qty": None,
            "url": f"https://shopuz.app{href}",
            "image": img,
            "source_api": f"https://shopuz.app/ru/tashkent/catalog?store={store_slug}",
            "scraped_at": scraped_at,
        })
    return out

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    all_records = []
    for slug, sname, stype in STORES:
        seen = set()
        store_items = []
        for page in range(1, 25):
            url = f"https://shopuz.app/ru/tashkent/catalog?store={slug}&page={page}"
            try:
                body = get_html(url)
            except Exception:
                break
            cards = parse_cards(body, slug, sname, stype, scraped_at)
            added = 0
            for c in cards:
                if c["sku"] not in seen:
                    seen.add(c["sku"])
                    store_items.append(c)
                    added += 1
            if added == 0:
                break
        print(f"ShopUz store={sname}: {len(store_items)} items")
        all_records.extend(store_items)

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\shopuz_multi.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_records, f, ensure_ascii=False)
    print(f"Saved {len(all_records)} ShopUz multi-store items to {out_path}")

if __name__ == "__main__":
    main()
