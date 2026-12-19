import urllib.request
import ssl
import json
import re
import html as html_mod
from datetime import datetime, timezone

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9",
}

def get_html(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        return r.read().decode("utf-8", errors="ignore")

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    offer_urls = set()
    for page in range(1, 10):
        url = "https://havasfood.uz/ru/offers/" if page == 1 else f"https://havasfood.uz/ru/offers/page/{page}/"
        try:
            body = get_html(url)
        except Exception:
            break
        links = re.findall(r'href="(https://havasfood\.uz/ru/offers/[^"/?#]+/)"', body)
        new_links = [l for l in links if l not in offer_urls and "/page/" not in l]
        if not new_links:
            break
        offer_urls.update(new_links)
    # Also check homepage
    try:
        home = get_html("https://havasfood.uz/ru/")
        for l in re.findall(r'href="(https://havasfood\.uz/ru/offers/[^"/?#]+/)"', home):
            if "/page/" not in l:
                offer_urls.add(l)
    except Exception:
        pass

    print(f"Havas offer URLs found: {len(offer_urls)}")
    records = []
    for u in sorted(offer_urls):
        try:
            body = get_html(u)
        except Exception:
            continue
        title_m = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S | re.I)
        if not title_m:
            title_m = re.search(r'<title>(.*?)</title>', body, re.S | re.I)
        title = html_mod.unescape(re.sub(r'<[^>]+>', '', title_m.group(1))).strip() if title_m else ""
        title = re.sub(r'\s*[-–|]\s*HAVAS.*$', '', title, flags=re.I).strip()
        plain = re.sub(r'<script[^>]*>.*?</script>', '', body, flags=re.S | re.I)
        plain = re.sub(r'<style[^>]*>.*?</style>', '', plain, flags=re.S | re.I)
        plain = html_mod.unescape(re.sub(r'<[^>]+>', ' ', plain))
        plain = re.sub(r'\s+', ' ', plain)
        price_m = re.search(r'(\d[\d\s\xa0]{2,9})\s*(?:UZS|сум|so[\'’]?m)', plain, re.I)
        if not title or not price_m:
            continue
        price = int(re.sub(r'\D', '', price_m.group(1)))
        if price <= 0:
            continue
        img_m = re.search(r'<meta property="og:image" content="([^"]+)"', body)
        img = img_m.group(1) if img_m else ""
        records.append({
            "store_slug": "havas",
            "store_name": "Havas",
            "store_type": "supermarket",
            "city": "Toshkent",
            "category_code": "food",
            "subcategory": "Специальные предложения Havas",
            "name": title,
            "pack": "",
            "description": "",
            "brand": "",
            "barcode": "",
            "sku": u.rstrip("/").split("/")[-1],
            "price": price,
            "old_price": None,
            "currency": "UZS",
            "in_stock": True,
            "stock_qty": None,
            "url": u,
            "image": img,
            "source_api": "https://havasfood.uz/ru/offers/",
            "scraped_at": scraped_at,
        })

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\havas.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} Havas items to {out_path}")

if __name__ == "__main__":
    main()
