"""Сравнение чеков самовывоза по рецепту на базе текущих предложений."""
from datetime import datetime
from math import ceil

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from backend.app import consumer, network_prices, retail
from backend.app.nutrition import nutrition
from backend.app.retail_compare import compare
from demodata import i18n
from demodata.kitchen import LOCATIONS, PICKUP, RECIPES

router = APIRouter(prefix="/consumer/kitchen", tags=["kitchen"])


class Request(BaseModel):
    recipe: str = Field(max_length=32)
    servings: int | None = Field(default=None, ge=1, le=12, strict=True)
    adults: int | None = Field(default=None, ge=0, le=12, strict=True)
    children: int | None = Field(default=None, ge=0, le=12, strict=True)
    child_percent: int = Field(default=50, ge=25, le=100, multiple_of=25, strict=True)
    stores: list[str] = Field(max_length=15)
    pantry: list[str] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def validate_people(self):
        # Старые клиенты передают только servings. Семейный расчёт задают отдельно.
        if self.servings is not None:
            if self.adults is not None or self.children is not None:
                raise ValueError("ambiguous_servings")
        elif not 1 <= (self.adults or 0) + (self.children or 0) <= 12:
            raise ValueError("invalid_party_size")
        return self

    @property
    def adult_count(self):
        return self.servings or self.adults or 0

    @property
    def portions(self):
        return self.adult_count + (self.children or 0) * self.child_percent / 100


@router.get("")
def menu():
    return {
        "source": "demo",
        "locations": [dict(id=k, label=name, lat=lat, lon=lon) for k, name, lat, lon in LOCATIONS],
        "stores": [{**consumer._store(s), "lat": lat, "lon": lon} for s, (lat, lon) in PICKUP.items()],
        "recipes": _recipes(),
    }


def _recipes():
    return [dict(id=k, name=dict(uz=uz, ru=ru, en=en), aliases=aliases)
            for k, (uz, ru, en, aliases, _) in RECIPES.items()]


def _pack(label):
    amount, unit = label.split()
    scale, base = {"kg": (1000, "g"), "g": (1, "g"), "l": (1000, "ml"),
                   "ml": (1, "ml"), "dona": (1, "pc")}[unit]
    return round(float(amount.replace(",", ".")) * scale), base


def _options(ix, fid, amount, stores):
    # Сравниваем стоимость целых упаковок, в чеке одна фасовка на ингредиент.
    choices = {}
    for pid in ix["families"][fid]:
        label = ix["products"][pid][2]
        size, _ = _pack(label)
        qty = ceil(amount / size)
        for sid in ix["by_product"][pid]:
            if sid not in stores:
                continue
            price = consumer._current(pid, sid)
            key = (price * qty, qty * size, pid)
            if sid not in choices or key < choices[sid][0]:
                choices[sid] = key, dict(family=fid, product_id=pid, store=sid, qty=qty, price=price,
                                         pack=i18n.pack_i18n(label), line_total=price * qty,
                                         verdict=consumer._verdict(pid, sid))
    return {sid: line for sid, (_, line) in choices.items()}


def _receipt(lines):
    return {"total": sum(line["line_total"] for line in lines), "lines": lines}


def _ingredients(body, shop_ids):
    if body.recipe not in RECIPES or not set(body.stores) <= shop_ids:
        raise HTTPException(422, "unknown_recipe_or_store")
    ingredients = RECIPES[body.recipe][-1]
    if not set(body.pantry) <= ingredients.keys():
        raise HTTPException(422, "unknown_ingredient")
    ix = consumer._ix()
    rows = []
    for fid, portion in ingredients.items():
        family = consumer._family_base(fid)
        _, unit = _pack(ix["products"][ix["families"][fid][0]][2])
        # Для рецепта и БЖУ важна точная доля, для покупки — целые яйца, граммы и мл.
        required = portion * body.portions
        amount = ceil(required)
        rows.append(dict(id=fid, name=family["name"], image=family["image"], amount=amount,
                         recipe_amount=required, unit=unit, pantry=fid in body.pantry))
    return rows


def _meal(body: Request, rows):
    adults, children = body.adult_count, body.children or 0
    return dict(ingredients=rows,
                family=dict(adults=adults, children=children, child_percent=body.child_percent,
                            portions=body.portions),
                nutrition=nutrition(rows, adults, children, body.child_percent))


@router.post("/plan")
def plan(body: Request):
    rows = _ingredients(body, PICKUP.keys())
    ix = consumer._ix()
    wanted = {row["id"]: _options(ix, row["id"], row["amount"], body.stores)
              for row in rows if not row["pantry"]}
    missing = [fid for fid, offers in wanted.items() if not offers]
    singles, mixed = [], None
    if wanted and not missing:
        for sid in sorted(set(body.stores)):
            if all(sid in offers for offers in wanted.values()):
                singles.append(_receipt([offers[sid] for offers in wanted.values()]))
        singles.sort(key=lambda x: x["total"])
        mixed = _receipt([min(offers.values(), key=lambda x: (x["line_total"], x["store"]))
                          for offers in wanted.values()])
        if singles and mixed["total"] == singles[0]["total"]:
            mixed = singles[0]
    return dict(source="demo", **_meal(body, rows), missing=missing, singles=singles, mixed=mixed)


class TashkentRequest(Request):
    stores: list[str] = Field(max_length=1000)
    include_chains: bool = Field(default=True, strict=True)


@router.get("/tashkent")
def tashkent_menu():
    return dict(source="tashkent", archive_as_of=retail.AS_OF, recipes=_recipes(), stores=retail.STORES,
                locations=[dict(id=k, label=name, lat=lat, lon=lon)
                           for k, name, lat, lon in LOCATIONS[:4]])


def pickup_ids(store_ids, include_chains):
    # В каталоге сети нет остатков по адресам. Считаем такое предложение
    # один раз на сеть. Ближайший адрес служит только ориентиром для маршрута.
    stores = []
    for sid in store_ids:
        point = retail.STORE_BY_ID[sid]
        if point["scope"] == "branch":
            stores.append(sid)
        elif include_chains:
            stores.append(point["chain"])
    return list(dict.fromkeys(stores))


def valid_for(quotes, now):
    # В открытой вкладке снимаем расчёт до истечения срока самой старой цены.
    parts = [part for branch in quotes for line in branch["lines"]
             for part in line.get("components", [line])]
    deadline = min((datetime.fromisoformat(p["observed_at"]).timestamp() + retail.MAX_AGE
                    for p in parts), default=now + retail.MAX_AGE)
    for part in parts:
        if part.get("scope") == "chain":
            deadline = min(deadline, network_prices.expires_at(part["valid_until"]))
    return max(0, int(deadline - now))


@router.post("/tashkent/plan")
def tashkent_plan(body: TashkentRequest):
    rows = _ingredients(body, retail.STORE_BY_ID.keys())
    now = retail.AS_OF
    prices = retail.inventory(now)
    stores = pickup_ids(body.stores, body.include_chains)
    result = compare(rows, stores, prices)
    alternatives = []
    if len(stores) == 1 and stores[0] in retail.CHAINS and result["missing"]:
        known = {row["family"] for row in prices.get(stores[0], [])}
        for recipe, (_, _, _, _, items) in RECIPES.items():
            found = len(known.intersection(items))
            if recipe != body.recipe and found:
                alternatives.append(dict(recipe=recipe, found=found, needed=len(items)))
        alternatives.sort(key=lambda item: (-item["found"] / item["needed"], -item["found"]))
    # Условия онлайн-заказов не влияют на ранжирование доступных физически точек.
    delivery = result["delivery"]
    fees = {part.get("shipping") for line in delivery["lines"] for part in line.get("components", [line])}
    delivery.update(minimum=30000, shipping=fees.pop() if len(fees) == 1 else None,
                    url="https://saxiygo.uz/offer")
    point = retail.ONLINE
    order = compare(rows, [point["id"]], prices)["branches"][0]
    order.update(name=point["name"], address=point["address"], url=point["url"])
    return dict(source="tashkent", archive_as_of=retail.AS_OF, **_meal(body, rows), refreshing=retail.refreshing, order=order,
                reference=network_prices.reference(rows, now), alternatives=alternatives[:3],
                valid_for=valid_for([*result["branches"], order, delivery], now), **result)
