"""Qo'shimcha oddiy (brendsiz) tovarlar: non, sabzavot, texnika, dorilar. Hammasi uydirma narx (so'm), sintetik.

Qator: (kichik kategoriya, o'zbekcha nom, birlik, ×1 narx, [(qadoq, ko'paytirgich)], ruscha nom, inglizcha nom).
"""
from __future__ import annotations

FOOD_EXTRA = [
    ("Non mahsulotlari", "Non", "dona", 4000, [("400 g", 1), ("700 g", 1.7), ("1 kg", 2.3)], "Хлеб", "Bread"),
    ("Non mahsulotlari", "Baton", "dona", 5000, [("350 g", 1), ("500 g", 1.4), ("800 g", 2.1)], "Батон", "Loaf"),
    ("Non mahsulotlari", "Lavash", "dona", 6000, [("3 dona", 1), ("6 dona", 1.9), ("10 dona", 3.1)], "Лаваш", "Lavash"),
    ("Meva va sabzavot", "Kartoshka", "kg", 6000, [("1 kg", 1), ("3 kg", 2.9), ("5 kg", 4.7)], "Картофель", "Potatoes"),
    ("Meva va sabzavot", "Piyoz", "kg", 4500, [("1 kg", 1), ("3 kg", 2.9), ("5 kg", 4.7)], "Лук", "Onions"),
    ("Meva va sabzavot", "Sabzi", "kg", 5000, [("1 kg", 1), ("3 kg", 2.9), ("5 kg", 4.7)], "Морковь", "Carrots"),
    ("Meva va sabzavot", "Pomidor", "kg", 14000, [("1 kg", 1), ("2 kg", 1.9), ("3 kg", 2.8)], "Помидоры", "Tomatoes"),
    ("Meva va sabzavot", "Bodring", "kg", 12000, [("1 kg", 1), ("2 kg", 1.9), ("3 kg", 2.8)], "Огурцы", "Cucumbers"),
    ("Meva va sabzavot", "Olma", "kg", 15000, [("1 kg", 1), ("2 kg", 1.9), ("5 kg", 4.6)], "Яблоки", "Apples"),
    ("Meva va sabzavot", "Banan", "kg", 20000, [("1 kg", 1), ("2 kg", 1.9), ("3 kg", 2.8)], "Бананы", "Bananas"),
    ("Meva va sabzavot", "Limon", "kg", 26000, [("500 g", 0.5), ("1 kg", 1), ("2 kg", 1.9)], "Лимоны", "Lemons"),
    ("Don mahsulotlari", "Manka", "kg", 11000, [("500 g", 0.5), ("800 g", 0.8), ("1 kg", 1)], "Манная крупа", "Semolina"),
    ("Don mahsulotlari", "Nohut", "kg", 24000, [("500 g", 0.5), ("1 kg", 1), ("2 kg", 1.9)], "Нут", "Chickpeas"),
    ("Don mahsulotlari", "Mosh", "kg", 22000, [("500 g", 0.5), ("1 kg", 1), ("2 kg", 1.9)], "Маш", "Mung beans"),
    ("Don mahsulotlari", "Loviya", "kg", 26000, [("500 g", 0.5), ("1 kg", 1), ("2 kg", 1.9)], "Фасоль", "Beans"),
    ("Sut mahsulotlari", "Kefir", "dona", 10000, [("500 ml", 1), ("1 l", 1.8), ("2 l", 3.4)], "Кефир", "Kefir"),
    ("Sut mahsulotlari", "Yogurt", "dona", 7000, [("125 g", 1), ("250 g", 1.8), ("500 g", 3.3)], "Йогурт", "Yogurt"),
    ("Sut mahsulotlari", "Qaymoq", "dona", 18000, [("200 g", 1), ("400 g", 1.9), ("500 g", 2.3)], "Сливки", "Cream"),
    ("Sut mahsulotlari", "Ayron", "dona", 8000, [("500 ml", 1), ("1 l", 1.8), ("1,5 l", 2.6)], "Айран", "Ayran"),
    ("Go'sht mahsulotlari", "Qo'y go'shti", "kg", 110000, [("1 kg", 1), ("2 kg", 1.95), ("3 kg", 2.9)], "Баранина", "Lamb"),
    ("Go'sht mahsulotlari", "Baliq", "kg", 48000, [("500 g", 0.55), ("1 kg", 1), ("2 kg", 1.9)], "Рыба", "Fish"),
    ("Go'sht mahsulotlari", "Jigar", "kg", 42000, [("500 g", 0.55), ("1 kg", 1), ("2 kg", 1.9)], "Печень", "Liver"),
    ("Ichimliklar", "Yashil choy", "dona", 15000, [("100 g", 1), ("200 g", 1.9), ("500 g", 4.4)], "Зелёный чай", "Green tea"),
    ("Ichimliklar", "Kakao", "dona", 22000, [("100 g", 1), ("200 g", 1.9), ("400 g", 3.6)], "Какао", "Cocoa"),
    ("Ichimliklar", "Kompot", "dona", 16000, [("1 l", 1), ("1,5 l", 1.4), ("3 l", 2.7)], "Компот", "Compote"),
    ("Qandolat mahsulotlari", "Halva", "dona", 22000, [("250 g", 1), ("500 g", 1.9), ("1 kg", 3.6)], "Халва", "Halva"),
    ("Qandolat mahsulotlari", "Marmelad", "dona", 14000, [("200 g", 1), ("400 g", 1.9), ("800 g", 3.6)], "Мармелад", "Marmalade"),
    ("Qandolat mahsulotlari", "Chips", "dona", 12000, [("50 g", 1), ("100 g", 1.8), ("150 g", 2.6)], "Чипсы", "Chips"),
    ("Sous va ziravorlar", "Murch", "dona", 9000, [("20 g", 1), ("50 g", 2.2), ("100 g", 4)], "Перец", "Pepper"),
    ("Sous va ziravorlar", "Zira", "dona", 8000, [("20 g", 1), ("50 g", 2.2), ("100 g", 4)], "Зира", "Cumin"),
    ("Sous va ziravorlar", "Sirka", "dona", 6000, [("500 ml", 1), ("1 l", 1.8), ("2 l", 3.4)], "Уксус", "Vinegar"),
    ("Sous va ziravorlar", "Tomat pastasi", "dona", 12000, [("200 g", 1), ("500 g", 2.3), ("1 kg", 4.3)], "Томатная паста", "Tomato paste"),
    ("Sous va ziravorlar", "Mayonez", "dona", 14000, [("200 g", 1), ("400 g", 1.8), ("800 g", 3.4)], "Майонез", "Mayonnaise"),
    ("Sous va ziravorlar", "Ketchup", "dona", 13000, [("250 g", 1), ("500 g", 1.8), ("1 kg", 3.3)], "Кетчуп", "Ketchup"),
]

ELECTRONICS_EXTRA = [
    ("Kompyuterlar", "Klaviatura", "dona", 160000, [("Simli", 1), ("Simsiz", 1.5), ("O'yin", 2.4)], "Клавиатура", "Keyboard"),
    ("Kompyuterlar", "Sichqoncha", "dona", 90000, [("Simli", 1), ("Simsiz", 1.6), ("O'yin", 2.5)], "Мышь", "Mouse"),
    ("Kompyuterlar", "Veb-kamera", "dona", 220000, [("720p", 1), ("1080p", 1.5), ("4K", 3.1)], "Веб-камера", "Webcam"),
    ("Kompyuterlar", "Flesh-xotira", "dona", 70000, [("32 GB", 1), ("64 GB", 1.6), ("128 GB", 2.6)], "Флешка", "USB flash drive"),
    ("Kompyuterlar", "SSD disk", "dona", 520000, [("256 GB", 1), ("512 GB", 1.6), ("1 TB", 2.7)], "SSD-диск", "SSD"),
    ("Kompyuterlar", "Tashqi disk", "dona", 780000, [("500 GB", 1), ("1 TB", 1.5), ("2 TB", 2.4)], "Внешний диск", "External drive"),
    ("Kompyuterlar", "Videokarta", "dona", 4200000, [("4 GB", 1), ("8 GB", 1.9), ("12 GB", 2.8)], "Видеокарта", "Graphics card"),
    ("Televizor va audio", "Mikrofon", "dona", 260000, [("Standart", 1), ("Pro", 2.2), ("Simsiz", 1.7)], "Микрофон", "Microphone"),
    ("Televizor va audio", "Proyektor", "dona", 2600000, [("HD", 1), ("Full HD", 1.7), ("4K", 3.6)], "Проектор", "Projector"),
    ("Televizor va audio", "Quloqchin simli", "dona", 90000, [("Standart", 1), ("Pro", 1.9), ("O'yin", 2.6)], "Проводные наушники", "Wired headphones"),
    ("Televizor va audio", "O'yin konsoli", "dona", 5200000, [("500 GB", 1), ("1 TB", 1.2), ("2 TB", 1.45)], "Игровая консоль", "Game console"),
    ("Aksessuarlar", "Zaryadka", "dona", 110000, [("20 W", 1), ("45 W", 1.8), ("65 W", 2.5)], "Зарядное устройство", "Charger"),
    ("Aksessuarlar", "Kabel", "dona", 45000, [("1 m", 1), ("2 m", 1.5), ("3 m", 2)], "Кабель", "Cable"),
    ("Aksessuarlar", "Telefon g'ilofi", "dona", 60000, [("Standart", 1), ("Himoyalangan", 1.8), ("Hamyonli", 1.6)], "Чехол для телефона", "Phone case"),
    ("Aksessuarlar", "Videoregistrator", "dona", 520000, [("Full HD", 1), ("2K", 1.5), ("4K", 2.4)], "Видеорегистратор", "Dashcam"),
    ("Aksessuarlar", "Aqlli lampa", "dona", 95000, [("9 W", 1), ("12 W", 1.3), ("15 W", 1.6)], "Умная лампа", "Smart bulb"),
    ("Aksessuarlar", "Fotoapparat", "dona", 4300000, [("20 MP", 1), ("24 MP", 1.5), ("32 MP", 2.3)], "Фотоаппарат", "Camera"),
    ("Maishiy texnika", "Idish yuvish mashinasi", "dona", 4800000, [("45 sm", 1), ("60 sm", 1.35), ("Katta", 1.7)], "Посудомоечная машина", "Dishwasher"),
    ("Maishiy texnika", "Suv isitgich", "dona", 1700000, [("50 l", 1), ("80 l", 1.35), ("100 l", 1.6)], "Водонагреватель", "Water heater"),
    ("Maishiy texnika", "Ventilyator", "dona", 380000, [("Stol usti", 1), ("Tik", 1.7), ("Devor", 1.4)], "Вентилятор", "Fan"),
    ("Maishiy texnika", "Elektr plita", "dona", 1500000, [("2 konforka", 1), ("4 konforka", 1.9), ("Induksion", 2.5)], "Электроплита", "Electric stove"),
    ("Maishiy texnika", "Konvektor", "dona", 820000, [("1000 W", 1), ("1500 W", 1.3), ("2000 W", 1.6)], "Конвектор", "Convector heater"),
    ("Maishiy texnika", "Muzlatgich kamerasi", "dona", 4300000, [("150 l", 1), ("250 l", 1.5), ("350 l", 1.9)], "Морозильная камера", "Freezer"),
    ("Kichik maishiy texnika", "Aerogril", "dona", 780000, [("4 l", 1), ("6 l", 1.3), ("8 l", 1.55)], "Аэрогриль", "Air fryer"),
    ("Kichik maishiy texnika", "Oshxona tarozisi", "dona", 90000, [("5 kg", 1), ("10 kg", 1.4), ("15 kg", 1.7)], "Кухонные весы", "Kitchen scale"),
    ("Kichik maishiy texnika", "Soch dazmoli", "dona", 240000, [("Standart", 1), ("Keramik", 1.5), ("Pro", 2.2)], "Выпрямитель для волос", "Hair straightener"),
    ("Kichik maishiy texnika", "Elektr tish cho'tkasi", "dona", 280000, [("Standart", 1), ("Pro", 1.9), ("Bolalar", 0.8)], "Электрическая зубная щётка", "Electric toothbrush"),
    ("Kichik maishiy texnika", "Soqol mashinasi", "dona", 340000, [("Standart", 1), ("Pro", 1.8), ("Sayohat", 0.8)], "Бритва", "Shaver"),
    ("Kichik maishiy texnika", "Sendvich-meykir", "dona", 260000, [("2 dona", 1), ("4 dona", 1.5), ("Pro", 1.9)], "Сэндвичница", "Sandwich maker"),
    ("Kichik maishiy texnika", "Qo'l blenderi", "dona", 230000, [("400 W", 1), ("600 W", 1.3), ("800 W", 1.6)], "Погружной блендер", "Hand blender"),
    ("Kichik maishiy texnika", "Sokovarka", "dona", 520000, [("400 W", 1), ("700 W", 1.4), ("1000 W", 1.9)], "Соковыжималка", "Juicer"),
    ("Kichik maishiy texnika", "Non pishirgich", "dona", 880000, [("700 g", 1), ("1 kg", 1.3), ("1,5 kg", 1.6)], "Хлебопечка", "Bread maker"),
]

MEDICINE_EXTRA = [
    ("Og'riq va isitma", "Aspirin", "qadoq", 8000, [("10 tabl.", 1), ("20 tabl.", 1.8), ("30 tabl.", 2.5)], "Аспирин", "Aspirin"),
    ("Og'riq va isitma", "Analgin", "qadoq", 5000, [("10 tabl.", 1), ("20 tabl.", 1.8), ("50 tabl.", 4)], "Анальгин", "Analgin"),
    ("Og'riq va isitma", "Nimesulid", "qadoq", 14000, [("10 tabl.", 1), ("20 tabl.", 1.8), ("30 tabl.", 2.6)], "Нимесулид", "Nimesulide"),
    ("Og'riq va isitma", "Naproksen", "qadoq", 16000, [("10 tabl.", 1), ("20 tabl.", 1.8), ("30 tabl.", 2.6)], "Напроксен", "Naproxen"),
    ("Shamollash", "Ambroksol", "qadoq", 13000, [("20 tabl.", 1), ("30 tabl.", 1.5), ("100 ml", 1.2)], "Амброксол", "Ambroxol"),
    ("Shamollash", "Bromgeksin", "qadoq", 9000, [("20 tabl.", 1), ("50 tabl.", 2.3), ("100 ml", 1.1)], "Бромгексин", "Bromhexine"),
    ("Shamollash", "Atsetilsistein", "qadoq", 28000, [("10 paket", 1), ("20 paket", 1.8), ("30 paket", 2.6)], "Ацетилцистеин", "Acetylcysteine"),
    ("Shamollash", "Ksilometazolin", "qadoq", 12000, [("10 ml", 1), ("15 ml", 1.4), ("20 ml", 1.8)], "Ксилометазолин", "Xylometazoline"),
    ("Shamollash", "Shamollashga qarshi kukun", "qadoq", 18000, [("5 paket", 1), ("10 paket", 1.8), ("20 paket", 3.3)], "Порошок от простуды", "Cold & flu powder"),
    ("Oshqozon-ichak", "Loperamid", "qadoq", 7000, [("10 kaps.", 1), ("20 kaps.", 1.8), ("30 kaps.", 2.5)], "Лоперамид", "Loperamide"),
    ("Oshqozon-ichak", "Pankreatin", "qadoq", 15000, [("20 tabl.", 1), ("50 tabl.", 2.3), ("60 tabl.", 2.7)], "Панкреатин", "Pancreatin"),
    ("Oshqozon-ichak", "Laktuloza", "qadoq", 36000, [("200 ml", 1), ("300 ml", 1.45), ("500 ml", 2.3)], "Лактулоза", "Lactulose"),
    ("Oshqozon-ichak", "Antatsid suspenziya", "qadoq", 30000, [("170 ml", 1), ("200 ml", 1.15), ("240 ml", 1.4)], "Антацидная суспензия", "Antacid suspension"),
    ("Vitaminlar", "Vitamin B12", "qadoq", 32000, [("30 tabl.", 1), ("60 tabl.", 1.8), ("90 tabl.", 2.6)], "Витамин B12", "Vitamin B12"),
    ("Vitaminlar", "Vitamin E", "qadoq", 36000, [("30 kaps.", 1), ("60 kaps.", 1.8), ("100 kaps.", 2.8)], "Витамин E", "Vitamin E"),
    ("Vitaminlar", "Temir", "qadoq", 30000, [("30 tabl.", 1), ("60 tabl.", 1.8), ("100 tabl.", 2.8)], "Железо", "Iron"),
    ("Vitaminlar", "Sink", "qadoq", 28000, [("30 tabl.", 1), ("60 tabl.", 1.8), ("90 tabl.", 2.6)], "Цинк", "Zinc"),
    ("Vitaminlar", "Glitsin", "qadoq", 9000, [("50 tabl.", 1), ("100 tabl.", 1.8), ("200 tabl.", 3.3)], "Глицин", "Glycine"),
    ("Vitaminlar", "Valeriana", "qadoq", 6000, [("20 tabl.", 1), ("50 tabl.", 2.3), ("100 tabl.", 4.2)], "Валериана", "Valerian"),
    ("Tashqi vositalar", "Mushak og'rig'iga malham", "qadoq", 24000, [("30 g", 1), ("50 g", 1.6), ("100 g", 2.8)], "Мазь от мышечной боли", "Muscle pain ointment"),
    ("Tashqi vositalar", "Xlorgeksidin", "qadoq", 10000, [("100 ml", 1), ("200 ml", 1.7), ("500 ml", 3.6)], "Хлоргексидин", "Chlorhexidine"),
    ("Tashqi vositalar", "Vodorod peroksidi", "qadoq", 4000, [("100 ml", 1), ("200 ml", 1.8), ("400 ml", 3.4)], "Перекись водорода", "Hydrogen peroxide"),
    ("Tashqi vositalar", "Ko'z tomchisi", "qadoq", 22000, [("5 ml", 1), ("10 ml", 1.6), ("15 ml", 2.2)], "Глазные капли", "Eye drops"),
    ("Tibbiy buyumlar", "Shprits", "qadoq", 4000, [("5 dona", 1), ("10 dona", 1.8), ("100 dona", 14)], "Шприцы", "Syringes"),
    ("Tibbiy buyumlar", "Spirtli salfetka", "qadoq", 7000, [("20 dona", 1), ("60 dona", 2.6), ("100 dona", 4)], "Спиртовые салфетки", "Alcohol wipes"),
    ("Tibbiy buyumlar", "Glyukometr test-polosalari", "qadoq", 120000, [("25 dona", 1), ("50 dona", 1.8), ("100 dona", 3.3)], "Тест-полоски для глюкометра", "Glucose test strips"),
    ("Tibbiy buyumlar", "Pulsoksimetr", "dona", 160000, [("Standart", 1), ("Pro", 1.7), ("Bolalar", 1.3)], "Пульсоксиметр", "Pulse oximeter"),
    ("Tibbiy buyumlar", "Ingalyator", "dona", 420000, [("Kompressorli", 1), ("Ultratovushli", 1.3), ("Mesh", 1.9)], "Ингалятор", "Inhaler"),
    ("Tibbiy buyumlar", "Elastik bint", "qadoq", 12000, [("3 m", 1), ("5 m", 1.6), ("10 m", 3)], "Эластичный бинт", "Elastic bandage"),
]

NEW_SUBCATEGORIES = {
    "Non mahsulotlari": ("Non mahsulotlari", "Хлеб и выпечка", "Bakery"),
    "Meva va sabzavot": ("Meva va sabzavot", "Фрукты и овощи", "Fruit & vegetables"),
    "Sous va ziravorlar": ("Sous va ziravorlar", "Соусы и специи", "Sauces & spices"),
}

NEW_WORDS = {
    "Simli": ("Simli", "Проводная", "Wired"), "Simsiz": ("Simsiz", "Беспроводная", "Wireless"),
    "O'yin": ("O'yin", "Игровая", "Gaming"), "Himoyalangan": ("Himoyalangan", "Защитный", "Rugged"),
    "Hamyonli": ("Hamyonli", "Чехол-книжка", "Wallet"), "Stol usti": ("Stol usti", "Настольный", "Desk"),
    "Tik": ("Tik", "Напольный", "Floor"), "Devor": ("Devor", "Настенный", "Wall"),
    "Induksion": ("Induksion", "Индукционная", "Induction"), "Keramik": ("Keramik", "Керамический", "Ceramic"),
    "Bolalar": ("Bolalar", "Детский", "Kids"), "Sayohat": ("Sayohat", "Дорожная", "Travel"),
    "Kompressorli": ("Kompressorli", "Компрессорный", "Compressor"),
    "Ultratovushli": ("Ultratovushli", "Ультразвуковой", "Ultrasonic"), "Mesh": ("Mesh", "Mesh", "Mesh"),
}


def bases() -> dict[str, tuple[str, str, str]]:
    """{o'zbekcha nom: (uz, ru, en)} — i18n.BASE ga qo'shiladi."""
    out = {}
    for rows in (FOOD_EXTRA, ELECTRONICS_EXTRA, MEDICINE_EXTRA):
        for _sub, uz, _unit, _price, _variants, ru, en in rows:
            out[uz] = (uz, ru, en)
    return out
