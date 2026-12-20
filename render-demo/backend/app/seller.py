"""Только расчёт скидки по синтетическим предложениям, без импорта, чата и записи."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.app.demo import D
from demodata import i18n
import statistics
router = APIRouter(prefix="/seller")

def _market(pid: str) -> dict | None:
    prices = [o["prices"][-1] for key, o in D()["offers"].items() if key.startswith(pid + "|")]
    if not prices:
        return None
    return {"median": round(statistics.median(prices)), "min": min(prices), "max": max(prices), "stores": len(prices)}


class DiscountIn(BaseModel):
    store_id: str = Field(max_length=16)
    product_id: str = Field(max_length=16)
    old_price: int = Field(gt=0, le=10**9)
    new_price: int = Field(gt=0, le=10**9)
    lang: str = "uz"


def _product_row(pid: str) -> tuple:
    return next(p for p in D()["products"] if p[0] == pid)


@router.get("/stores/{store_id}/offers")
def store_offers(store_id: str) -> list[dict]:
    d = D()
    if not any(s["id"] == store_id for s in d["stores"]):
        raise HTTPException(404, "store_not_found")
    out = []
    for key, o in d["offers"].items():
        pid, sid = key.split("|")
        if sid == store_id:
            p = _product_row(pid)
            out.append({"product_id": pid, "name": i18n.BASE.get(d["product_meta"][pid]["base"], (p[1],) * 3)[0], "pack": p[2],
                        "price": o["prices"][-1], "market": _market(pid)})
    return sorted(out, key=lambda r: (r["name"], r["pack"]))


def _discount_text(lang: str, f: dict) -> str:
    lang = lang if lang in ("uz", "ru", "en") else "uz"
    if f["verdict"] == "no_discount":
        return {"uz": "Yangi narx eski narxdan past emas, bu chegirma emas.",
                "ru": "Новая цена не ниже старой, это не скидка.",
                "en": "The new price is not below the old price, so this is not a discount."}[lang]
    if f["verdict"] == "ok":
        return {"uz": "Eski narx {min_30d} so'm oxirgi 30 kundagi eng past narxdan baland emas: {shown}% chegirma qonuniy.",
                "ru": "Старая цена не выше минимальной за 30 дней ({min_30d} сум): скидка {shown}% допустима.",
                "en": "The old price is not above the 30-day minimum ({min_30d} UZS): a {shown}% discount is allowed."}[lang].format(**f)
    return {"uz": "Eski narx {old_price} so'm oxirgi 30 kundagi eng past narxdan ({min_30d} so'm) baland: bunday chegirma soxta hisoblanadi. "
                  "Eski narx sifatida {min_30d} so'mni ko'rsating, qonuniy chegirma {legit}% bo'ladi.",
            "ru": "Старая цена {old_price} сум выше минимальной за 30 дней ({min_30d} сум): такая скидка считается ложной. "
                  "Укажите старую цену {min_30d} сум, законная скидка составит {legit}%.",
            "en": "The old price {old_price} UZS is above the 30-day minimum ({min_30d} UZS): this discount would count as fake. "
                  "Use {min_30d} UZS as the old price; the lawful discount is then {legit}%."}[lang].format(**f)


@router.post("/discount-check")
def discount_check(body: DiscountIn) -> dict:
    d = D()
    if not any(s["id"] == body.store_id for s in d["stores"]):
        raise HTTPException(404, "store_not_found")
    offer = d["offers"].get(f"{body.product_id}|{body.store_id}")
    if not offer:
        raise HTTPException(404, "offer_not_found")
    min30 = min(offer["prices"][-60:])               # 30 kun = 60 ta o'lchov (12 soatlik qadam)
    verdict = "no_discount" if body.new_price >= body.old_price else ("ok" if body.old_price <= min30 else "fake")
    shown = round((body.old_price - body.new_price) / body.old_price * 100, 1) if body.new_price < body.old_price else 0.0
    legit = round(max(0.0, (min30 - body.new_price) / min30 * 100), 1)
    facts = {"verdict": verdict, "old_price": body.old_price, "new_price": body.new_price, "min_30d": min30,
             "shown": shown, "legit": legit}
    text, mode = _discount_text(body.lang, facts), "simple"
    p = _product_row(body.product_id)
    return {"verdict": verdict, "product": {"id": body.product_id, "name": i18n.BASE.get(d["product_meta"][body.product_id]["base"], (p[1],) * 3)[0], "pack": p[2]},
            "current_price": offer["prices"][-1], "min_30d": min30, "old_price": body.old_price, "new_price": body.new_price,
            "shown_discount_pct": shown, "legit_discount_pct": legit, "recommended_old_price": min30,
            "market": _market(body.product_id), "text": text, "ai_mode": mode, "source": "demo"}
