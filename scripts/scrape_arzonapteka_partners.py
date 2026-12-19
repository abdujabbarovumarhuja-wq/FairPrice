import urllib.request
import urllib.parse
import ssl
import json
import time
import re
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
            with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if attempt == 2:
                print(f"ERR {url}: {e}")
                return None
            time.sleep(0.8 * (attempt + 1))

def slugify(s):
    s = re.sub(r'[^a-zA-Z0-9а-яА-ЯёЁ]+', '_', s.lower()).strip('_')
    return s[:40] or "pharmacy"

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    # Pull up to 10 pages of 10-20 pharmacies from official public partner feed (region_id=2 = Tashkent)
    # Using small limit per request so each JSON payload stays fast and reliable
    records = []
    pharmacies_seen = set()
    cursor = None
    max_orgs = 35
    orgs_fetched = 0

    while orgs_fetched < max_orgs:
        url = "https://arzonapteka.uz/api/partners/v1/offers?region_id=2&limit=5"
        if cursor:
            url += f"&cursor={urllib.parse.quote(str(cursor))}"
        d = get_json(url)
        if not d or not d.get("data"):
            break
        batch = d["data"]
        for entry in batch:
            org = entry.get("organization") or {}
            org_name = (org.get("name") or "ArzonApteka Partner").strip()
            org_slug = (org.get("slug") or slugify(org_name)).strip()
            org_id = org.get("id") or org_slug
            if org_id in pharmacies_seen:
                continue
            pharmacies_seen.add(org_id)
            orgs_fetched += 1
            items = entry.get("items") or []
            # Cap per pharmacy if huge, or take all valid items up to 600 per pharmacy for great breadth across pharmacies
            for it in items[:600]:
                if not it.get("in_stock", True):
                    continue
                price = it.get("price") or 0
                try:
                    price = int(round(float(price)))
                except Exception:
                    continue
                if price < 500:
                    continue
                name = (it.get("display_name") or "").strip()
                if not name:
                    continue
                mfr = ""
                if isinstance(it.get("manufacturer"), dict):
                    mfr = (it["manufacturer"].get("name") or "").strip()
                fom_id = it.get("fom_id")
                records.append({
                    "store_slug": f"arzon_{slugify(org_slug)}",
                    "store_name": org_name,
                    "store_type": "pharmacy",
                    "city": "Toshkent",
                    "category_code": "medicine",
                    "subcategory": "Аптечные препараты (Rx)" if it.get("prescription_status") == "rx" else "Аптечные препараты (OTC)",
                    "name": name,
                    "pack": "",
                    "description": f"fom_id:{fom_id}" if fom_id else "",
                    "brand": mfr,
                    "barcode": "",
                    "sku": f"fom_{fom_id}" if fom_id else name[:40],
                    "fom_id": fom_id,
                    "price": price,
                    "old_price": None,
                    "currency": "UZS",
                    "in_stock": True,
                    "stock_qty": it.get("available_quantity"),
                    "url": f"https://arzonapteka.uz/ru",
                    "image": "",
                    "pharmacy_address": (org.get("address") or "").strip(),
                    "pharmacy_rating": org.get("rating"),
                    "source_api": "https://arzonapteka.uz/api/partners/v1/offers",
                    "scraped_at": scraped_at,
                })
        meta = d.get("meta") or {}
        cursor = meta.get("next_cursor")
        print(f"ArzonApteka partner feed: orgs={orgs_fetched}, total_records={len(records)}, next_cursor={bool(cursor)}")
        if not cursor:
            break

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\arzonapteka_partners.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} ArzonApteka partner pharmacy offers across {orgs_fetched} pharmacies to {out_path}")

if __name__ == "__main__":
    main()
