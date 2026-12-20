"""Учебные рецепты на порцию и условные точки самовывоза, не адреса магазинов."""
LOCATIONS = [
    ("center", "Toshkent · Markaz", 41.311, 69.279),
    ("chorsu", "Toshkent · Chorsu", 41.326, 69.236),
    ("yunos", "Toshkent · Yunusobod", 41.366, 69.289),
    ("chil", "Toshkent · Chilonzor", 41.278, 69.204),
    ("sam", "Samarqand", 39.655, 66.975),
    ("and", "Andijon", 40.782, 72.345),
    ("bux", "Buxoro", 39.768, 64.425),
]
PICKUP = {"s01": (41.307, 69.271), "s02": (41.350, 69.294), "s09": (41.322, 69.230),
          "s03": (39.665, 66.969), "s10": (39.642, 66.958), "s04": (40.793, 72.355),
          "s11": (40.775, 72.328), "s12": (39.762, 64.439)}

# Масса в граммах, объём в миллилитрах, яйца поштучно.
RECIPES = {
    "osh": ("Osh", "Плов", "Plov", ["palov", "палов", "pilaf", "pilau"],
            {"guruch": 100, "mol-goshti": 100, "sabzi": 100, "piyoz": 40, "kungaboqar-yogi": 30, "zira": 2, "tuz": 2}),
    "manti": ("Manti", "Манты", "Manti", ["manty", "манти", "dumplings"],
              {"un": 100, "mol-goshti": 100, "piyoz": 100, "murch": 1, "tuz": 2}),
    "mastava": ("Mastava", "Мастава", "Mastava", ["rice soup", "рисовый суп"],
                {"guruch": 35, "mol-goshti": 70, "kartoshka": 80, "sabzi": 40, "piyoz": 30, "pomidor": 60,
                 "kungaboqar-yogi": 10, "tuz": 2}),
    "shorva": ("Sho‘rva", "Шурпа", "Shurpa", ["шурва", "soup", "суп"],
               {"qoy-goshti": 140, "kartoshka": 120, "sabzi": 60, "piyoz": 50, "pomidor": 50, "tuz": 2}),
    "mosh": ("Moshkichiri", "Машкичири", "Mung bean pilaf", ["машкичири"],
             {"mosh": 60, "guruch": 50, "sabzi": 60, "piyoz": 50, "kungaboqar-yogi": 20, "tuz": 2}),
    "salad": ("Achchiq-chuchuk", "Ачичук", "Tomato salad", ["achichuk", "salat", "салат", "ачучук"],
              {"pomidor": 150, "piyoz": 30, "murch": 1, "tuz": 1}),
    "chicken": ("Tovuqli salat", "Салат с курицей", "Chicken salad", ["tovuq", "курица"],
               {"tovuq-goshti": 120, "pomidor": 60, "bodring": 60, "qatiq": 40}),
    "omelet": ("Omlet", "Омлет", "Omelette", ["omelet"],
               {"tuxum": 2, "sut": 50, "sariyog": 10, "pishloq": 30}),
    "pancakes": ("Quymoq", "Блины", "Pancakes", ["блинчики", "blini", "crepes"],
                 {"un": 80, "sut": 150, "tuxum": 1, "shakar": 10, "kungaboqar-yogi": 10}),
    "pasta": ("Pishloqli makaron", "Макароны с сыром", "Cheese pasta", ["pasta", "паста"],
              {"makaron": 100, "pishloq": 40, "sariyog": 10}),
    "porridge": ("Shirguruch", "Рисовая каша", "Rice pudding", ["каша", "porridge"],
                 {"guruch": 60, "sut": 220, "shakar": 10, "sariyog": 10}),
    "syrniki": ("Tvorogli kulcha", "Сырники", "Syrniki", ["sirniki"],
                {"tvorog": 150, "tuxum": 0.5, "un": 30, "shakar": 15, "kungaboqar-yogi": 10}),
}
