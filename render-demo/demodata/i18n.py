"""Tarjimalar uz / ru / en: tovar, kategoriya, qadoq, shahar nomlari (demo baza uchun).

Brend nomlari uydirma xos ismlar — tarjima qilinmaydi. Kalit — o'zbekcha asl nom (catalog.py).
"""
from __future__ import annotations

import re

LANGS = ("uz", "ru", "en")

CATEGORY = {
    "food": ("Oziq-ovqat", "Продукты питания", "Groceries"),
    "electronics": ("Texnika", "Техника", "Electronics"),
    "medicine": ("Dori-darmon", "Здоровье и аптека", "Health & pharmacy"),
}

SUBCATEGORY = {
    "Don mahsulotlari": ("Don mahsulotlari", "Крупы и макароны", "Grains & pasta"),
    "Yog' va moylar": ("Yog' va moylar", "Масла и жиры", "Oils & fats"),
    "Sut mahsulotlari": ("Sut mahsulotlari", "Молочные продукты", "Dairy"),
    "Go'sht mahsulotlari": ("Go'sht mahsulotlari", "Мясные продукты", "Meat"),
    "Qandolat mahsulotlari": ("Qandolat mahsulotlari", "Кондитерские изделия", "Confectionery"),
    "Ichimliklar": ("Ichimliklar", "Напитки", "Beverages"),
    "Quruq mevalar": ("Yong'oq, quruq meva va asal", "Орехи, сухофрукты и мёд", "Nuts, dried fruit & honey"),
    "Shakar, tuz va tuxum": ("Shakar, tuz va tuxum", "Сахар, соль и яйца", "Sugar, salt & eggs"),
    "Telefonlar": ("Telefonlar", "Телефоны", "Phones"),
    "Kompyuterlar": ("Kompyuter va tarmoq", "Компьютеры и сеть", "Computers & networking"),
    "Televizor va audio": ("Televizor va audio", "ТВ и аудио", "TV & audio"),
    "Aksessuarlar": ("Aksessuarlar", "Аксессуары", "Accessories"),
    "Maishiy texnika": ("Maishiy texnika", "Бытовая техника", "Home appliances"),
    "Kichik maishiy texnika": ("Kichik maishiy texnika", "Малая бытовая техника", "Small appliances"),
    "Og'riq va isitma": ("Og'riq va isitma", "Боль и температура", "Pain & fever"),
    "Allergiya": ("Allergiya", "Аллергия", "Allergy"),
    "Oshqozon-ichak": ("Oshqozon-ichak", "Желудок и кишечник", "Digestive health"),
    "Vitaminlar": ("Vitaminlar", "Витамины", "Vitamins"),
    "Shamollash": ("Shamollash", "Простуда", "Cold & flu"),
    "Tashqi vositalar": ("Tashqi vositalar", "Наружные средства", "Topical"),
    "Tibbiy buyumlar": ("Tibbiy buyumlar", "Медицинские изделия", "Medical supplies"),
}

# asosiy tovar: (uz, ru, en)
BASE = {
    # oziq-ovqat
    "Guruch": ("Guruch", "Рис", "Rice"),
    "Un": ("Un", "Мука", "Flour"),
    "Makaron": ("Makaron", "Макароны", "Pasta"),
    "Grechka": ("Grechka", "Гречка", "Buckwheat"),
    "Kungaboqar yog'i": ("Kungaboqar yog'i", "Подсолнечное масло", "Sunflower oil"),
    "Zaytun yog'i": ("Zaytun yog'i", "Оливковое масло", "Olive oil"),
    "Sariyog'": ("Sariyog'", "Сливочное масло", "Butter"),
    "Sut": ("Sut", "Молоко", "Milk"),
    "Qatiq": ("Qatiq", "Катык", "Qatiq (drinking yogurt)"),
    "Smetana": ("Smetana", "Сметана", "Sour cream"),
    "Tvorog": ("Tvorog", "Творог", "Cottage cheese"),
    "Pishloq": ("Pishloq", "Сыр", "Cheese"),
    "Tovuq go'shti": ("Tovuq go'shti", "Курица", "Chicken"),
    "Mol go'shti": ("Mol go'shti", "Говядина", "Beef"),
    "Kolbasa": ("Kolbasa", "Колбаса", "Salami"),
    "Sosiska": ("Sosiska", "Сосиски", "Frankfurters"),
    "Pechenye": ("Pechenye", "Печенье", "Cookies"),
    "Shokolad": ("Shokolad", "Шоколад", "Chocolate"),
    "Konfet": ("Konfet", "Конфеты", "Candies"),
    "Vafli": ("Vafli", "Вафли", "Wafers"),
    "Qora choy": ("Qora choy", "Чёрный чай", "Black tea"),
    "Qahva": ("Qahva", "Кофе", "Coffee"),
    "Sharbat": ("Sharbat", "Сок", "Juice"),
    "Mineral suv": ("Mineral suv", "Минеральная вода", "Mineral water"),
    "Gazli ichimlik": ("Gazli ichimlik", "Газированный напиток", "Soft drink"),
    "Yong'oq": ("Yong'oq", "Грецкий орех", "Walnuts"),
    "Mayiz": ("Mayiz", "Изюм", "Raisins"),
    "Asal": ("Asal", "Мёд", "Honey"),
    "Shakar": ("Shakar", "Сахар", "Sugar"),
    "Tuz": ("Tuz", "Соль", "Salt"),
    "Tuxum": ("Tuxum", "Яйца", "Eggs"),
    # texnika
    "Telefon": ("Telefon", "Телефон", "Phone"),
    "Telefon Pro": ("Telefon Pro", "Телефон Pro", "Phone Pro"),
    "Noutbuk": ("Noutbuk", "Ноутбук", "Laptop"),
    "Planshet": ("Planshet", "Планшет", "Tablet"),
    "Monitor": ("Monitor", "Монитор", "Monitor"),
    "Printer": ("Printer", "Принтер", "Printer"),
    "Wi-Fi router": ("Wi-Fi router", "Wi-Fi роутер", "Wi-Fi router"),
    "Televizor": ("Televizor", "Телевизор", "TV"),
    "Soundbar": ("Soundbar", "Саундбар", "Soundbar"),
    "Quloqchin": ("Quloqchin", "Наушники", "Earbuds"),
    "Bluetooth kolonka": ("Bluetooth kolonka", "Bluetooth-колонка", "Bluetooth speaker"),
    "Smart-soat": ("Smart-soat", "Смарт-часы", "Smartwatch"),
    "Powerbank": ("Powerbank", "Powerbank", "Power bank"),
    "Muzlatkich": ("Muzlatkich", "Холодильник", "Refrigerator"),
    "Kir mashinasi": ("Kir mashinasi", "Стиральная машина", "Washing machine"),
    "Konditsioner": ("Konditsioner", "Кондиционер", "Air conditioner"),
    "Changyutgich": ("Changyutgich", "Пылесос", "Vacuum cleaner"),
    "Mikroto'lqinli pech": ("Mikroto'lqinli pech", "Микроволновая печь", "Microwave oven"),
    "Gaz plita": ("Gaz plita", "Газовая плита", "Gas stove"),
    "Isitgich": ("Isitgich", "Обогреватель", "Heater"),
    "Havo tozalagich": ("Havo tozalagich", "Очиститель воздуха", "Air purifier"),
    "Blender": ("Blender", "Блендер", "Blender"),
    "Elektr choynak": ("Elektr choynak", "Электрочайник", "Electric kettle"),
    "Dazmol": ("Dazmol", "Утюг", "Iron"),
    "Fen": ("Fen", "Фен", "Hair dryer"),
    "Multivarka": ("Multivarka", "Мультиварка", "Multicooker"),
    "Qahva mashinasi": ("Qahva mashinasi", "Кофемашина", "Coffee machine"),
    "Go'sht maydalagich": ("Go'sht maydalagich", "Мясорубка", "Meat grinder"),
    "Mikser": ("Mikser", "Миксер", "Mixer"),
    "Toster": ("Toster", "Тостер", "Toaster"),
    "Yogurt tayyorlagich": ("Yogurt tayyorlagich", "Йогуртница", "Yogurt maker"),
    # dori-darmon
    "Paratsetamol": ("Paratsetamol", "Парацетамол", "Paracetamol"),
    "Ibuprofen": ("Ibuprofen", "Ибупрофен", "Ibuprofen"),
    "Diklofenak gel": ("Diklofenak gel", "Диклофенак гель", "Diclofenac gel"),
    "Drotaverin": ("Drotaverin", "Дротаверин", "Drotaverine"),
    "Loratadin": ("Loratadin", "Лоратадин", "Loratadine"),
    "Setirizin": ("Setirizin", "Цетиризин", "Cetirizine"),
    "Omeprazol": ("Omeprazol", "Омепразол", "Omeprazole"),
    "Aktivlangan ko'mir": ("Aktivlangan ko'mir", "Активированный уголь", "Activated charcoal"),
    "Probiotik": ("Probiotik", "Пробиотик", "Probiotic"),
    "Trimol": ("Trimol", "Тримол", "Trimol"),
    "Vitamin C": ("Vitamin C", "Витамин C", "Vitamin C"),
    "Vitamin D3": ("Vitamin D3", "Витамин D3", "Vitamin D3"),
    "Magniy B6": ("Magniy B6", "Магний B6", "Magnesium B6"),
    "Multivitamin": ("Multivitamin", "Мультивитамины", "Multivitamin"),
    "Kaltsiy": ("Kaltsiy", "Кальций", "Calcium"),
    "Omega-3": ("Omega-3", "Омега-3", "Omega-3"),
    "Tomoq pastilkalari": ("Tomoq pastilkalari", "Пастилки для горла", "Throat lozenges"),
    "Burun spreyi": ("Burun spreyi", "Спрей для носа", "Nasal spray"),
    "Yo'tal siropi": ("Yo'tal siropi", "Сироп от кашля", "Cough syrup"),
    "Antiseptik eritma": ("Antiseptik eritma", "Антисептик", "Antiseptic solution"),
    "Quyoshdan himoya kremi": ("Quyoshdan himoya kremi", "Солнцезащитный крем", "Sunscreen"),
    "Plaster": ("Plaster", "Пластырь", "Adhesive plasters"),
    "Steril bint": ("Steril bint", "Стерильный бинт", "Sterile bandage"),
    "Termometr": ("Termometr", "Термометр", "Thermometer"),
    "Tibbiy niqob": ("Tibbiy niqob", "Медицинская маска", "Medical face mask"),
    "Tonometr": ("Tonometr", "Тонометр", "Blood pressure monitor"),
}

CITY = {
    "Toshkent": ("Toshkent", "Ташкент", "Tashkent"),
    "Samarqand": ("Samarqand", "Самарканд", "Samarkand"),
    "Andijon": ("Andijon", "Андижан", "Andijan"),
    "Buxoro": ("Buxoro", "Бухара", "Bukhara"),
    "Namangan": ("Namangan", "Наманган", "Namangan"),
}

# qadoqdagi birliklar va so'zlar
_UNIT = {
    "kg": ("kg", "кг", "kg"), "g": ("g", "г", "g"), "l": ("l", "л", "L"), "ml": ("ml", "мл", "ml"),
    "dona": ("dona", "шт.", "pcs"), "tabl.": ("tabl.", "табл.", "tabs"), "kaps.": ("kaps.", "капс.", "caps"),
    "paket": ("paket", "пак.", "sachets"), "m": ("m", "м", "m"), "konforka": ("konforka", "конф.", "burners"),
}
_WORD = {
    "Standart": ("Standart", "Стандарт", "Standard"), "Pro": ("Pro", "Pro", "Pro"),
    "Infraqizil": ("Infraqizil", "Инфракрасный", "Infrared"), "Yelka": ("Yelka", "На плечо", "Upper arm"),
    "Bilak": ("Bilak", "На запястье", "Wrist"), "Oq-qora": ("Oq-qora", "Чёрно-белый", "Black & white"),
    "Rangli": ("Rangli", "Цветной", "Color"), "Robot": ("Robot", "Робот", "Robot"),
    "Kapsulali": ("Kapsulali", "Капсульная", "Capsule"), "Avtomat": ("Avtomat", "Автомат", "Automatic"),
    "Katta": ("Katta", "Большой", "Large"),
}
_NUM_UNIT = re.compile(r"^(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|dona|tabl\.|kaps\.|paket|m|konforka)$")


from demodata.catalog_extra import NEW_SUBCATEGORIES, NEW_WORDS, bases as _extra_bases  # noqa: E402

SUBCATEGORY.update(NEW_SUBCATEGORIES)
BASE.update(_extra_bases())
_WORD.update(NEW_WORDS)


def _pick(triple: tuple[str, str, str]) -> dict[str, str]:
    return dict(zip(LANGS, triple))


def category_i18n(code: str) -> dict[str, str]:
    return _pick(CATEGORY[code])


def subcategory_i18n(name: str) -> dict[str, str]:
    return _pick(SUBCATEGORY[name])


def base_i18n(name: str) -> dict[str, str]:
    return _pick(BASE[name])


def city_i18n(name: str) -> dict[str, str]:
    return _pick(CITY[name])


def pack_i18n(pack: str) -> dict[str, str]:
    """'0,5 l' -> {uz:'0,5 l', ru:'0,5 л', en:'0.5 L'}; '128 GB' o'zgarmaydi; 'Katta' -> so'z tarjimasi."""
    p = pack.strip()
    if p in _WORD:
        return _pick(_WORD[p])
    m = _NUM_UNIT.match(p)
    if not m:
        return {lang: p for lang in LANGS}
    num, unit = m.groups()
    u = _UNIT[unit]
    return {"uz": f"{num} {u[0]}", "ru": f"{num} {u[1]}", "en": f"{num.replace(',', '.')} {u[2]}"}
