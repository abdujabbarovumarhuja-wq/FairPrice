"""Расчёт чека по уже проверенным предложениям. Порядок точек — от ближайшей."""

from __future__ import annotations

from collections import Counter
from math import gcd


def _pack_mix(sid: str, amount: int, packs: dict[int, dict], limit: int) -> dict | None:
    """Вернуть набор разных фасовок, только если он дешевле одной фасовки или развеса."""
    if len(packs) < 2:
        return None
    # Для каждого набранного количества храним цену, число пачек и размер последней.
    # Объёмы кратны НОД фасовок. Достаточный объём больше не наращиваем.
    plans = {0: (0, 0, 0)}
    for volume in range(0, amount, gcd(*packs)):
        if volume not in plans:
            continue
        cost, count, _ = plans[volume]
        for size, offer in packs.items():
            total = cost + offer["price"]
            if total >= limit:
                continue
            target = volume + size
            if target not in plans or (total, count + 1) < plans[target][:2]:
                plans[target] = (total, count + 1, size)
    winner = min(((cost, volume, count) for volume, (cost, count, _) in plans.items()
                  if volume >= amount), default=None)
    if winner is None:
        return None

    total, volume, qty = winner
    counts = Counter()
    while volume:
        size = plans[volume][2]
        counts[size] += 1
        volume -= size
    components = [
        dict(packs[size], store=sid, amount=size * count, qty=count, line_total=packs[size]["price"] * count)
        for size, count in sorted(counts.items(), reverse=True)
    ]
    return dict(components[0], amount=amount, qty=qty, line_total=total, components=components)


def _best_line(sid: str, amount: int, offers: list[dict]) -> dict | None:
    best_key, best_line = None, None
    packs = {}
    for offer in offers:
        size, price = offer["size"], offer["price"]
        if size <= 0 or price <= 0:
            continue
        if offer.get("weighed"):
            # Только явно обозначенная цена за килограмм. Округляем вверх до сума.
            if size != 1000 or offer["unit"] != "g":
                continue
            qty, purchased = 1, amount
            total = (price * amount + 999) // 1000
        else:
            qty = (amount + size - 1) // size
            purchased, total = size * qty, price * qty
            # Большая пачка сама закрывает потребность, в смеси она не нужна.
            if size < amount and (size not in packs or price < packs[size]["price"]):
                packs[size] = offer
        # Сначала стоимость покупки, при равенстве — меньше остатков и упаковок.
        key = (total, purchased, qty)
        if best_key is None or key < best_key:
            best_line = dict(offer, store=sid, qty=qty, amount=amount, line_total=total)
            best_key = key
    if best_line is None:
        return None
    return _pack_mix(sid, amount, packs, best_line["line_total"]) or best_line


def _branch(sid: str, wanted: dict, offers: list[dict]) -> dict:
    groups = {fid: [] for fid in wanted}
    for offer in offers:
        fid = offer["family"]
        if fid in wanted and offer["unit"] == wanted[fid]["unit"]:
            groups[fid].append(offer)
    lines, missing = [], []
    for fid, row in wanted.items():
        line = _best_line(sid, row["amount"], groups[fid])
        if line:
            lines.append(line)
        else:
            missing.append(fid)
    total = sum(line["line_total"] for line in lines) if lines and not missing else None
    return dict(store=sid, lines=lines, missing=missing, total=total)


def _mixed(wanted: dict, by_family: dict) -> dict:
    # Минимум чека — сумма минимумов каждой позиции. При равенстве цен
    # выбираем наименьший набор точек, затем ближайшие по порядку запроса.
    coverage: dict[int, set[str]] = {}
    for fid, options in by_family.items():
        minimum = min(line["line_total"] for line in options.values())
        for rank, line in options.items():
            if line["line_total"] == minimum:
                coverage.setdefault(rank, set()).add(fid)

    # Число состояний ограничено подмножествами ингредиентов, а не магазинов.
    plans: dict[frozenset, tuple] = {frozenset(): ()}
    for rank in sorted(coverage):
        for covered, chosen in list(plans.items()):
            combined = covered | coverage[rank]
            candidate = (*chosen, rank)
            old = plans.get(combined)
            if old is None or (len(candidate), candidate) < (len(old), old):
                plans[combined] = candidate
    stops = plans[frozenset(wanted)]
    lines = [next(by_family[fid][rank] for rank in stops if fid in coverage[rank])
             for fid in wanted]
    return dict(total=sum(line["line_total"] for line in lines), lines=lines)


def compare(ingredients: list[dict], stores: list[str], inventory: dict[str, list[dict]]) -> dict:
    """Сравнить самовывоз по выбранным адресам, доставку посчитать отдельно."""
    wanted = {row["id"]: row for row in ingredients if not row["pantry"]}
    branches = [_branch(sid, wanted, inventory.get(sid, []))
                for sid in dict.fromkeys(stores) if sid != "saxiy"]
    delivery = _branch("saxiy", wanted, inventory.get("saxiy", []))
    by_family = {fid: {} for fid in wanted}
    singles = []
    for rank, branch in enumerate(branches):
        for line in branch["lines"]:
            by_family[line["family"]][rank] = line
        if branch["total"] is not None:
            singles.append(dict(total=branch["total"], lines=branch["lines"]))
    singles.sort(key=lambda receipt: receipt["total"])
    missing = [fid for fid, options in by_family.items() if not options]
    mixed = _mixed(wanted, by_family) if wanted and not missing else None
    return dict(singles=singles, mixed=mixed, missing=missing, branches=branches, delivery=delivery)
