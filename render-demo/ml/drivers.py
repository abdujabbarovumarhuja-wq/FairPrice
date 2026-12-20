"""Наблюдаемые факторы роста: некаузальная декомпозиция на одном интервале цен."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from math import isfinite
from statistics import median

from demodata.generate import STEP
from ml.llm import LANGS, narrative
from ml.notices import INCREASE_MIN_PCT

LABELS = {
    "commission": ("Komissiya o‘zgarishi", "Изменение комиссии", "Commission change"),
    "sync": ("Bir vaqtda narx oshishi", "Синхронный рост", "Synchronized increase"),
    "category": ("Kategoriya bo‘yicha o‘sish", "Рост в категории", "Category trend"),
    "store": ("Shu do‘konga xos sakrash", "Скачок в этом магазине", "Store-specific jump"),
    "scarcity": ("O‘zgarmagan qoldiq belgisi", "Неизменный счётчик остатков", "Unchanged stock counter"),
    "installment": ("Muddatli to‘lov ustamasi", "Наценка рассрочки", "Installment markup"),
    "pre_promo": ("Aksiyadan oldingi ko‘tarilish", "Рост перед акцией", "Pre-promotion rise"),
}
UNKNOWN = ("Sabab aniqlanmadi.", "Причина не установлена.", "The cause is undetermined.")
CAUTION = ("Bu omillar narx bilan bir vaqtda kuzatilgan. Sababiy bog‘liqlik tasdiqlanmagan.",
           "Факторы наблюдались одновременно с изменением цены. Причинная связь не установлена.",
           "These observations coincide with the price change. A causal link has not been established.")


def parse(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def pct(old, new):
    if type(old) not in (int, float) or type(new) not in (int, float):
        return None
    if old <= 0 or new <= 0 or not isfinite(old) or not isfinite(new):
        return None
    return 100 * (new - old) / old


def decompose(change, *, fee=None, sync=None, category=None, peers=(), signals=()):
    """Вычитаем уже объяснённую часть из пересекающихся оценок; округляем остаток последним."""
    if change is None or change <= 0:
        return [], 100.0
    rows, remaining = [], 10000

    def add(code, cumulative, ev):
        nonlocal remaining
        target = min(10000, max(0, round(10000 * cumulative / change)))
        amount = min(remaining, max(0, target - (10000 - remaining)))
        if amount:
            rows.append({"code": code, "share_pct": amount / 100, "evidence": ev})
            remaining -= amount

    if fee:
        old, new = fee["old_rate"], fee["new_rate"]
        if 0 <= old < new < 100:
            add("commission", 100 * (new - old) / (100 - new), fee)
    if sync:
        add("sync", sync["pct_min"], sync)
    if category is not None and category > 0:
        add("category", category, {"median_change_pct": round(category, 4)})
    if len(peers) >= 3 and change >= INCREASE_MIN_PCT:
        # Только превышение максимума у сопоставимых продавцов, не любое необъяснённое движение.
        excess = max(0, change - max(0, max(peers)))
        already = change * (10000 - remaining) / 10000
        add("store", already + min(excess, change - already),
            {"peers": len(peers), "peer_max_pct": round(max(peers), 4)})
    rows.extend({"code": code, "share_pct": 0, "evidence": evidence} for code, evidence in signals)
    return sorted(rows, key=lambda r: -r["share_pct"]), remaining / 100


def unknown(offer_id):
    return {"offer_id": offer_id, "status": "unknown", "observed_at": None, "old_price": None, "new_price": None,
            "change_pct": None, "factors": [], "unexplained_pct": 100.0}


def calculate(data):
    offers = data["offers"]
    groups, changes, flags, categories = defaultdict(list), {}, defaultdict(list), defaultdict(list)
    for key, offer in offers.items():
        pid, sid = key.split("|")
        groups[pid].append(key)
        categories[data["product_meta"][pid]["category"]].append((sid, key))
        prices = offer.get("prices", [])
        changes[key] = [pct(a, b) for a, b in zip(prices, prices[1:])]
    for v in data["violations"]:
        stores = v["evidence"].get("stores", []) if v["kind"] == "SYNC_INCREASE" else [v["store_id"]]
        for sid in stores:
            flags[(v["product_id"], sid)].append(v)
    now, cat_cache, rows = parse(data["now"]), {}, {}
    for key, series in changes.items():
        pid, sid = key.split("|")
        best = max(((x, i) for i, x in enumerate(series) if x is not None and x > 0), default=None)
        if not best:
            continue
        change, i = best
        at = now - (len(series) - i - 1) * STEP
        category = data["product_meta"][pid]["category"]
        bucket = (category, sid, i)
        if bucket not in cat_cache:
            cvals = [changes[k][i] for s, k in categories[category] if s != sid and i < len(changes[k]) and changes[k][i] is not None]
            cat_cache[bucket] = median(cvals) if len(cvals) >= 3 else None
        peers = [changes[k][i] for k in groups[pid] if k != key and i < len(changes[k]) and changes[k][i] is not None]
        fee, sync, signals = None, None, []
        hist = sorted(data.get("commission_history", {}).get(sid, []), key=lambda r: r["at"])
        for a, b in zip(hist, hist[1:]):
            if at - STEP < parse(b["at"]) <= at and b["rate"] > a["rate"]:
                fee = {"old_rate": a["rate"], "new_rate": b["rate"], "at": b["at"]}
        for v in flags[pid, sid]:
            kind, ev = v["kind"], v["evidence"]
            if kind == "SYNC_INCREASE" and parse(ev["from"]) <= at <= parse(ev["to"]):
                sync = {"pct_min": ev["pct_min"], "stores": len(ev["stores"]), "from": ev["from"], "to": ev["to"]}
            if kind == "FAKE_DISCOUNT" and ev.get("discount_start_confirmed") and ev.get("discount_started_at"):
                if at < parse(ev["discount_started_at"]) and offers[key]["prices"][i+1] == ev.get("claimed_old_price"):
                    signals.append(("pre_promo", {"promo_at": ev["discount_started_at"], "observed_price": ev["claimed_old_price"]}))
            if kind == "FAKE_SCARCITY" and (now - at).total_seconds() / 3600 <= ev["hours"]:
                signals.append(("scarcity", {"hours": ev["hours"], "stock": ev["stock"]}))
            if kind == "INSTALLMENT_MARKUP" and at == now:
                signals.append(("installment", {"overpay_pct": ev["overpay_pct"], "total": ev["total"]}))
        factors, residual = decompose(change, fee=fee, sync=sync, category=cat_cache[bucket], peers=peers, signals=signals)
        rows[key] = {"offer_id": key, "status": "observed", "observed_at": at.isoformat().replace("+00:00", "Z"),
                     "old_price": offers[key]["prices"][i], "new_price": offers[key]["prices"][i+1],
                     "change_pct": round(change, 4), "factors": factors, "unexplained_pct": residual}
    return rows


def describe(row, client=None):
    text, sources = {}, {}
    positive = [f for f in row["factors"] if f["share_pct"]]
    facts = prompt_facts(row)
    for n, lang in enumerate(LANGS):
        default = UNKNOWN[n]
        if positive:
            top = positive[0]
            default = f"{LABELS[top['code']][n]} ({top['share_pct']:g}%). {CAUTION[n]}"
        elif row["change_pct"] is not None:
            default += " " + CAUTION[n]
        if row["change_pct"] is None:
            text[lang], sources[lang] = default, "template"
        else:
            text[lang], sources[lang], _ = narrative(client, facts, lang, default,
                "Write two short sentences on possible factors and the unexplained share. Explicitly say causation is unproven.")
    return {**row, "text": text, "sources": sources}


def prompt_facts(row):
    return {k: row[k] for k in ("observed_at", "old_price", "new_price", "change_pct", "factors", "unexplained_pct")}
