"""Aqlli savat (OpenCesta g'oyasi): savatni qaysi do'konda (yoki 2–3 do'konga bo'lib) arzonga olish, yetkazib berish va minimal buyurtma bilan.

Shartnoma: docs/basket-api.md. Yetkazib berish, bepul yetkazib berish chegarasi va minimal buyurtma SINTETIK
(do'kon turi va id'dan deterministik), javobda logistics_synthetic=true.
"""
from __future__ import annotations

import hashlib
from itertools import product
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.app import consumer
from backend.app.demo import D
from demodata import i18n

router = APIRouter(prefix="/consumer", tags=["basket"])

MAX_ITEMS = 12
SPLIT_MIN_GAIN = 0.03          # bo'lib olish kamida 3% arzon bo'lsa tavsiya qilinadi
UNLOCK_NEAR = 30000            # bepul yetkazib berishgacha shuncha qolsa, maslahat beramiz
# (yetkazib berish, bepul yetkazib berish chegarasi, minimal buyurtma, kun) — do'kon turi bo'yicha
_BASE = {"marketplace": (12000, 150000, 0, 2), "supermarket": (15000, 200000, 50000, 1),
         "electronics": (25000, 1_500_000, 0, 3), "pharmacy": (10000, 100000, 20000, 1)}


def logistics(store: dict) -> dict[str, int]:
    """Sintetik, deterministik: bir xil do'kon har safar bir xil shartlar."""
    fee, free, minimum, days = _BASE.get(store["type"], _BASE["supermarket"])
    h = int(hashlib.sha1(store["id"].encode()).hexdigest(), 16)
    return {"delivery_fee": fee + (h % 4) * 1000, "free_delivery_from": free + (h // 7 % 3) * 10000 if free else 0,
            "min_order": minimum, "delivery_days": days + h // 11 % 2}


class Line(BaseModel):
    product_id: str = Field(max_length=16)
    qty: int = Field(ge=1, le=20)


class BasketIn(BaseModel):
    items: list[Line] = Field(min_length=1, max_length=40)
    max_stores: int = Field(default=3, ge=1, le=3)
    lang: str = "uz"


def _delivery(lg: dict[str, int], goods: int) -> int:
    return 0 if lg["free_delivery_from"] and goods >= lg["free_delivery_from"] else lg["delivery_fee"]


def _plan(assign: dict[str, str], qty: dict[str, int], price, stores: dict[str, dict], info: dict[str, dict]) -> dict[str, Any]:
    """assign: product_id -> store_id. Do'konlar bo'yicha guruhlab, yetkazib berish va minimal buyurtmani hisoblaydi."""
    by_store: dict[str, list[str]] = {}
    for pid, sid in assign.items():
        by_store.setdefault(sid, []).append(pid)
    out, goods_all, delivery_all = [], 0, 0
    for sid in sorted(by_store, key=lambda s: stores[s]["name"]):
        lg = logistics(stores[sid])
        lines = []
        for pid in by_store[sid]:
            p = price(pid, sid)
            lines.append({"product_id": pid, "name": info[pid]["name"], "pack": info[pid]["pack"], "qty": qty[pid], "price": p,
                          "line_total": p * qty[pid], "promo_verdict": consumer._verdict(pid, sid),
                          "flags": len(consumer._flags(pid, sid))})
        goods = sum(x["line_total"] for x in lines)
        fee = _delivery(lg, goods)
        gap = max(0, lg["free_delivery_from"] - goods) if lg["free_delivery_from"] else 0
        out.append({"store": consumer._store(sid), "lines": lines, "goods_total": goods, "delivery_fee": fee,
                    "free_delivery_from": lg["free_delivery_from"], "free_delivery_gap": gap, "min_order": lg["min_order"],
                    "min_order_ok": goods >= lg["min_order"], "delivery_days": lg["delivery_days"], "grand_total": goods + fee})
        goods_all += goods
        delivery_all += fee
    return {"stores": out, "goods_total": goods_all, "delivery_total": delivery_all, "grand_total": goods_all + delivery_all,
            "stores_count": len(out)}


def _parts(mask: int):
    """Все разбиения на две непустые группы. Младший бит слева исключает повторы."""
    rest = mask & (mask - 1)
    right = rest
    while right:
        yield mask ^ right, right
        right = (right - 1) & rest


def _split(wanted: list[str], qty: dict[str, int], offered: dict[str, set[str]],
           stores: dict[str, dict], max_stores: int) -> dict[str, str] | None:
    """Минимум с доставкой при покупке в двух или трёх разных магазинах."""
    if max_stores < 2 or len(wanted) < 2:
        return None
    # Бит соответствует одной позиции со всей её запрошенной массой/количеством.
    # Более дорогая позиция может дать бесплатную доставку или закрыть минимум заказа.
    full = (1 << len(wanted)) - 1
    costs: list[list[tuple[int, str]]] = [[] for _ in range(full + 1)]
    for sid, store in stores.items():
        bills = [(0, 0)]
        for i, pid in enumerate(wanted):
            if sid in offered[pid]:
                line = consumer._current(pid, sid) * qty[pid]
                bills += [(mask | (1 << i), goods + line) for mask, goods in bills]
        lg = logistics(store)
        for mask, goods in bills[1:]:
            if goods >= lg["min_order"]:
                costs[mask].append((goods + _delivery(lg, goods), sid))
    # Для группы достаточно трёх лучших магазинов: не больше двух из них
    # могут быть заняты другими группами в этом же разбиении.
    for options in costs:
        options.sort()
        del options[max_stores:]
    costs[0] = [(0, "")]  # пустая третья группа при покупке в двух магазинах

    best = float("inf")
    winner = None

    def consider(a: int, b: int, c: int = 0):
        nonlocal best, winner
        x, y, z = costs[a], costs[b], costs[c]
        if not x or not y or not z or x[0][0] + y[0][0] + z[0][0] >= best:
            return
        for (px, sx), (py, sy), (pz, sz) in product(x, y, z):
            if sx != sy and sx != sz and sy != sz and px + py + pz < best:
                best = px + py + pz
                winner = ((a, sx), (b, sy), (c, sz))

    # При равной сумме оставляем вариант с меньшим числом магазинов.
    for left, right in _parts(full):
        consider(left, right)
    if max_stores >= 3:
        for first, rest in _parts(full):
            if costs[first]:
                for second, third in _parts(rest):
                    consider(first, second, third)
    if winner is None:
        return None
    return {pid: sid for i, pid in enumerate(wanted) for mask, sid in winner if mask & (1 << i)}


def plan_basket(items: dict[str, int], max_stores: int = 3) -> dict[str, Any]:
    if len(items) > MAX_ITEMS:
        raise HTTPException(400, "too_many_items")
    ix = consumer._ix()
    unknown = [p for p in items if p not in ix["family_of"]]
    if unknown:
        raise HTTPException(404, detail={"error": "unknown_product", "ids": unknown})
    stores = ix["stores"]
    price = consumer._current
    info = {}
    for pid in items:
        p = ix["products"][pid]
        info[pid] = {"name": consumer._family_base(ix["family_of"][pid])["name"], "pack": i18n.pack_i18n(p[2])}
    offered = {pid: set(ix["by_product"][pid]) for pid in items}
    unavailable = [pid for pid, s in offered.items() if not s]
    wanted = [pid for pid in items if pid not in unavailable]
    result: dict[str, Any] = {"source": "demo", "logistics_synthetic": True, "unavailable": unavailable, "notes": [],
                              "items": [{"product_id": pid, "qty": items[pid], **info[pid], "offers_count": len(offered[pid])} for pid in items]}
    if not wanted:
        return {**result, "single": None, "split": None, "recommended": None, "saving_vs_single": 0, "alternatives": []}

    def total(assign):
        return _plan(assign, items, price, stores, info)

    singles = []
    for sid in sorted(stores):
        if all(sid in offered[pid] for pid in wanted):
            plan = total({pid: sid for pid in wanted})
            if all(s["min_order_ok"] for s in plan["stores"]):
                singles.append(plan)
    singles.sort(key=lambda p: (p["grand_total"], p["stores"][0]["store"]["name"]))

    assign = _split(wanted, items, offered, stores, max_stores)
    split = total(assign) if assign else None

    single = singles[0] if singles else None
    rec = None
    if single and split:
        rec = "split" if split["grand_total"] <= single["grand_total"] * (1 - SPLIT_MIN_GAIN) else "single"
    elif single:
        rec = "single"
    elif split:
        rec = "split"
    saving = single["grand_total"] - split["grand_total"] if rec == "split" and single else 0
    chosen = single if rec == "single" else split
    notes = []
    if rec == "split":
        notes.append("split_saves")
    for s in (chosen["stores"] if chosen else []):
        if 0 < s["free_delivery_gap"] <= UNLOCK_NEAR:
            notes.append(f"free_delivery_gap:{s['store']['id']}:{s['free_delivery_gap']}")
    return {**result, "single": single, "split": split, "recommended": rec, "saving_vs_single": saving,
            "alternatives": singles[1:4], "notes": notes}


@router.post("/basket/plan")
def basket_plan(body: BasketIn) -> dict[str, Any]:
    merged: dict[str, int] = {}
    for line in body.items:
        merged[line.product_id] = min(20, merged.get(line.product_id, 0) + line.qty)
    return plan_basket(merged, body.max_stores)


@router.get("/basket/logistics")
def basket_logistics() -> list[dict[str, Any]]:
    return [{"store_id": s["id"], "name": s["name"], "type": s["type"], **logistics(s)}
            for s in sorted(D()["stores"], key=lambda x: x["id"])]
