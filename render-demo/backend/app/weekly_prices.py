"""Цены одной недельной закупки. Все варианты меню используют один снимок витрин."""
from collections import defaultdict
from math import gcd

from backend.app import retail_compare


def _sizes(prices: dict[int, int]) -> tuple[tuple[int, int], ...]:
    # Если несколько пачек другой фасовки покрывают тот же объём не дороже,
    # замену можно сделать и внутри любого набора. Для чека сохраняем все оферты.
    return tuple((size, price) for size, price in sorted(prices.items())
                 if not any((size + n - 1) // n * p <= price
                            for n, p in prices.items() if n != size))


class _Packs:
    """Минимальная цена для каждого требуемого количества в одной точке."""

    def __init__(self, sizes):
        self.step = gcd(*(size for size, _ in sizes))
        self.options = [(size // self.step, price) for size, price in sizes]
        self.prices = [0]

    def cost(self, amount: int) -> int:
        target = (amount + self.step - 1) // self.step
        if len(self.options) == 1:
            return target * self.options[0][1]
        # Вычитаем из потребности одну пачку, остаток уже посчитан. Допускаем
        # избыток, а таблицу расширяем лишь при росте запрошенного количества.
        prices = self.prices
        for needed in range(len(prices), target + 1):
            best = None
            for size, price in self.options:
                total = price + (prices[needed - size] if needed > size else 0)
                if best is None or total < best:
                    best = total
            prices.append(best)
        return prices[target]


class WeeklyPrices:
    """Кэш на время одного подбора. В stores приходят ключи цен в порядке близости."""

    def __init__(self, stores: list[str], inventory: dict, units: dict[str, str], pantry: list[str]):
        self._pantry = set(pantry)
        self._stock = {}
        self._weighed = {}
        self._packs = defaultdict(list)
        self._cache = {}
        seen = defaultdict(set)
        for sid in dict.fromkeys(stores):
            if sid in ("saxiy", "food-online"):
                continue
            offers = self._stock[sid] = []
            packs = defaultdict(dict)
            for row in inventory.get(sid, ()):
                fid, size, price = row["family"], row["size"], row["price"]
                if units.get(fid) != row["unit"] or size <= 0 or price <= 0:
                    continue
                if row.get("weighed"):
                    if size != 1000 or row["unit"] != "g":
                        continue
                    self._weighed[fid] = min(price, self._weighed.get(fid, price))
                else:
                    packs[fid][size] = min(price, packs[fid].get(size, price))
                offers.append(row)
            for fid, prices in packs.items():
                sizes = _sizes(prices)
                if sizes not in seen[fid]:
                    seen[fid].add(sizes)
                    self._packs[fid].append(_Packs(sizes))

    def cost(self, fid: str, amount: int) -> int | None:
        """Цена позиции в разбивке по магазинам. При отсутствии предложения — None."""
        if not amount or fid in self._pantry:
            return 0
        key = fid, amount
        if key not in self._cache:
            kg = self._weighed.get(fid)
            best = (amount * kg + 999) // 1000 if kg else None
            for packs in self._packs.get(fid, ()):
                total = packs.cost(amount)
                if best is None or total < best:
                    best = total
            self._cache[key] = best
        return self._cache[key]

    def compare(self, rows: list[dict]) -> dict:
        """Для выбранного меню один раз строим детальные чеки и разрешаем ничьи."""
        wanted = [row for row in rows if row["id"] not in self._pantry and row["amount"]]
        result = retail_compare.compare(wanted, list(self._stock), self._stock)
        del result["delivery"]
        return result
