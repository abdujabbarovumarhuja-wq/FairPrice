import urllib.request
import ssl
import json
import time
from datetime import datetime, timezone

ctx = ssl._create_unverified_context()
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Origin": "https://osonapteka.uz",
    "Referer": "https://osonapteka.uz/",
}

QUERIES = [
    "парацетамол", "ибупрофен", "аспирин", "амоксициллин", "азитромицин", "цефтриаксон",
    "омепразол", "панкреатин", "мезим", "фестал", "но-шпа", "цитрамон", "нурофен", "кеторол",
    "анальгин", "диклофенак", "вольтарен", "лоратадин", "цетрин", "супрастин", "фенистил",
    "амброксол", "мукалтин", "ацц", "бромгексин", "стрепсилс", "терафлю", "анвимакс",
    "ингавирин", "арбидол", "виферон", "анаферон", "смекта", "энтерол", "линекс", "бифидум",
    "дюфалак", "эссенциале", "карсил", "канефрон", "цистон", "валидол", "корвалол",
    "кардиомагнил", "бисопролол", "конкор", "лозартан", "эналаприл", "амлодипин", "метформин",
    "аторвастатин", "витамин", "магне", "омега", "кальций", "цинк", "железо", "аскорбиновая",
    "хлоргексидин", "мирамистин", "бепантен", "пантенол", "левомеколь", "активированный уголь",
    "нафтизин", "снуп", "отривин", "аквамарис", "дексаметазон", "преднизолон", "ципрофлоксацин",
    "левофлоксацин", "метронидазол", "флуконазол", "ацикловир", "нимесил", "найз", "пенталгин",
    "спазмалгон", "темпалгин", "глицин", "тенотен", "афобазол", "ново-пассит", "валериана",
]

def search_oson(q):
    # Try common body shapes for OsonApteka /api/web/Product/Search
    for payload in [
        {"searchText": q, "page": 1, "pageSize": 50},
        {"search": q, "limit": 50},
        {"query": q},
    ]:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request("https://osonapteka.uz/api/web/Product/Search", data=body, headers=HEADERS, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
                d = json.loads(r.read().decode("utf-8"))
                items = (d.get("data") or {}).get("items") if isinstance(d, dict) else None
                if isinstance(items, list) and items:
                    return items, payload
        except urllib.error.HTTPError as e:
            if e.code == 429:
                return "RATE_LIMIT", None
        except Exception:
            pass
    return [], None

def main():
    scraped_at = datetime.now(timezone.utc).isoformat()
    records = []
    seen = set()
    working_key = None

    for idx, q in enumerate(QUERIES):
        if working_key is None:
            res, payload = search_oson(q)
            if res == "RATE_LIMIT":
                print("Hit 429 on OsonApteka, stopping politely.")
                break
            if payload:
                working_key = list(payload.keys())[0]
                print(f"OsonApteka payload key detected: {working_key}, first batch={len(res)}")
        else:
            payload = {working_key: q, "page": 1, "pageSize": 50}
            req = urllib.request.Request(
                "https://osonapteka.uz/api/web/Product/Search",
                data=json.dumps(payload).encode("utf-8"),
                headers=HEADERS,
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
                    d = json.loads(r.read().decode("utf-8"))
                    res = (d.get("data") or {}).get("items") or []
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    print(f"Hit 429 at query {idx}, stopping politely.")
                    break
                res = []
            except Exception:
                res = []

        for it in res:
            slug = it.get("slug") or it.get("productName")
            if not slug or slug in seen:
                continue
            seen.add(slug)
            min_p = it.get("minPrice") or 0
            max_p = it.get("maxPrice") or 0
            try:
                price = int(round(float(min_p)))
            except Exception:
                continue
            if price < 500:
                continue
            name = (it.get("productName") or "").strip()
            if not name:
                continue
            records.append({
                "store_slug": "osonapteka",
                "store_name": "OsonApteka (мин. цена аптек)",
                "store_type": "pharmacy",
                "city": "Toshkent",
                "category_code": "medicine",
                "subcategory": (it.get("anatomicalTherapeuticChemicalName") or "Лекарственные препараты").strip(),
                "name": name,
                "pack": "",
                "description": (it.get("anatomicalTherapeuticChemicalCode") or "").strip(),
                "brand": (it.get("manufacturerName") or it.get("brandName") or "").strip(),
                "barcode": "",
                "sku": str(slug),
                "price": price,
                "old_price": int(round(float(max_p))) if (max_p and float(max_p) > price * 1.05 and float(max_p) < price * 4) else None,
                "currency": "UZS",
                "in_stock": bool(it.get("pharmacyCount", 1) > 0),
                "stock_qty": it.get("pharmacyCount"),
                "url": it.get("uri") or f"https://osonapteka.uz/{slug}",
                "image": it.get("imageURI") or "",
                "source_api": "https://osonapteka.uz/api/web/Product/Search",
                "scraped_at": scraped_at,
            })
        time.sleep(0.25)

    out_path = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw\osonapteka.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    print(f"Saved {len(records)} OsonApteka medicine items to {out_path}")

if __name__ == "__main__":
    main()
