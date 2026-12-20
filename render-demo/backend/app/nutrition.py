"""Оценка пищевой ценности по массе ингредиентов. Источники в docs/nutrition.md."""
from decimal import Decimal, ROUND_HALF_UP

# На 100 г съедобной части. В комментариях — идентификаторы USDA SR Legacy.
_NUTRIENTS = ("kcal", "protein", "fat", "carbs")
_PER_100_G = {
    "guruch": (360, 6.61, 0.58, 79.34),       # 169760, сухой белый рис
    "mol-goshti": (128, 21.75, 4.48, 0.16),   # 171206, говядина для тушения
    "sabzi": (41, 0.93, 0.24, 9.58),          # 170393
    "piyoz": (40, 1.1, 0.1, 9.34),            # 170000
    "kungaboqar-yogi": (884, 0, 100, 0),      # 171025
    "zira": (375, 17.81, 22.27, 44.24),       # 170923
    "tuz": (0, 0, 0, 0),                      # 173468
    "un": (364, 10.33, 0.98, 76.31),          # 169761, белая пшеничная мука
    "murch": (251, 10.39, 3.26, 63.95),       # 170931, чёрный перец
    "kartoshka": (77, 2.05, 0.09, 17.49),     # 170026, с кожурой
    "pomidor": (18, 0.88, 0.2, 3.89),         # 170457
    "qoy-goshti": (244, 17.07, 18.96, 0),     # 172553, баранья лопатка
    "mosh": (347, 23.86, 1.15, 62.62),        # 174256, сухой маш
    "tovuq-goshti": (120, 22.5, 2.62, 0),     # 171077, грудка без кожи
    "bodring": (15, 0.65, 0.11, 3.63),        # 168409, с кожурой
    "tuxum": (143, 12.56, 9.51, 0.72),        # 171287, сырое яйцо без скорлупы
    "sut": (61, 3.15, 3.27, 4.78),            # 172217, цельное молоко
    "sariyog": (717, 0.85, 81.11, 0.06),      # 173430, несолёное сливочное масло
    "pishloq": (356, 24.94, 27.44, 2.22),     # 171241, гауда
    "shakar": (387, 0, 0, 99.98),             # 169655
    "makaron": (371, 13.04, 1.51, 74.67),     # 168927, сухие макароны
    "qatiq": (54.1, 2.8, 3, 3.6),             # Kamilka 3%
    "tvorog": (118.3, 17, 5, 1.4),            # Kamilka 5%
}
_WEIGHTS = {
    "tuxum": ("pc", Decimal(50)),
    "sut": ("ml", Decimal("1.03")),
    "kungaboqar-yogi": ("ml", Decimal("0.92")),
}


def nutrition(rows, adults: int, children: int, child_percent: int, *, days: int = 1) -> dict:
    """Всё блюдо и одна порция каждой выбранной величины, включая домашние запасы."""
    shares = adults * 100 + children * child_percent
    if shares <= 0:
        raise ValueError("empty_portions")
    totals = dict.fromkeys(_NUTRIENTS, Decimal(0))
    for row in rows:
        key = row["id"]
        unit, grams = _WEIGHTS.get(key, ("g", 1))
        if row["unit"] != unit:
            raise ValueError(f"unexpected_unit:{key}")
        # Для покупки может потребоваться целое яйцо, для теста — только его часть.
        quantity = Decimal(str(row.get("recipe_amount", row["amount"])))
        factor = quantity * grams / 100
        for name, value in zip(_NUTRIENTS, _PER_100_G[key], strict=True):
            totals[name] += Decimal(str(value)) * factor

    def portion(weight):
        # Сначала делим итог с полной точностью, округляем только перед выводом.
        values = {}
        for name, total in totals.items():
            amount = total * weight / (shares * days)
            if name == "kcal":
                values[name] = int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            else:
                values[name] = float(amount.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        return values

    return {
        "total": portion(shares),
        "adult": portion(100) if adults else None,
        "child": portion(child_percent) if children else None,
    }
