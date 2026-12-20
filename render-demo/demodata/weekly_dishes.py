"""Дополнительные блюда недельного меню. Количество на одну стандартную порцию."""

# Как в demodata.kitchen.RECIPES, масло из семян и молоко указаны в мл,
# яйца в штуках, остальные ингредиенты в граммах до приготовления.
EXTRA_RECIPES = {
    "ricechicken": (
        "Tovuq va sabzili guruch", "Рис с курицей и морковью", "Chicken and carrot rice",
        ["tovuqli guruch", "рис с курицей", "chicken rice"],
        {"guruch": 90, "tovuq-goshti": 120, "sabzi": 70, "piyoz": 40,
         "kungaboqar-yogi": 12, "zira": 1, "tuz": 1},
    ),
    "mashsoup": (
        "Go‘shtsiz moshxo‘rda", "Машхурда без мяса", "Moshxo‘rda",
        ["moshxo‘rda", "машхурда", "mung bean soup"],
        {"mosh": 60, "guruch": 40, "sabzi": 60, "piyoz": 40, "pomidor": 80,
         "kungaboqar-yogi": 12, "zira": 1, "tuz": 1, "qatiq": 60},
    ),
    "potato": (
        "Tuxumli qovurma kartoshka", "Картофель с яйцами на сковороде", "Skillet potatoes with eggs",
        ["tuxumli kartoshka", "картошка с яйцом", "potatoes and eggs"],
        {"kartoshka": 300, "tuxum": 2, "pomidor": 100, "piyoz": 50, "kungaboqar-yogi": 15, "tuz": 1},
    ),
    "milkpasta": (
        "Sutli makaron", "Молочная лапша", "Milk noodles",
        ["sutli ugra", "молочный суп", "milk pasta"],
        {"makaron": 75, "sut": 250, "sariyog": 5, "shakar": 7},
    ),
    "curdbowl": (
        "Tvorog va qatiqli yupqa non", "Лепёшка с творогом и катыком", "Curd and yogurt with flatbread",
        ["tvorogli non", "лепёшка с творогом", "curd flatbread"],
        {"tvorog": 120, "qatiq": 70, "bodring": 80, "un": 80, "tuz": 1},
    ),
    "shakshuka": (
        "Yupqa non bilan shakshuka", "Шакшука с лепёшкой", "Shakshuka with flatbread",
        ["shakshuka", "шакшука"],
        {"tuxum": 2, "pomidor": 200, "piyoz": 50, "kungaboqar-yogi": 10, "zira": 1, "un": 70, "tuz": 1},
    ),
    "khanum": (
        "Kartoshkali xonim", "Ханум с картофелем и луком", "Steamed potato and onion roll",
        ["xonim", "ханум", "khanum"],
        {"un": 90, "kartoshka": 180, "piyoz": 65, "kungaboqar-yogi": 15, "qatiq": 80, "tuz": 1},
    ),
    "dimlama": (
        "Tovuqli dimlama", "Димлама с курицей", "Chicken and vegetable dimlama",
        ["dimlama", "димляма", "chicken stew"],
        {"tovuq-goshti": 160, "kartoshka": 300, "sabzi": 80, "pomidor": 100,
         "piyoz": 70, "kungaboqar-yogi": 17, "tuz": 1},
    ),
    "mungcutlet": (
        "Yupqa non bilan mosh kotletlari", "Котлеты из маша с лепёшкой", "Mung bean patties with flatbread",
        ["moshli kotlet", "машевые котлеты", "mung patties"],
        {"mosh": 80, "un": 65, "sabzi": 50, "piyoz": 35, "bodring": 60,
         "qatiq": 60, "kungaboqar-yogi": 12, "tuz": 1},
    ),
    "chickenwrap": (
        "Tovuq va sabzavotli lavash", "Домашний лаваш с курицей", "Chicken and vegetable wrap",
        ["tovuqli lavash", "лаваш с курицей", "chicken wrap"],
        {"un": 90, "tovuq-goshti": 140, "pomidor": 90, "bodring": 65, "piyoz": 35,
         "qatiq": 60, "kungaboqar-yogi": 11, "tuz": 1},
    ),
    "chuchvara": (
        "Chuchvara sho‘rva", "Чучвара в бульоне", "Beef dumplings in broth",
        ["chuchvara", "чучвара", "beef dumplings"],
        {"un": 95, "mol-goshti": 100, "piyoz": 60, "sabzi": 40, "pomidor": 80,
         "kungaboqar-yogi": 10, "tuz": 1},
    ),
    "ugra": (
        "Tovuqli ugra osh", "Куриный суп с домашней лапшой", "Chicken soup with handmade noodles",
        ["ugra", "угра", "chicken noodle soup"],
        {"un": 85, "tovuq-goshti": 100, "kartoshka": 80, "sabzi": 50, "piyoz": 40,
         "pomidor": 60, "kungaboqar-yogi": 14, "tuz": 1},
    ),
    "qatlama": (
        "Qatiq bilan qatlama", "Слоёная катлама с катыком", "Layered flatbread with yogurt",
        ["qatlama", "катлама", "layered flatbread"],
        {"un": 85, "kungaboqar-yogi": 12, "qatiq": 120, "tuz": 1},
    ),
    "curdpancake": (
        "Tvorogli yupqa pirojki", "Конвертики со сладким творогом", "Sweet curd cheese pockets",
        ["tvorogli pirojki", "конвертики с творогом", "cheese pockets"],
        {"un": 65, "tvorog": 120, "shakar": 10, "kungaboqar-yogi": 10, "tuz": 1},
    ),
    "somsa": (
        "Tovuqli somsa", "Самса с курицей и луком", "Baked chicken and onion somsa",
        ["somsa", "самса", "chicken pastry"],
        {"un": 100, "tovuq-goshti": 110, "piyoz": 70, "kungaboqar-yogi": 15, "tuz": 1},
    ),
    "eggrice": (
        "Tuxumli qovurilgan guruch", "Жареный рис с яйцами и луком", "Egg fried rice with onions",
        ["tuxumli guruch", "рис с яйцом", "egg fried rice"],
        {"guruch": 100, "tuxum": 2, "piyoz": 75, "kungaboqar-yogi": 14, "tuz": 1},
    ),
    "potatochicken": (
        "Tovuq va kartoshka qovurmasi", "Жаркое из курицы с картофелем", "Skillet chicken and potatoes",
        ["tovuqli kartoshka", "картошка с курицей", "chicken and potatoes"],
        {"kartoshka": 320, "tovuq-goshti": 140, "piyoz": 70, "kungaboqar-yogi": 18, "tuz": 1},
    ),
    "curddumpling": (
        "Tvorogli vareniki", "Вареники с творогом и золотистым луком", "Savoury curd dumplings with onions",
        ["tvorogli chuchvara", "вареники с творогом", "cheese dumplings"],
        {"un": 100, "tvorog": 150, "piyoz": 50, "qatiq": 70, "kungaboqar-yogi": 10, "tuz": 1},
    ),
    "potatosoup": (
        "Yupqa non bilan kartoshkali pyure sho‘rva", "Картофельный суп-пюре с лепёшкой", "Creamy potato soup with flatbread",
        ["kartoshkali sho‘rva", "картофельный суп", "potato soup"],
        {"kartoshka": 250, "piyoz": 60, "sut": 130, "un": 65, "kungaboqar-yogi": 12, "tuz": 1},
    ),
}
