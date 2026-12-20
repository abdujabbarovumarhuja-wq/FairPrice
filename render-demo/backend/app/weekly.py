"""Меню из трёх приёмов пищи на семь дней и единая закупка в Ташкенте."""
from collections import Counter
from functools import lru_cache
from itertools import combinations, product
from math import ceil

import numpy as np
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app import consumer, kitchen, retail
from backend.app.nutrition import nutrition
from backend.app.weekly_prices import WeeklyPrices
from demodata.kitchen import RECIPES
from demodata.weekly_dishes import EXTRA_RECIPES

router = APIRouter(prefix="/consumer/kitchen/tashkent", tags=["kitchen"])
DISHES = {**RECIPES, **EXTRA_RECIPES}
BREAKFAST = ("omelet", "pancakes", "porridge", "syrniki", "milkpasta", "curdbowl", "shakshuka",
             "qatlama", "curdpancake")
# Салаты дополняют основное блюдо. Сами по себе обедом или ужином не считаются.
MAINS = ("osh", "osh+salad", "manti", "manti+salad", "mastava+chicken", "shorva+salad",
         "mosh", "mosh+salad", "mosh+chicken", "pasta", "pasta+salad", "pasta+chicken",
         "potato", "potato+chicken", "ricechicken", "ricechicken+salad", "mashsoup", "mashsoup+salad",
         "khanum", "dimlama", "mungcutlet", "chickenwrap", "chuchvara", "ugra",
         "somsa", "eggrice", "potatochicken", "curddumpling", "potatosoup")
FIDS = tuple(dict.fromkeys(fid for *_, items in DISHES.values() for fid in items))
NUTRIENTS = ("kcal", "protein", "fat", "carbs")
_RICE = {"osh", "mosh", "ricechicken", "eggrice"}
_SIMILAR = (
    _RICE,
    {"mastava", "shorva", "mashsoup", "ugra", "chuchvara", "potatosoup"},
    {"mosh", "mashsoup", "mungcutlet"},
    {"manti", "khanum", "chuchvara", "curddumpling", "somsa"},
    {"dimlama", "potato", "khanum", "potatochicken", "potatosoup"},
    {"chickenwrap", "somsa", "ricechicken", "potatochicken", "dimlama", "ugra"},
)


class DailyTargets(BaseModel):
    # Начальные числа — редактируемый пример для одной стандартной порции.
    model_config = ConfigDict(extra="forbid", strict=True)
    kcal: int = Field(default=2000, ge=1, le=9999)
    protein: int = Field(default=90, ge=1, le=999)
    fat: int = Field(default=70, ge=1, le=999)
    carbs: int = Field(default=250, ge=1, le=999)


class WeekRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    budget: int = Field(ge=1, le=9_999_999_999)
    adults: int = Field(ge=0, le=12)
    children: int = Field(ge=0, le=12)
    child_percent: int = Field(default=50, ge=25, le=100, multiple_of=25)
    stores: list[str] = Field(max_length=1000)
    include_chains: bool = True
    include_partial: bool = False
    include_store_totals: bool = False
    targets: DailyTargets = Field(default_factory=DailyTargets)
    pantry: list[str] = Field(default_factory=list, max_length=len(FIDS))
    variant: int = Field(default=0, ge=0, le=1_000_000)
    schedule: list[list[str]] | None = Field(None, min_length=7, max_length=7)

    @model_validator(mode="after")
    def known_values(self):
        if not 1 <= self.adults + self.children <= 12:
            raise ValueError("invalid_party_size")
        if not set(self.stores) <= retail.STORE_BY_ID.keys():
            raise ValueError("unknown_store")
        if not set(self.pantry).issubset(FIDS):
            raise ValueError("unknown_ingredient")
        if self.schedule and any(len(d) != 3 or d[0] not in BREAKFAST or d[1] not in MAINS
                                 or d[2] not in MAINS for d in self.schedule):
            raise ValueError("invalid_week")
        return self

    @property
    def portions(self):
        return self.adults + self.children * self.child_percent / 100


@lru_cache(maxsize=1)
def _meta():
    ix = consumer._ix()
    fields = {}
    for fid in FIDS:
        f = consumer._family_base(fid)
        _, unit = kitchen._pack(ix["products"][ix["families"][fid][0]][2])
        fields[fid] = dict(id=fid, name=f["name"], image=f["image"], unit=unit)
    return fields


def _sum(meals):
    amounts = Counter()
    for meal in meals:
        for dish in meal.split("+"):
            amounts.update(DISHES[dish][-1])
    return amounts


def _rows(amounts, portions, pantry):
    return [dict(_meta()[fid], recipe_amount=n * portions, amount=ceil(n * portions), pantry=fid in pantry)
            for fid, n in amounts.items()]


@lru_cache(maxsize=1)
def _meal_data():
    ingredients, values = {}, {}
    for code in BREAKFAST + MAINS:
        amounts = _sum([code])
        ingredients[code] = [amounts[fid] for fid in FIDS]
        adult = nutrition(_rows(amounts, 1, []), 1, 0, 50)["total"]
        values[code] = [adult[k] for k in NUTRIENTS]
    return ingredients, values


def _totals(amounts, portions, prices):
    """Каждую уникальную недельную потребность оцениваем только один раз."""
    totals = np.zeros(len(amounts), dtype=np.int64)
    for fid, column in zip(FIDS, amounts.T):
        sizes, indices = np.unique(np.ceil(column * portions).astype(int), return_inverse=True)
        costs = np.array([prices.cost(fid, int(n)) for n in sizes], dtype=np.int64)
        totals += costs[indices]
    return totals


def _varied(candidates, ids, rng):
    """Сначала пробуем новые блюда, затем те, что ели реже и не вчера."""
    n = 240
    rows = np.arange(n)
    freq = np.zeros((n, len(DISHES)), dtype=np.int16)
    last = freq.copy()
    result = []
    for _ in range(7):
        draw = rng.choice(candidates, size=(n, 30))
        penalty = (freq ** 2 + last * 3)[rows[:, None, None], ids[draw]].sum(axis=2)
        selected = draw[rows, penalty.argmin(axis=1)]
        last.fill(0)
        np.add.at(last, (rows[:, None], ids[selected]), 1)
        freq += last
        result.append(selected)
    return np.stack(result, axis=1)


def _similarity(day):
    """Два супа или несколько блюд на одной основе в один день нежелательны."""
    morning, lunch, dinner = (m.split("+")[0] for m in day)
    bases = {lunch, dinner}
    if lunch == dinner:
        return 1.0
    similar = (any(bases <= group for group in _SIMILAR)
               or morning == "milkpasta" and not bases.isdisjoint({"pasta", "ugra"})
               or morning == "porridge" and not bases.isdisjoint(_RICE)
               or morning in {"syrniki", "curdpancake", "curdbowl"} and "curddumpling" in bases)
    return .13 if similar else 0.0


def _pantry_suggestion(prices):
    """Какой один запас расширит скудный выбор? Салат не считается новым блюдом."""
    available = {fid for fid in FIDS if prices.cost(fid, 1) is not None}
    if not any(DISHES[code][-1].keys() <= available for code in BREAKFAST):
        return None
    covered = 0
    options = {}
    for code in MAINS:
        if "+" in code:
            continue
        missing = DISHES[code][-1].keys() - available
        if not missing:
            covered += 1
        elif len(missing) == 1:
            options.setdefault(next(iter(missing)), []).append(code)
    if covered >= 3 or not options:
        return None
    fid = max(options, key=lambda key: len(options[key]))
    if len(options[fid]) >= 2:
        return dict(id=fid, name=_meta()[fid]["name"], recipes=options[fid])
    return None


def _rotations(body, prices):
    ingredients, _ = _meal_data()
    available = {fid for fid in FIDS if prices.cost(fid, 1) is not None}
    def covered(meal):
        return all(not n or fid in available for fid, n in zip(FIDS, ingredients[meal]))

    breakfast = [key for key in BREAKFAST if covered(key)]
    mains = [key for key in MAINS if covered(key)]
    priced = bool(breakfast and mains)
    # Если полная покупка невозможна, всё же показываем меню и перечисляем пробелы.
    if not priced:
        breakfast, mains = BREAKFAST, MAINS

    base = lambda code: code.split("+")[0]
    different = len({base(key) for key in mains}) > 1
    pairs = [(a,b) for a,b in product(mains, repeat=2) if not different or
             (base(a) != base(b) and not set(a.split("+")).intersection(b.split("+")))]
    if not pairs:
        pairs = [(a,b) for a,b in product(mains, repeat=2) if base(a) != base(b)]
    schedule, cost = _rank_weeks(body, prices, breakfast, pairs, priced)
    # Повтор обеда на ужин допустим, если с разными блюдами не хватает денег.
    if different and cost > body.budget:
        alternate, cheaper = _rank_weeks(body, prices, breakfast, pairs + [(m, m) for m in mains], priced)
        if cheaper < cost:
            return alternate
    return schedule


def _rank_weeks(body, prices, breakfast, pairs, priced):
    ingredients, values = _meal_data()
    days = [(morning, a, b) for morning in breakfast for a,b in pairs]
    macros = np.array([[values[x] for x in day] for day in days]).sum(axis=1)
    amounts = np.array([[ingredients[x] for x in day] for day in days]).sum(axis=1)
    target = np.array([getattr(body.targets, k) for k in NUTRIENTS])
    # Нормализация по ориентиру предотвращает доминирование чисел в ккал над граммами.
    weights = np.array([3.0, 1.0, 1.0, 1.0])
    daily_loss = ((macros / target - 1) ** 2 * weights).sum(axis=1)
    rng = np.random.default_rng(body.variant)
    cheap = _totals(amounts * 7, body.portions, prices) if priced else np.zeros(len(days))
    scale = max(1, np.mean(cheap))
    # Пробуем разные уровни экономии. При отборе оценивается корзина за всю неделю,
    # включая подбор целых пачек, а не сумма семи независимых дневных чеков.
    # Одна и та же паста с салатом и без него считается одним основным блюдом.
    codes = {key: i for i, key in enumerate(DISHES)}
    ids = np.array([[codes[x.split("+")[0]] for x in day] for day in days])
    counts = np.zeros((len(days), len(DISHES)), dtype=np.int16)
    np.add.at(counts, (np.arange(len(days))[:, None], ids), 1)
    similarity = np.array([_similarity(day) for day in days])
    batches = []
    for pressure, width in [(0, .08), (.12, .12), (.4, .22), (1.0, .15), (3.0, .08), (10, .05)]:
        rank = np.argsort(daily_loss + similarity * .25 + pressure * cheap / scale)
        candidates = rank[:max(8, int(width * len(rank)))]
        batches.append(rng.choice(candidates, size=(400, 7)))
        batches.append(_varied(candidates, ids, rng))
    # Отдельно перебираем короткие ротации из недорогих дней с общими продуктами.
    order = np.argsort(cheap + daily_loss * scale * .2)[:48]
    alternating = [[a,b,a,b,a,b,a] for a,b in product(order, repeat=2) if a != b and
                   (len(breakfast) == 1 or days[a][0] != days[b][0])]
    if alternating:
        batches.append(np.asarray(alternating))
    if priced:
        # Не пропускаем доступный вариант при очень узком ассортименте или бюджете.
        # Повтор одного дня получает тот же штраф за однообразие, что и остальные.
        batches.append(np.repeat(np.arange(len(days))[:, None], 7, axis=1))

    def choose(options):
        used = counts[options]
        uses = used.sum(axis=1)
        adjacent = (used[:, :-1] * used[:, 1:]).sum(axis=(1, 2))
        avg = macros[options].mean(axis=1)
        score = 4 * (daily_loss[options].mean(axis=1) + ((avg / target - 1) ** 2 * weights).sum(axis=1))
        # Сильный штраф с третьего повтора, дополнительный за одинаковые блюда
        # в соседние дни. Число разных блюд важнее небольшой разницы в цене.
        score += .32 * (np.maximum(uses - 2, 0) ** 2).sum(axis=1)
        score += .18 * adjacent + similarity[options].sum(axis=1) - .085 * (uses > 0).sum(axis=1)
        if not priced:
            return options[score.argmin()], 0
        totals = _totals(amounts[options].sum(axis=1), body.portions, prices)
        # Сначала выбираем полные чеки в пределах лимита на всю семью.
        excess = np.maximum(totals - body.budget, 0)
        best = np.lexsort((score + totals / scale * .075, excess))[0]
        return options[best], int(totals[best])

    best, cost = choose(np.concatenate(batches))
    # Узкий бюджет часто оставляет из случайных вариантов только короткие
    # ротации. Перебираем точечные замены и каждый раз пересчитываем целые
    # упаковки за неделю. Текущий вариант можно оставить без изменений.
    labels = {key: i for i, key in enumerate(BREAKFAST + MAINS)}
    day_codes = np.array([[labels[key] for key in day] for day in days], dtype=np.int16)
    for _ in range(10):
        slots, swaps = np.where((day_codes[best, None] != day_codes).sum(axis=2) == 1)
        options = np.tile(best, (len(slots) + 1, 1))
        options[np.arange(len(slots)) + 1, slots] = swaps
        improved, cost = choose(options)
        if np.array_equal(best, improved):
            break
        best = improved
    return [list(days[ix]) for ix in best], cost


def _best_pair(quotes):
    """Промежуточный вариант между одной точкой и поездкой за каждой минимальной ценой."""
    mixed = quotes["mixed"]
    if not mixed or len({r["store"] for r in mixed["lines"]}) <= 2:
        return None
    required = {line["family"] for line in mixed["lines"]}
    groups = [{item["family"]: item for item in b["lines"]} for b in quotes["branches"] if b["lines"]]
    limit = quotes["singles"][0]["total"] if quotes["singles"] else float("inf")
    best = None
    for left, right in combinations(groups, 2):
        if left.keys() | right.keys() != required:
            continue
        lines = [min((g[fid] for g in (left, right) if fid in g), key=lambda r: r["line_total"])
                 for fid in dict.fromkeys([*left, *right])]
        total = sum(line["line_total"] for line in lines)
        if total < limit:
            best = dict(lines=lines, total=total)
            limit = total
    return best


@router.post("/week")
def week(body: WeekRequest):
    now = retail.AS_OF
    stores = kitchen.pickup_ids(body.stores, body.include_chains)
    prices = WeeklyPrices(stores, retail.inventory(now), {k:v["unit"] for k,v in _meta().items()}, body.pantry)
    schedule = body.schedule or _rotations(body, prices)
    rows = _rows(_sum(meal for day in schedule for meal in day), body.portions, body.pantry)
    quotes = prices.compare(rows)
    if body.include_store_totals:
        # Сводка по тем же предложениям, что и полный чек. Скидки не переносим между филиалами.
        quotes["store_totals"] = [
            dict(store=b["store"], found=len(b["lines"]), total=b["total"],
                 subtotal=sum(line["line_total"] for line in b["lines"]) if b["lines"] else None)
            for b in quotes["branches"]
        ]
    if body.include_partial:
        # Неполный чек из того же снимка цен. Полный итог и остаток не подменяем.
        missing = set(quotes["missing"])
        priced = [r for r in rows if not r["pantry"] and r["id"] not in missing]
        quotes["partial"] = prices.compare(priced)["mixed"] if missing and priced else None
        quotes["pantry_suggestion"] = _pantry_suggestion(prices)
    quotes["pair"] = _best_pair(quotes)
    ttl = kitchen.valid_for(quotes.pop("branches"), now)
    total = None if quotes["missing"] else (quotes["mixed"] or {}).get("total", 0)

    def facts(items, days=1):
        return nutrition(items, body.adults, body.children, body.child_percent, days=days)

    recipes = {}
    for key, (uz, ru, en, _, items) in DISHES.items():
        part = _rows(items, body.portions, body.pantry)
        recipes[key] = dict(name=dict(uz=uz, ru=ru, en=en), ingredients=part, nutrition=facts(part))
    return dict(source="tashkent", archive_as_of=retail.AS_OF, schedule=schedule, recipes=recipes, breakfast=BREAKFAST, mains=MAINS,
                daily=[facts(_rows(_sum(day), body.portions, body.pantry)) for day in schedule],
                nutrition=facts(rows), average=facts(rows, days=7), targets=body.targets,
                family=dict(adults=body.adults, children=body.children, child_percent=body.child_percent,
                            portions=body.portions),
                ingredients=rows, budget=body.budget, total=total, valid_for=ttl, refreshing=retail.refreshing,
                balance=body.budget - total if total is not None else None, **quotes)
