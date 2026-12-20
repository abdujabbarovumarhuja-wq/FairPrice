"""Iste'molchi API (/consumer/*). Kontrakt: docs/api-contract.md (bo'lim «Iste'molchi API»).

Ma'lumot — yagona sintetik baza demodata/generate.py (backend.app.demo.D()), shuning uchun Xaridor ilovasi,
Qo'mita paneli va PDF bir xil narx va buzilishlarni ko'rsatadi. Postgres shart emas.

Bir xil tovar (nom + brend) bitta «oila» (family): ichida qadoq variantlari (0,5 l / 1 l ...). Har variantning
do'konlardagi narxi alohida (bir xil qadoqni solishtirish to'g'ri). Matnlar uz / ru / en obyekti ({uz, ru, en}).
"""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from statistics import median
from typing import Any

from fastapi import APIRouter, HTTPException

from backend.app.demo import D, _image
from backend.app.food_profiles import food_profile
from demodata import i18n
from demodata.generate import image_slug
from ml.gen_explanations import explanations

router = APIRouter(prefix="/consumer", tags=["consumer"])

SYNTHETIC_NOTE = "DEMO MA'LUMOT — sintetik"
MAX_LIMIT = 100
_LAYER = {"FAKE_DISCOUNT": "A", "PRICE_GOUGING": "B", "PRICE_ANOMALY": "B"}   # остальное — правило уведомлений («N»)
_PARAM_KEYS = ("increase_pct", "old_price", "new_price", "lead_hours", "deviation_pct", "median", "price",
               "pre_discount_min", "pct_min", "pct_max", "old", "new", "overpay_pct", "months", "monthly", "total",
               "stock", "carts", "hours")


def _limit(n: int) -> int:
    return max(1, min(n, MAX_LIMIT))


def _slug(text: str) -> str:
    return image_slug(text)


@lru_cache(maxsize=1)
def _index_for(data_id: int) -> dict[str, Any]:
    """Индексы поверх D(): товары, семьи (название + бренд), магазины, нарушения по (товар, магазин)."""
    d = D()
    products = {p[0]: p for p in d["products"]}
    by_product: dict[str, list[str]] = defaultdict(list)
    for key in d["offers"]:
        pid, sid = key.split("|")
        by_product[pid].append(sid)
    families: dict[str, list[str]] = defaultdict(list)
    family_of: dict[str, str] = {}
    for pid, p in products.items():
        m = d["product_meta"][pid]
        fid = _slug(m['base'])
        families[fid].append(pid)
        family_of[pid] = fid
    for pids in families.values():
        pids.sort(key=lambda x: (products[x][5], x))          # маленькая фасовка первой
    viol: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for v in d["violations"]:
        if not v["product_id"]:
            continue
        stores = v["evidence"].get("stores") if v["kind"] == "SYNC_INCREASE" else [v["store_id"]]
        for sid in stores or []:
            viol[(v["product_id"], sid)].append(v)
    return {"products": products, "families": dict(families), "family_of": family_of,
            "stores": {s["id"]: s for s in d["stores"]}, "by_product": dict(by_product), "viol": dict(viol)}


def _ix() -> dict[str, Any]:
    return _index_for(id(D()))


def _current(pid: str, sid: str) -> int:
    return D()["offers"][f"{pid}|{sid}"]["prices"][-1]


def _family_base(fid: str) -> dict[str, Any]:
    ix, d = _ix(), D()
    pids = ix["families"][fid]
    meta = d["product_meta"][pids[0]]
    base, brand = i18n.base_i18n(meta["base"]), ""
    sub = ix["products"][pids[0]][6]
    q = [d["product_meta"][p]["quality_score"] for p in pids]
    return {"id": fid, "name": dict(base), "base": base, "brand": brand,
            "category": {"code": meta["category"], "name": i18n.category_i18n(meta["category"])},
            "subcategory": i18n.subcategory_i18n(sub), "quality_score": round(sum(q) / len(q)),
            "image": _image(pids[0])}


def _variant(pid: str) -> dict[str, Any]:
    ix = _ix()
    p = ix["products"][pid]
    prices = [_current(pid, s) for s in ix["by_product"][pid]]
    unit, qty = p[3], p[4]
    return {"id": pid, "pack": i18n.pack_i18n(p[2]), "unit": unit, "qty": qty, "offers_count": len(prices),
            "min_price": min(prices), "unit_price": _unit_price(min(prices), unit, qty, _is_food(pid))}


def _is_food(pid: str) -> bool:
    return D()["product_meta"][pid]["category"] == "food"


def _unit_price(price: float, unit: str, qty: float, food: bool = False) -> dict[str, Any] | None:
    """Цена за кг/л — только для еды; хлеб и яйца — за штуку (dona). У техники и лекарств единицы нет."""
    if unit in ("kg", "L") and qty:
        return {"value": round(price / qty), "unit": unit}
    if unit == "dona" and food and qty:
        return {"value": round(price / qty), "unit": "dona"}
    return None


def _store(sid: str) -> dict[str, Any]:
    s = _ix()["stores"][sid]
    return {"id": s["id"], "name": s["name"], "type": s["type"], "city": i18n.city_i18n(s["city"]),
            "rating": s["rating"]}


def _verdict(pid: str, sid: str) -> str:
    """none — акции нет; real — акция по правилу; suspicious — сигнал; fake — факт нарушения."""
    o = D()["offers"][f"{pid}|{sid}"]
    if not o["old_price"]:
        return "none"
    kinds = {v["kind"] for v in _ix()["viol"].get((pid, sid), [])}
    if "FAKE_DISCOUNT" in kinds or o["verdict"]["status"] == "FACT":
        return "fake"
    return "real" if o["verdict"]["status"] == "NORMAL" else "suspicious"


def _flags(pid: str, sid: str) -> list[dict[str, Any]]:
    """Ogohlantirishlar: kod + parametrlar (matnni ilova o'z tilida yasaydi) + o'zbekcha zaxira matn."""
    out = []
    for v in _ix()["viol"].get((pid, sid), []):
        params = {k: v["evidence"][k] for k in _PARAM_KEYS if isinstance(v["evidence"].get(k), (int, float))}
        params["store"] = _ix()["stores"][sid]["name"]
        if v["kind"] == "SYNC_INCREASE":
            params["n"] = len(v["evidence"].get("stores", []))
        out.append({"code": v["kind"], "layer": _LAYER.get(v["kind"], "N"), "severity": v["severity"],
                    "text": v["summary_uz"], "params": params, "explain": explanations(v)})
    return out


def _offer_view(pid: str, sid: str, median_price: float) -> dict[str, Any]:
    o = D()["offers"][f"{pid}|{sid}"]
    p = _ix()["products"][pid]
    price = o["prices"][-1]
    inst = o.get("installment")
    installment = None
    if inst:
        total = inst["monthly"] * inst["months"]
        installment = {"monthly": inst["monthly"], "months": inst["months"], "total": total,
                       "overpay_pct": round((total - price) / price * 100, 1)}
    return {
        "offer_id": f"{pid}|{sid}", "store": _store(sid), "price": price, "old_price": o["old_price"],
        "shown_discount_pct": o["verdict"].get("shown_discount_pct") if o["old_price"] else None,
        "promo_verdict": _verdict(pid, sid), "rating": o["rating"], "unit_price": _unit_price(price, p[3], p[4], _is_food(pid)),
        "installment": installment, "stock_left": o.get("stock_left"),
        "price_vs_median": round(price / median_price, 2), "flags": _flags(pid, sid), "badges": [],
    }


def _product_offers(pid: str) -> list[dict[str, Any]]:
    sids = _ix()["by_product"][pid]
    med = median(_current(pid, s) for s in sids)
    views = [_offer_view(pid, s, med) for s in sids]
    views.sort(key=lambda v: (v["price"], v["store"]["name"]))
    min_price = views[0]["price"]
    views[0]["badges"].append("cheapest")
    max(views, key=lambda v: (v["rating"], -v["price"]))["badges"].append("best_quality")
    max(views, key=lambda v: v["rating"] / (v["price"] / min_price))["badges"].append("best_value")
    return views


def _resolve(any_id: str) -> tuple[str, str]:
    """Принимает id семьи или id варианта; возвращает (семья, выбранный вариант)."""
    ix = _ix()
    if any_id in ix["families"]:
        return any_id, ix["families"][any_id][0]
    if any_id in ix["family_of"]:
        return ix["family_of"][any_id], any_id
    raise HTTPException(404, "Tovar topilmadi")


def _haystack(fid: str) -> str:
    fb = _family_base(fid)
    parts = [*fb["name"].values(), *fb["subcategory"].values(), *fb["category"]["name"].values()]
    return " ".join(parts).lower()


@router.get("/categories")
def categories() -> list[dict[str, Any]]:
    ix = _ix()
    out = []
    for code in i18n.CATEGORY:
        fids = [f for f, pids in ix["families"].items() if D()["product_meta"][pids[0]]["category"] == code]
        pids = [p for f in fids for p in ix["families"][f]]
        out.append({"code": code, "name": i18n.category_i18n(code), "families": len(fids), "products": len(pids),
                    "offers": sum(len(ix["by_product"][p]) for p in pids)})
    return out


@router.get("/search")
def search(q: str = "", category: str | None = None, limit: int = 20, offset: int = 0,
           sort: str = "", verified: bool = False) -> dict[str, Any]:
    ix = _ix()
    qn = q.strip().lower()
    items = []
    for fid in ix["families"]:
        fb = _family_base(fid)
        if category and fb["category"]["code"] != category:
            continue
        if qn and qn not in _haystack(fid):
            continue
        variants = [_variant(p) for p in ix["families"][fid]]
        d0 = variants[0]
        prices = {s: _current(d0["id"], s) for s in ix["by_product"][d0["id"]]}
        cheapest = min(prices, key=prices.get)
        names = " ".join(fb["name"].values()).lower()
        items.append({**fb, "variants": variants, "offers_count": sum(v["offers_count"] for v in variants),
                      "min_price": min(prices.values()), "max_price": max(prices.values()),
                      "savings_pct": round((max(prices.values()) - min(prices.values())) / max(prices.values()) * 100),
                      "cheapest_store": ix["stores"][cheapest]["name"],
                      "_rank": (0 if any(n.lower().startswith(qn) for n in fb["name"].values()) else 1,
                                0 if qn in names else 1, fb["name"]["uz"])})
    def has_deal(it):
        return any(_verdict(v["id"], s) == "real" for v in it["variants"]
                   for s in ix["by_product"][v["id"]])

    if verified:
        items = [it for it in items if has_deal(it)]
    items.sort(key=lambda x: x["_rank"])
    if sort == "cheap":
        items.sort(key=lambda x: x["min_price"])
    elif sort == "spread":
        items.sort(key=lambda x: -x["savings_pct"])
    total = len(items)
    start = max(0, offset)
    items = items[start : start + _limit(limit)]
    for it in items:
        it.pop("_rank")
        it["has_real_deal"] = verified or has_deal(it)
    return {"note": SYNTHETIC_NOTE, "query": q, "total": total, "items": items}


@router.get("/compare")
def compare(ids: str = "") -> dict[str, Any]:
    """2–3 ta variantni yonma-yon: narx, birlik narxi, do'konlar, narx farqi, sifat, chegirma belgilari va g'olib ko'rsatkichlar."""
    pids = list(dict.fromkeys(x for x in ids.split(",") if x.strip()))[:3]
    if not pids:
        raise HTTPException(400, "ids kerak")
    ix = _ix()
    unknown = [p for p in pids if p not in ix["family_of"]]
    if unknown:
        raise HTTPException(404, "Tovar topilmadi: " + ",".join(unknown))
    items = []
    for pid in pids:
        offers = _product_offers(pid)
        fb, p = _family_base(ix["family_of"][pid]), ix["products"][pid]
        prices = [o["price"] for o in offers]
        verdicts = {v: sum(o["promo_verdict"] == v for o in offers) for v in ("real", "fake", "suspicious")}
        cheapest = offers[0]
        items.append({
            "product_id": pid, "family": {"id": fb["id"], "name": fb["name"], "image": fb["image"], "category": fb["category"],
                                          "quality_score": fb["quality_score"]},
            "pack": i18n.pack_i18n(p[2]), "unit": p[3], "offers_count": len(offers),
            "min_price": prices[0], "median_price": round(median(prices)), "max_price": prices[-1],
            "spread_pct": round((prices[-1] - prices[0]) / prices[0] * 100, 1) if prices[0] else 0.0,
            "cheapest_store": cheapest["store"], "unit_price": cheapest["unit_price"], "verdicts": verdicts,
            "flags": sum(len(o["flags"]) for o in offers)})
    same_category = len({i["family"]["category"]["code"] for i in items}) == 1
    units = {(i["unit_price"] or {}).get("unit") for i in items}
    comparable_units = len(items) > 1 and None not in units and len(units) == 1

    def best(key, pick, ok=True):
        if not ok or len(items) < 2:
            return None
        win = pick(items, key=key)
        tied = [i for i in items if key(i) == key(win)]
        return None if len(tied) > 1 else win["product_id"]          # ichma-ich bo'lsa g'olib yo'q

    winners = {
        "price": best(lambda i: i["min_price"], min, same_category),
        "unit_price": best(lambda i: (i["unit_price"] or {}).get("value", 0), min, comparable_units),
        "quality": best(lambda i: i["family"]["quality_score"], max),
        "spread": best(lambda i: i["spread_pct"], min),
    }
    return {"note": SYNTHETIC_NOTE, "items": items, "same_category": same_category,
            "comparable_units": comparable_units, "winners": winners}


@router.get("/families/{family_id}")
def family(family_id: str) -> dict[str, Any]:
    """Семья товара и её варианты (фасовки). Можно передать и id варианта — он станет выбранным."""
    fid, selected = _resolve(family_id)
    result = {"note": SYNTHETIC_NOTE, "family": _family_base(fid),
              "variants": [_variant(p) for p in _ix()["families"][fid]], "selected": selected}
    if _is_food(selected):
        result["nutrition"] = food_profile(fid)
    return result


@router.get("/products/{product_id}/offers")
def product_offers(product_id: str) -> dict[str, Any]:
    if product_id not in _ix()["family_of"]:
        raise HTTPException(404, "Tovar topilmadi")
    p = _ix()["products"][product_id]
    return {"note": SYNTHETIC_NOTE, "family": _family_base(_ix()["family_of"][product_id]),
            "product": {"id": product_id, "pack": i18n.pack_i18n(p[2]), "unit": p[3], "qty": p[4]},
            "offers": _product_offers(product_id)}


@router.get("/products/{product_id}/history")
def product_history(product_id: str) -> dict[str, Any]:
    """Дневные точки (последний снимок каждых суток) за 30 дней; «старая цена» известна только в текущем снимке."""
    if product_id not in _ix()["family_of"]:
        raise HTTPException(404, "Tovar topilmadi")
    from demodata.generate import _iso, _ts

    d = D()
    series = []
    for s in sorted(_ix()["by_product"][product_id], key=lambda x: _current(product_id, x)):
        o = d["offers"][f"{product_id}|{s}"]
        pts = [{"date": _iso(_ts(i))[:10], "price": o["prices"][i], "old_price": None}
               for i in range(0, len(o["prices"]), 2)]          # шаг 12 ч -> по одной точке в сутки (12:00)
        pts[-1]["old_price"] = o["old_price"]
        series.append({"offer_id": f"{product_id}|{s}", "store": _store(s), "min_30d": min(o["prices"]),
                       "points": pts})
    p = _ix()["products"][product_id]
    return {"note": SYNTHETIC_NOTE, "family": _family_base(_ix()["family_of"][product_id]),
            "product": {"id": product_id, "pack": i18n.pack_i18n(p[2]), "unit": p[3], "qty": p[4]},
            "series": series}


@router.get("/deals")
def deals(category: str | None = None, limit: int = 20) -> dict[str, Any]:
    """Faqat tekshiruvdan o'tgan HAQIQIY aksiyalar (soxta va shubhalilar chiqarilmaydi)."""
    d, ix = D(), _ix()
    items = []
    for key, o in d["offers"].items():
        pid, sid = key.split("|")
        if not o["old_price"] or _verdict(pid, sid) != "real":
            continue
        fb = _family_base(ix["family_of"][pid])
        if category and fb["category"]["code"] != category:
            continue
        price, p = o["prices"][-1], ix["products"][pid]
        items.append({"family": fb, "product": {"id": pid, "pack": i18n.pack_i18n(p[2])}, "offer_id": key,
                      "store": _store(sid), "price": price, "old_price": o["old_price"],
                      "discount_pct": round((o["old_price"] - price) / o["old_price"] * 100)})
    items.sort(key=lambda x: (-x["discount_pct"], x["offer_id"]))
    return {"note": SYNTHETIC_NOTE, "total": len(items), "items": items[:_limit(limit)]}


@router.get("/unit-stats")
def unit_stats() -> dict:
    """Статистика: чем измеряется товар (кг / л / штука / упаковка). Единицы определил AI, Python проверил по фасовке."""
    from ml.units import stats
    data = stats(D())
    data["examples"] = {u: [i18n.base_i18n(b) for b in names] for u, names in data["examples"].items()}
    return {"source": "demo", "note": SYNTHETIC_NOTE, **data}


@router.get("/insights")
def market_insights() -> dict:
    from ml.insights import public_insights
    return public_insights()


@router.get("/products/{product_id}/drivers")
def product_drivers(product_id: str, store: str | None = None) -> dict:
    from ml.drivers import describe, unknown
    from ml.insights import snapshot
    if product_id not in _ix()["products"]:
        raise HTTPException(404, "Tovar topilmadi")
    if store is None:
        store = min(_ix()["by_product"][product_id], key=lambda sid: (_current(product_id, sid), _ix()["stores"][sid]["name"]))
    key = f"{product_id}|{store}"
    if key not in D()["offers"]:
        raise HTTPException(404, "Taklif topilmadi")
    row = snapshot()["drivers"].get(key) or describe(unknown(key))
    return {"source": "demo", "note": SYNTHETIC_NOTE, **{k: v for k, v in row.items() if k != "hash"}}
