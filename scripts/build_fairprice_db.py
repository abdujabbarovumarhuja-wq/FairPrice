import os
import re
import json
import csv
import math
import sqlite3
import statistics
from collections import defaultdict, Counter
from datetime import datetime, timezone

RAW_DIR = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\raw"
DB_DIR = r"C:\Users\chenk\.gemini\antigravity\scratch\FairPrice\db"
os.makedirs(DB_DIR, exist_ok=True)
os.makedirs(os.path.join(DB_DIR, "by_category"), exist_ok=True)
os.makedirs(os.path.join(DB_DIR, "seller_import_csv"), exist_ok=True)

RAW_FILES = [
    "radius_market.json",
    "korzinka.json",
    "makro.json",
    "shopuz_multi.json",
    "havas.json",
    "texnomart.json",
    "mediapark.json",
    "idea_uz.json",
    "olcha.json",
    "gopharm.json",
    "osonapteka.json",
    "arzonapteka_partners.json",
]

CATEGORY_I18N = {
    "food": {"uz": "Oziq-ovqat", "ru": "Продукты питания", "en": "Groceries"},
    "electronics": {"uz": "Texnika", "ru": "Техника", "en": "Electronics"},
    "medicine": {"uz": "Dori-darmon", "ru": "Здоровье и аптека", "en": "Health & pharmacy"},
}

SELLER_CSV_TUR = {
    "food": "oziq-ovqat",
    "electronics": "elektronika",
    "medicine": "dori",
}

STORE_LOGISTICS_DEFAULTS = {
    "supermarket": {"delivery_fee": 15000, "free_delivery_from": 200000, "min_order": 50000, "delivery_days": 1, "rating": 4.5},
    "electronics": {"delivery_fee": 35000, "free_delivery_from": 1000000, "min_order": 100000, "delivery_days": 1, "rating": 4.6},
    "marketplace": {"delivery_fee": 20000, "free_delivery_from": 500000, "min_order": 50000, "delivery_days": 2, "rating": 4.4},
    "pharmacy": {"delivery_fee": 15000, "free_delivery_from": 150000, "min_order": 30000, "delivery_days": 1, "rating": 4.5},
}

KNOWN_BRANDS = [
    # Electronics
    "Apple", "Samsung", "Xiaomi", "Redmi", "POCO", "Honor", "Huawei", "Vivo", "Oppo", "Realme",
    "OnePlus", "Nothing", "Google", "Tecno", "Infinix", "Nokia", "Motorola",
    "LG", "Sony", "Artel", "Shivaki", "Avalon", "Premier", "Hofmann", "Bosch", "Siemens",
    "Beko", "Indesit", "Haier", "Midea", "Gree", "AUX", "Chigo", "Hisense", "TCL", "Philips",
    "Panasonic", "Braun", "Tefal", "Moulinex", "Rowenta", "Dyson", "Karcher", "Vitek", "Polaris",
    "Scarlett", "Maxwell", "Kenwood", "DeLonghi", "Electrolux", "Zanussi", "Gorenje", "Whirlpool",
    "Lenovo", "HP", "Asus", "Acer", "Dell", "MSI", "Gigabyte", "Apple", "JBL", "Marshall",
    "Logitech", "Razer", "HyperX", "SteelSeries", "Canon", "Nikon", "Epson", "TP-Link", "Baseus",
    "Anker", "Ugreen", "2E", "Hoco", "Borofone", "Remax", "A4Tech", "Bloody", "Sven", "Defender",
    # Food & FMCG
    "Coca-Cola", "Pepsi", "Fanta", "Sprite", "Lipton", "Nestle", "Nescafe", "Jacobs", "Tchibo",
    "Greenfield", "Ahmad", "Tess", "Milka", "Alpen Gold", "Mars", "Snickers", "Twix", "Bounty",
    "KitKat", "Raffaello", "Ferrero", "Kinder", "Nutella", "Oreo", "Lay's", "Lays", "Pringles",
    "Cheetos", "Doritos", "Heinz", "Calve", "3 Желания", "Makfa", "Barilla", "Danone", "Activia",
    "Campina", "Lactel", "President", "Hochland", "Bongrain", "Валио", "Valio", "Простоквашино",
    "Домик в деревне", "Чудо", "ФрутоНяня", "Агуша", "Gerber", "Hipp", "Nestogen", "NAN",
    "Nutrilon", "Pampers", "Huggies", "Ariel", "Tide", "Persil", "Losk", "Fairy", "Finish",
    "Domestos", "Cif", "Vanish", "Lenor", "Vernel", "Colgate", "Oral-B", "Sensodyne", "Blend-a-med",
    "Dove", "Nivea", "Rexona", "Garnier", "L'Oreal", "Pantene", "Head & Shoulders", "Syoss",
    "Schwarzkopf", "Old Spice", "Gillette", "Borjomi", "Chortoq", "Hydrolife", "Nestle Pure Life",
    "Dena", "Bliss", "Сочная долина", "Rich", "Добрый", "Балтика", "Rozmetov", "Sherin",
    "Бабушкина Крынка", "Савушкин", "Доброе деревенское утро", "365 kun",
    # Pharma
    "Bayer", "Pfizer", "Novartis", "Sanofi", "Berlin-Chemie", "KRKA", "Teva", "Sandoz",
    "Gedeon Richter", "Abbott", "Servier", "Dr. Reddy", "Stada", "Takeda", "GSK", "AstraZeneca",
    "Roche", "Merck", "Boehringer", "Reckitt", "Solgar", "Now Foods", "Doppelherz", "Evalar",
    "Radiks", "Jurabek", "Nobel", "Nika Pharm", "Merrymed", "Remedy", "Dentafill", "Samarkand",
]
BRAND_PATTERNS = [(b, re.compile(r'(?i)(?:^|[\s«"\(\[,/])' + re.escape(b) + r'(?:$|[\s»"\)\],./])')) for b in sorted(set(KNOWN_BRANDS), key=len, reverse=True)]

def detect_brand(name, existing=""):
    if existing and len(existing.strip()) >= 2:
        return existing.strip()
    for b, pat in BRAND_PATTERNS:
        if pat.search(name):
            return b
    return ""

def extract_pack_unit(name, existing_pack="", cat_code="food"):
    if cat_code == "electronics":
        return "1 шт", "dona", 1.0
    text = f"{existing_pack} {name}".strip()
    # Weight kg
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:кг|kg)\b', text, re.I)
    if m:
        val = float(m.group(1).replace(",", "."))
        if 0.01 <= val <= 100:
            lbl = f"{val:g} кг"
            return lbl, "kg", round(val, 4)
    # Weight g (exclude 2G/3G/4G/5G network markers)
    m = re.search(r'(?<!\d)(\d+(?:[.,]\d+)?)\s*(?:гр\.?|г|g)\b', text, re.I)
    if m and not re.search(r'\b[2345]g\b', m.group(0), re.I):
        val = float(m.group(1).replace(",", "."))
        if 1 <= val <= 10000:
            lbl = f"{val:g} г"
            return lbl, "kg", round(val / 1000.0, 4)
    # Volume l
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:л|l)\b', text, re.I)
    if m:
        val = float(m.group(1).replace(",", "."))
        if 0.05 <= val <= 50:
            lbl = f"{val:g} л"
            return lbl, "l", round(val, 4)
    # Volume ml
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:мл|ml)\b', text, re.I)
    if m:
        val = float(m.group(1).replace(",", "."))
        if 1 <= val <= 10000:
            lbl = f"{val:g} мл"
            return lbl, "l", round(val / 1000.0, 4)
    # Pharmacy pack count №10, N20, 30 таб
    m = re.search(r'(?:№|N)\s*(\d{1,3})\b', text)
    if m:
        val = int(m.group(1))
        if 1 <= val <= 500:
            return f"№{val}", "dona", float(val)
    # Count шт / dona
    m = re.search(r'(\d{1,4})\s*(?:шт\.?|dona|таб\.?|капс\.?|пач\.?|уп\.?)', text, re.I)
    if m:
        val = int(m.group(1))
        if 1 <= val <= 1000:
            return f"{val} шт", "dona", float(val)
    if existing_pack:
        return existing_pack.strip()[:30], "dona", 1.0
    return "1 шт", "dona", 1.0

def normalize_key(name, brand="", cat_code="food", barcode="", fom_id=None):
    # 1. Exact barcode match (valid EAN-8 / EAN-13)
    bc = re.sub(r'\D', '', str(barcode or ""))
    if len(bc) in (8, 12, 13, 14) and not bc.startswith("000000"):
        return f"ean:{bc}"
    # 2. Exact pharmacy fom_id match
    if fom_id:
        return f"fom:{fom_id}"
    # 3. Canonical normalized name key for cross-store matching
    s = name.lower()
    s = s.replace("ё", "е").replace("'", "").replace("’", "").replace("‘", "").replace("`", "")
    # Normalize common Cyrillic/Latin retail noise words
    noise = [
        "смартфон", "телефон", "телевизор", "холодильник", "стиральная машина",
        "пылесос", "ноутбук", "планшет", "наушники", "кондиционер", "микроволновая печь",
        "умные часы", "смарт часы", "смарт-часы", "чайник", "утюг", "блендер", "миксер",
        "таблетки", "таб", "капсулы", "капс", "раствор", "супп", "рект", "пор", "сироп",
        "в ассортименте", "из корзинки", "вес", "уп", "дой-пак", "дой пак",
        "black", "white", "blue", "green", "silver", "gray", "grey", "gold", "purple", "pink",
        "черный", "белый", "синий", "зеленый", "серый", "серебристый", "золотой", "фиолетовый",
        "qora", "oq", "kok", "yashil", "kulrang",
    ]
    if cat_code == "electronics":
        # Extract strong model signature: brand + alphanumeric model codes + RAM/ROM
        # e.g. "Samsung Galaxy A55 5G 8/256GB" -> "samsung galaxy a55 8 256"
        s2 = re.sub(r'[^\w\s/+]', ' ', s)
        for w in ["смартфон", "телефон", "телевизор", "ноутбук", "планшет", "холодильник",
                  "стиральная", "машина", "пылесос", "кондиционер", "наушники", "часы",
                  "смарт", "smart", "tv", "led", "uhd", "4k", "full", "hd", "dual", "sim",
                  "global", "eu", "ru", "uz", "version", "new", "original",
                  "black", "white", "blue", "green", "silver", "gray", "grey", "gold", "purple", "pink",
                  "midnight", "starlight", "titanium", "graphite", "phantom", "awesome", "iceblue",
                  "черный", "белый", "синий", "зеленый", "серый", "золотой", "фиолетовый", "красный",
                  "qora", "oq", "kok", "yashil", "kulrang", "gb", "гб", "tb", "тб", "ram", "rom"]:
            s2 = re.sub(r'\b' + re.escape(w) + r'\b', ' ', s2)
        s2 = re.sub(r'[/+]', ' ', s2)
        tokens = [t for t in s2.split() if len(t) >= 2 or t.isdigit()]
        if len(tokens) >= 2:
            # Keep brand + first 5 distinguishing tokens
            sig = " ".join(tokens[:6])
            return f"el:{sig}"
    elif cat_code == "medicine":
        # Normalize drug name + dosage + count (e.g., "парацетамол 500мг 10")
        s2 = re.sub(r'№\s*', ' n', s)
        s2 = re.sub(r'(\d+)\s*(мг|г|мл|мкг|ме|mg|ml|mcg)', r'\1\2', s2)
        s2 = re.sub(r'[^\w\s]', ' ', s2)
        stop = {"таб", "таблетки", "таблетка", "tabletkalar", "капс", "капсулы", "пор", "порошок",
                "р", "раствор", "д", "в", "для", "приема", "внутрь", "инъекций", "инф", "супп", "рект",
                "мазь", "гель", "крем", "сироп", "капли", "спрей", "фл", "амп", "уп", "шт", "блист",
                "п", "о", "покрытые", "оболочкой", "пленочной"}
        tokens = [t for t in s2.split() if t not in stop and len(t) >= 2]
        if tokens:
            return f"med:{' '.join(tokens[:4])}"
    else:
        # Food / Grocery canonical matching: brand + main words + weight/volume
        s2 = re.sub(r'(\d+(?:[.,]\d+)?)\s*(кг|г|гр|л|мл|шт|kg|g|l|ml)', lambda m: m.group(1).replace(",", ".") + m.group(2), s)
        s2 = re.sub(r'[^\w\s.]', ' ', s2)
        stop = {"из", "корзинки", "в", "с", "со", "и", "на", "для", "по", "вес", "уп", "пач", "бут", "пэт",
                "дой", "пак", "ст", "б", "ж", "без", "от", "до"}
        tokens = [t for t in s2.split() if t not in stop and len(t) >= 2]
        if tokens:
            return f"food:{' '.join(tokens[:5])}"
    clean = re.sub(r'[^a-zа-я0-9]+', '_', s).strip('_')
    return f"{cat_code}:{clean[:60]}"

def compute_unit_price(price, unit, qty, cat_code="food"):
    if cat_code == "electronics" or not qty or qty <= 0:
        return None
    if unit in ("kg", "l"):
        return int(round(price / qty))
    if unit == "dona" and qty > 1:
        return int(round(price / qty))
    return None

def main():
    now_iso = datetime.now(timezone.utc).isoformat()
    raw_all = []
    file_counts = {}
    for fn in RAW_FILES:
        p = os.path.join(RAW_DIR, fn)
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        file_counts[fn] = len(data)
        raw_all.extend(data)

    print(f"Loaded {len(raw_all)} raw records from {len(file_counts)} files:")
    for k, v in file_counts.items():
        print(f"  {k}: {v}")

    # Clean, normalize & deduplicate per store
    offers = []
    seen_store_item = set()
    stores_map = {}

    for r in raw_all:
        name = re.sub(r'\s+', ' ', (r.get("name") or "")).strip()
        if not name or len(name) < 2:
            continue
        try:
            price = int(round(float(r.get("price") or 0)))
        except Exception:
            continue
        if price < 500 or price > 500_000_000:
            continue
        old_price = r.get("old_price")
        if old_price is not None:
            try:
                old_price = int(round(float(old_price)))
                if old_price <= price or old_price > price * 5:
                    old_price = None
            except Exception:
                old_price = None

        store_slug = (r.get("store_slug") or "unknown").strip()
        store_name = (r.get("store_name") or store_slug).strip()
        store_type = (r.get("store_type") or "supermarket").strip()
        city = (r.get("city") or "Toshkent").strip()
        cat_code = (r.get("category_code") or "food").strip()
        if cat_code not in ("food", "electronics", "medicine"):
            cat_code = "food"

        # Deduplicate within the same store by normalized name + price or sku
        dedup_name = re.sub(r'[^a-zа-я0-9]+', '', name.lower())
        dedup_key = (store_slug, dedup_name[:50])
        if dedup_key in seen_store_item:
            continue
        seen_store_item.add(dedup_key)

        brand = detect_brand(name, r.get("brand") or "")
        pack_lbl, unit, qty = extract_pack_unit(name, r.get("pack") or "", cat_code)
        unit_price = compute_unit_price(price, unit, qty, cat_code)
        match_key = normalize_key(name, brand, cat_code, r.get("barcode") or "", r.get("fom_id"))

        if store_slug not in stores_map:
            defaults = STORE_LOGISTICS_DEFAULTS.get(store_type, STORE_LOGISTICS_DEFAULTS["supermarket"])
            stores_map[store_slug] = {
                "id": store_slug,
                "name": store_name,
                "type": store_type,
                "city": city,
                "rating": r.get("pharmacy_rating") or defaults["rating"],
                "delivery_fee": defaults["delivery_fee"],
                "free_delivery_from": defaults["free_delivery_from"],
                "min_order": defaults["min_order"],
                "delivery_days": defaults["delivery_days"],
                "offers_count": 0,
            }
        stores_map[store_slug]["offers_count"] += 1

        shown_disc = int(round((1.0 - price / old_price) * 100)) if (old_price and old_price > price) else 0

        offers.append({
            "offer_id": f"{store_slug}|{len(offers)+1:06d}",
            "match_key": match_key,
            "store_id": store_slug,
            "store_name": store_name,
            "store_type": store_type,
            "city": city,
            "category_code": cat_code,
            "subcategory": (r.get("subcategory") or CATEGORY_I18N[cat_code]["ru"]).strip(),
            "name": name,
            "name_uz": (r.get("name_uz") or name).strip(),
            "name_en": (r.get("name_en") or name).strip(),
            "brand": brand,
            "pack": pack_lbl,
            "unit": unit,
            "qty": qty,
            "price": price,
            "old_price": old_price,
            "shown_discount_pct": shown_disc,
            "unit_price": unit_price,
            "currency": "UZS",
            "barcode": (r.get("barcode") or "").strip(),
            "sku": str(r.get("sku") or ""),
            "in_stock": bool(r.get("in_stock", True)),
            "stock_qty": r.get("stock_qty"),
            "url": (r.get("url") or "").strip(),
            "image": (r.get("image") or "").strip(),
            "description": (r.get("description") or "").strip(),
            "source_api": (r.get("source_api") or "").strip(),
            "scraped_at": r.get("scraped_at") or now_iso,
        })

    # Group into product families by match_key
    groups = defaultdict(list)
    for o in offers:
        groups[o["match_key"]].append(o)

    # Filter bad cross-store false matches (if max_price > 4.5 * min_price in same match_key, split by store to stay clean!)
    clean_groups = {}
    split_idx = 0
    for mk, grp in groups.items():
        if len(grp) > 1:
            prices = [x["price"] for x in grp]
            if max(prices) > min(prices) * 4.5:
                for x in grp:
                    split_idx += 1
                    new_k = f"{mk}#s{split_idx}"
                    x["match_key"] = new_k
                    clean_groups[new_k] = [x]
                continue
        clean_groups[mk] = grp

    # Build FairPrice families & enrich offers with price_vs_median / promo_verdict / badges
    families = []
    cross_store_comparisons = []
    demo_products = []

    fam_num = 0
    for mk, grp in clean_groups.items():
        fam_num += 1
        fam_id = f"f{fam_num:05d}"
        grp.sort(key=lambda x: x["price"])
        prices = [x["price"] for x in grp]
        min_p = prices[0]
        max_p = prices[-1]
        med_p = int(round(statistics.median(prices)))
        unique_stores = {x["store_id"] for x in grp}
        savings_uzs = max_p - min_p
        savings_pct = int(round((1.0 - min_p / max_p) * 100)) if (max_p > min_p and len(unique_stores) > 1) else 0

        rep = grp[0]
        cat_code = rep["category_code"]

        has_real_deal = False
        for idx_o, x in enumerate(grp):
            x["family_id"] = fam_id
            x["price_vs_median"] = round(x["price"] / med_p, 3) if med_p > 0 else 1.0
            badges = []
            if idx_o == 0 and len(unique_stores) > 1:
                badges.append("cheapest")
            # Discount verification logic matching FairPrice AI concepts
            if x["old_price"] and x["old_price"] > x["price"]:
                if len(unique_stores) > 1 and x["price"] <= med_p * 0.97:
                    x["promo_verdict"] = "real"
                    has_real_deal = True
                    badges.append("verified_deal")
                elif len(unique_stores) > 1 and x["price"] > med_p * 1.10:
                    x["promo_verdict"] = "SUSPICIOUS_DISCOUNT"
                    badges.append("above_median")
                else:
                    x["promo_verdict"] = "real" if x["shown_discount_pct"] >= 5 else "NO_DISCOUNT"
                    if x["promo_verdict"] == "real":
                        has_real_deal = True
            else:
                x["promo_verdict"] = "NO_DISCOUNT"
            x["badges"] = badges

        fam_obj = {
            "id": fam_id,
            "match_key": mk,
            "name": {"uz": rep["name_uz"], "ru": rep["name"], "en": rep["name_en"]},
            "brand": rep["brand"],
            "category": {"code": cat_code, "name": CATEGORY_I18N[cat_code]},
            "subcategory": rep["subcategory"],
            "pack": rep["pack"],
            "unit": rep["unit"],
            "qty": rep["qty"],
            "image": next((x["image"] for x in grp if x["image"]), ""),
            "offers_count": len(grp),
            "stores_count": len(unique_stores),
            "min_price": min_p,
            "max_price": max_p,
            "median_price": med_p,
            "savings_uzs": savings_uzs,
            "savings_pct": savings_pct,
            "cheapest_store": rep["store_name"],
            "has_real_deal": has_real_deal,
        }
        families.append(fam_obj)

        # Cross-store comparison record (products found in 2+ distinct stores!)
        if len(unique_stores) >= 2:
            cross_store_comparisons.append({
                "family_id": fam_id,
                "name": rep["name"],
                "brand": rep["brand"],
                "category_code": cat_code,
                "subcategory": rep["subcategory"],
                "pack": rep["pack"],
                "stores_count": len(unique_stores),
                "min_price": min_p,
                "max_price": max_p,
                "median_price": med_p,
                "savings_uzs": savings_uzs,
                "savings_pct": savings_pct,
                "cheapest_store": rep["store_name"],
                "offers": [
                    {
                        "store_id": x["store_id"],
                        "store_name": x["store_name"],
                        "price": x["price"],
                        "old_price": x["old_price"],
                        "unit_price": x["unit_price"],
                        "name_in_store": x["name"],
                        "url": x["url"],
                    }
                    for x in grp
                ],
            })

        # FairPrice /demo/products compatible record (for all cross-store items + top catalog items)
        demo_products.append({
            "id": fam_id,
            "name": rep["name_uz"],
            "pack": rep["pack"],
            "unit": rep["unit"],
            "qty": rep["qty"],
            "base_price": med_p,
            "category": rep["subcategory"],
            "category_code": cat_code,
            "image": fam_obj["image"],
            "brand": rep["brand"],
            "name_i18n": {"uz": rep["name_uz"], "ru": rep["name"], "en": rep["name_en"]},
            "pack_i18n": {"uz": rep["pack"], "ru": rep["pack"], "en": rep["pack"]},
            "category_i18n": CATEGORY_I18N[cat_code],
            "source": "live_uzbekistan_retail",
            "cheapest": {
                "store_id": rep["store_id"],
                "store_name": rep["store_name"],
                "price": rep["price"],
                "old_price": rep["old_price"],
                "unit_price": rep["unit_price"],
                "unit": rep["unit"],
                "badge": "DEAL" if rep["promo_verdict"] == "real" else "OK",
                "flags": rep["badges"],
                "verdict": {"status": rep["promo_verdict"], "reasons": [], "coverage": len(unique_stores)},
            },
            "offers": [
                {
                    "store_id": x["store_id"],
                    "store_name": x["store_name"],
                    "price": x["price"],
                    "old_price": x["old_price"],
                    "unit_price": x["unit_price"],
                    "unit": x["unit"],
                    "url": x["url"],
                    "badge": "DEAL" if x["promo_verdict"] == "real" else "OK",
                    "flags": x["badges"],
                    "verdict": {"status": x["promo_verdict"], "reasons": [], "coverage": len(unique_stores)},
                }
                for x in grp
            ],
        })

    cross_store_comparisons.sort(key=lambda x: (-x["stores_count"], -x["savings_pct"], -x["savings_uzs"]))

    # Category summary matching /consumer/categories
    cat_summary = []
    for code in ("food", "electronics", "medicine"):
        c_offers = [o for o in offers if o["category_code"] == code]
        c_fams = [f for f in families if f["category"]["code"] == code]
        c_cross = [c for c in cross_store_comparisons if c["category_code"] == code]
        cat_summary.append({
            "code": code,
            "name": CATEGORY_I18N[code],
            "families": len(c_fams),
            "products": len(c_fams),
            "offers": len(c_offers),
            "cross_store_matched": len(c_cross),
        })

    stores_list = sorted(stores_map.values(), key=lambda s: -s["offers_count"])

    meta = {
        "source": "live_uzbekistan_retail",
        "generated_at": now_iso,
        "currency": "UZS",
        "total_stores": len(stores_list),
        "total_families": len(families),
        "total_offers": len(offers),
        "total_cross_store_matches": len(cross_store_comparisons),
        "categories": cat_summary,
        "stores": stores_list,
        "note": "Real live retail prices collected from public Uzbekistan retail catalogs & APIs.",
    }

    # 1. Write offers_all.jsonl
    jsonl_path = os.path.join(DB_DIR, "offers_all.jsonl")
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for o in offers:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")

    # 2. Write FairPrice master catalog JSON (meta + categories + stores + demo_products)
    catalog_path = os.path.join(DB_DIR, "fairprice_catalog.json")
    with open(catalog_path, "w", encoding="utf-8") as f:
        json.dump({
            "meta": meta,
            "categories": cat_summary,
            "stores": stores_list,
            "products": demo_products,
        }, f, ensure_ascii=False)

    # 3. Write cross_store_comparisons.json
    cross_path = os.path.join(DB_DIR, "cross_store_comparisons.json")
    with open(cross_path, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": now_iso,
            "total_matched_products": len(cross_store_comparisons),
            "items": cross_store_comparisons,
        }, f, ensure_ascii=False, indent=2)

    # 4. Write split category JSONs
    for code in ("food", "electronics", "medicine"):
        cat_items = [o for o in offers if o["category_code"] == code]
        with open(os.path.join(DB_DIR, "by_category", f"{code}.json"), "w", encoding="utf-8") as f:
            json.dump({"category": code, "count": len(cat_items), "generated_at": now_iso, "items": cat_items}, f, ensure_ascii=False)

    # 5. Write FairPrice Seller Portal import CSVs (exact schema: nom,tur,soni,narx,foiz; <=490 rows each)
    offers_by_store = defaultdict(list)
    for o in offers:
        offers_by_store[o["store_id"]].append(o)

    csv_files_written = 0
    for s in stores_list:
        sid = s["id"]
        s_items = offers_by_store[sid]
        if len(s_items) < 5:
            continue
        # Prioritize discounted or diverse items up to 490 rows (Seller Portal UI limit is 500 rows / 2 MB)
        s_sorted = sorted(s_items, key=lambda x: (-x["shown_discount_pct"], x["name"]))[:490]
        csv_path = os.path.join(DB_DIR, "seller_import_csv", f"{sid}_fairprice_import.csv")
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["nom", "tur", "soni", "narx", "foiz"])
            for x in s_sorted:
                qty_int = x["stock_qty"] if (isinstance(x["stock_qty"], int) and x["stock_qty"] > 0) else 25
                foiz = x["shown_discount_pct"] if x["shown_discount_pct"] > 0 else 0
                w.writerow([x["name"][:120], SELLER_CSV_TUR[x["category_code"]], qty_int, x["price"], foiz])
        csv_files_written += 1

    # 6. Write SQLite database with full indexes
    sqlite_path = os.path.join(DB_DIR, "fairprice_master.sqlite")
    if os.path.exists(sqlite_path):
        os.remove(sqlite_path)
    conn = sqlite3.connect(sqlite_path)
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE metadata (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE stores (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            city TEXT,
            rating REAL,
            delivery_fee INTEGER,
            free_delivery_from INTEGER,
            min_order INTEGER,
            delivery_days INTEGER,
            offers_count INTEGER
        );
        CREATE TABLE families (
            id TEXT PRIMARY KEY,
            match_key TEXT,
            name_ru TEXT NOT NULL,
            name_uz TEXT,
            name_en TEXT,
            brand TEXT,
            category_code TEXT NOT NULL,
            subcategory TEXT,
            pack TEXT,
            unit TEXT,
            qty REAL,
            image TEXT,
            offers_count INTEGER,
            stores_count INTEGER,
            min_price INTEGER,
            max_price INTEGER,
            median_price INTEGER,
            savings_uzs INTEGER,
            savings_pct INTEGER,
            cheapest_store TEXT,
            has_real_deal INTEGER
        );
        CREATE TABLE offers (
            offer_id TEXT PRIMARY KEY,
            family_id TEXT NOT NULL,
            store_id TEXT NOT NULL,
            store_name TEXT NOT NULL,
            store_type TEXT,
            city TEXT,
            category_code TEXT NOT NULL,
            subcategory TEXT,
            name TEXT NOT NULL,
            name_uz TEXT,
            name_en TEXT,
            brand TEXT,
            pack TEXT,
            unit TEXT,
            qty REAL,
            price INTEGER NOT NULL,
            old_price INTEGER,
            shown_discount_pct INTEGER,
            unit_price INTEGER,
            price_vs_median REAL,
            promo_verdict TEXT,
            currency TEXT,
            barcode TEXT,
            sku TEXT,
            in_stock INTEGER,
            stock_qty INTEGER,
            url TEXT,
            image TEXT,
            source_api TEXT,
            scraped_at TEXT,
            FOREIGN KEY (family_id) REFERENCES families(id),
            FOREIGN KEY (store_id) REFERENCES stores(id)
        );
        CREATE INDEX idx_offers_cat ON offers(category_code);
        CREATE INDEX idx_offers_store ON offers(store_id);
        CREATE INDEX idx_offers_family ON offers(family_id);
        CREATE INDEX idx_offers_price ON offers(price);
        CREATE INDEX idx_offers_barcode ON offers(barcode);
        CREATE INDEX idx_offers_brand ON offers(brand);
        CREATE INDEX idx_families_cat ON families(category_code);
        CREATE INDEX idx_families_stores ON families(stores_count);
    """)

    for k, v in [
        ("generated_at", now_iso),
        ("currency", "UZS"),
        ("total_stores", str(len(stores_list))),
        ("total_families", str(len(families))),
        ("total_offers", str(len(offers))),
        ("total_cross_store_matches", str(len(cross_store_comparisons))),
    ]:
        cur.execute("INSERT INTO metadata VALUES (?, ?)", (k, v))

    cur.executemany(
        "INSERT INTO stores VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(s["id"], s["name"], s["type"], s["city"], s["rating"], s["delivery_fee"], s["free_delivery_from"], s["min_order"], s["delivery_days"], s["offers_count"]) for s in stores_list]
    )
    cur.executemany(
        "INSERT INTO families VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(f["id"], f["match_key"], f["name"]["ru"], f["name"]["uz"], f["name"]["en"], f["brand"], f["category"]["code"], f["subcategory"], f["pack"], f["unit"], f["qty"], f["image"], f["offers_count"], f["stores_count"], f["min_price"], f["max_price"], f["median_price"], f["savings_uzs"], f["savings_pct"], f["cheapest_store"], 1 if f["has_real_deal"] else 0) for f in families]
    )
    cur.executemany(
        "INSERT INTO offers VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(o["offer_id"], o["family_id"], o["store_id"], o["store_name"], o["store_type"], o["city"], o["category_code"], o["subcategory"], o["name"], o["name_uz"], o["name_en"], o["brand"], o["pack"], o["unit"], o["qty"], o["price"], o["old_price"], o["shown_discount_pct"], o["unit_price"], o["price_vs_median"], o["promo_verdict"], o["currency"], o["barcode"], o["sku"], 1 if o["in_stock"] else 0, o["stock_qty"], o["url"], o["image"], o["source_api"], o["scraped_at"]) for o in offers]
    )
    conn.commit()
    conn.close()

    # 7. Write summary stats JSON for reporting
    summary = {
        "meta": meta,
        "csv_files_written": csv_files_written,
        "top_cross_store_examples": {
            code: [c for c in cross_store_comparisons if c["category_code"] == code][:8]
            for code in ("food", "electronics", "medicine")
        },
        "discount_stats": {
            "total_with_old_price": sum(1 for o in offers if o["old_price"]),
            "verified_deals": sum(1 for o in offers if o["promo_verdict"] == "real"),
            "suspicious_discounts": sum(1 for o in offers if o["promo_verdict"] == "SUSPICIOUS_DISCOUNT"),
        },
        "with_barcode": sum(1 for o in offers if o["barcode"]),
        "with_unit_price": sum(1 for o in offers if o["unit_price"]),
        "with_brand": sum(1 for o in offers if o["brand"]),
    }
    with open(os.path.join(DB_DIR, "summary_stats.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n=== BUILD COMPLETE ===")
    print(f"Total Offers:             {len(offers):,}")
    print(f"Total Product Families:   {len(families):,}")
    print(f"Total Stores/Pharmacies:  {len(stores_list):,}")
    print(f"Cross-Store Matches (2+): {len(cross_store_comparisons):,}")
    print(f"Seller CSV files written: {csv_files_written}")
    for c in cat_summary:
        print(f"  [{c['code']:<11}] offers={c['offers']:,}, families={c['families']:,}, cross_store={c['cross_store_matched']:,}")

if __name__ == "__main__":
    main()
