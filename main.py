import asyncio
import logging
import math
import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

import aiosqlite
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

# ──────────────────────────────────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────────────────────────────────

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = "avtosalon.db"

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable is not set!")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("avtosalon")

# ──────────────────────────────────────────────────────────────────────────
# SEED DATA FOR LOCATIONS (6 CATEGORIES)
# ──────────────────────────────────────────────────────────────────────────

LOCATIONS_DATA = [
    # 🚗 Avtosalonlar - Toshkent shahri
    ("avtosalon", "BYD Sergeli Center", "O'zbekiston", "Toshkent shahri", "Sergeli tumani", "Lutfkor ko'chasi, 14-uy", 41.2265, 69.2185, "+998 78 120-00-20", "09:00 - 19:00", "BYD elektromobillari rasmiy dileri"),
    ("avtosalon", "Chevrolet Rohat Avtosalon", "O'zbekiston", "Toshkent shahri", "Bektemir tumani", "Rohat aylanmasi", 41.2584, 69.3621, "+998 71 200-24-24", "09:00 - 18:00", "Chevrolet avtomobillari rasmiy dileri"),
    ("avtosalon", "Hyundai Chilonzor Center", "O'zbekiston", "Toshkent shahri", "Chilonzor tumani", "Kichik halqa yo'li ko'chasi, 22A-uy", 41.2721, 69.2152, "+998 71 225-88-88", "09:00 - 20:00", "Hyundai avtomobillari rasmiy dileri"),
    ("avtosalon", "Kia Sergeli", "O'zbekiston", "Toshkent shahri", "Sergeli tumani", "Obihayot ko'chasi, 39-uy", 41.2252, 69.2314, "+998 71 215-70-07", "09:00 - 19:00", "Kia avtomobillari rasmiy dileri"),
    ("avtosalon", "Lada Center Tashkent", "O'zbekiston", "Toshkent shahri", "Yakkasaroy tumani", "Shota Rustaveli ko'chasi, 150-uy", 41.2654, 69.2435, "+998 71 215-02-02", "09:00 - 18:00", "Lada avtomobillari rasmiy dileri"),
    # 🚗 Avtosalonlar - Samarqand viloyati
    ("avtosalon", "Samarkand Chevrolet (SamAuto)", "O'zbekiston", "Samarqand viloyati", "Samarqand shahri", "Gagarin ko'chasi, 45-uy", 39.6582, 66.9201, "+998 66 233-00-11", "09:00 - 18:00", "Chevrolet avtomobillari rasmiy dileri"),
    ("avtosalon", "BYD Samarkand Avtosalon", "O'zbekiston", "Samarqand viloyati", "Samarqand shahri", "Dahbed ko'chasi, 12-uy", 39.6734, 66.9535, "+998 66 240-50-50", "09:00 - 19:00", "BYD elektromobillari dileri"),
    ("avtosalon", "Hyundai Samarkand", "O'zbekiston", "Samarqand viloyati", "Samarqand shahri", "Spitamen shoh ko'chasi, 154-uy", 39.6455, 66.9123, "+998 66 230-10-10", "09:00 - 18:00", "Hyundai avtomobillari dileri"),
    # 🚗 Avtosalonlar - Buxoro viloyati
    ("avtosalon", "Bukhara Chevrolet Center", "O'zbekiston", "Buxoro viloyati", "Gijduvon tumani", "Gijduvon ko'chasi, 74-uy", 39.7892, 64.4215, "+998 65 221-55-66", "09:00 - 18:00", "Chevrolet avtomobillari rasmiy dileri"),
    ("avtosalon", "BYD Bukhara", "O'zbekiston", "Buxoro viloyati", "Buxoro shahri", "S.Ayni ko'chasi, 18-uy", 39.7671, 64.4442, "+998 65 505-08-08", "09:00 - 19:00", "BYD elektromobillari dileri"),
    # 🚗 Avtosalonlar - Farg'ona viloyati
    ("avtosalon", "Fergana Chevrolet (Avtotexxizmat)", "O'zbekiston", "Farg'ona viloyati", "Farg'ona shahri", "Marg'ilon ko'chasi, 22-uy", 40.3835, 71.7821, "+998 73 244-33-00", "09:00 - 18:00", "Chevrolet avtomobillari dileri"),
    ("avtosalon", "Kia Fergana", "O'zbekiston", "Farg'ona viloyati", "Farg'ona shahri", "Alisher Navoiy ko'chasi, 112-uy", 40.3891, 71.7885, "+998 73 240-00-00", "09:00 - 19:00", "Kia avtomobillari dileri"),
    # 🚗 Avtosalonlar - Andijon viloyati
    ("avtosalon", "Andijan Chevrolet Center", "O'zbekiston", "Andijon viloyati", "Andijon shahri", "Bobur shoh ko'chasi, 40-uy", 40.7621, 72.3582, "+998 74 222-11-22", "09:00 - 18:00", "Chevrolet avtomobillari dileri"),
    ("avtosalon", "BYD Andijan", "O'zbekiston", "Andijon viloyati", "Andijon shahri", "Milliy tiklanish ko'chasi, 5-uy", 40.7511, 72.3421, "+998 74 228-88-88", "09:00 - 19:00", "BYD elektromobillari dileri"),
    # 🚗 Avtosalonlar - Namangan viloyati
    ("avtosalon", "Namangan Chevrolet Avtosalon", "O'zbekiston", "Namangan viloyati", "Namangan shahri", "Do'stlik shoh ko'chasi, 12-uy", 40.9982, 71.6521, "+998 69 227-99-99", "09:00 - 18:00", "Chevrolet avtomobillari dileri"),
    # 🚗 Avtosalonlar - Qashqadaryo viloyati
    ("avtosalon", "Qarshi Chevrolet Avtosalon", "O'zbekiston", "Qashqadaryo viloyati", "Qarshi shahri", "Mustaqillik shoh ko'chasi, 101-uy", 38.8612, 65.7891, "+998 75 221-12-34", "09:00 - 18:00", "Chevrolet avtomobillari dileri"),
    # 🚗 Avtosalonlar - Qoraqalpog'iston
    ("avtosalon", "Nukus Chevrolet Avtosalon", "O'zbekiston", "Qoraqalpog'iston", "Nukus shahri", "Berdaq shoh ko'chasi, 85-uy", 42.4651, 59.6021, "+998 61 222-77-88", "09:00 - 18:00", "Chevrolet avtomobillari dileri"),
    # 🚗 Avtosalonlar - Qozog'iston
    ("avtosalon", "Toyota Center Almaty", "Qozog'iston", "Almaty", "Almali tumani", "Almali ko'chasi, 45-uy", 43.2565, 76.9285, "+7 727 333-15-15", "09:00 - 19:00", "Toyota avtomobillari rasmiy dileri"),
    ("avtosalon", "Hyundai Auto Almaty", "Qozog'iston", "Almaty", "Bostandiq tumani", "Bostandiq ko'chasi, 12A-uy", 43.2201, 76.9052, "+7 727 244-44-00", "09:00 - 18:00", "Hyundai avtomobillari dileri"),
    ("avtosalon", "Chevrolet Astana Center", "Qozog'iston", "Astana", "Yesil tumani", "Yesil ko'chasi, 101-uy", 51.1284, 71.4321, "+7 7172 27-27-27", "09:00 - 18:00", "Chevrolet dileri"),

    # 🏎️ Mashina bozorlari
    ("mashina_bozori", "Sergeli Mashina Bozori", "O'zbekiston", "Toshkent shahri", "Sergeli tumani", "Sergeli aylanma yo'li", 41.2185, 69.2102, "+998 71 258-00-01", "06:00 - 18:00 (Shanba-Yakshanba)", "Eng yirik avtomobil bozori"),
    ("mashina_bozori", "Samarqand Mashina Bozori", "O'zbekiston", "Samarqand viloyati", "Samarqand shahri", "M-37 avtoyo'li yoqasida", 39.6712, 66.9115, "Noma'lum", "07:00 - 17:00 (Shanba-Yakshanba)", "Samarqand avtomobil bozori"),
    ("mashina_bozori", "Buxoro Mashina Bozori", "O'zbekiston", "Buxoro viloyati", "Buxoro shahri", "Kogon shoh ko'chasi", 39.7712, 64.4552, "Noma'lum", "07:00 - 16:00 (Shanba-Yakshanba)", "Buxoro viloyat avtobozori"),

    # ⛽ Zapravkalar (Metan/Propan)
    ("zapravka_gaz", "Sergeli Metan AGTKS", "O'zbekiston", "Toshkent shahri", "Sergeli tumani", "Yangi Sergeli ko'chasi", 41.2291, 69.2012, "+998 90 123-45-67", "24/7", "Metan gaz to'ldirish shoxobchasi"),
    ("zapravka_gaz", "Chilonzor Metan Gaz", "O'zbekiston", "Toshkent shahri", "Chilonzor tumani", "Kichik halqa yo'li", 41.2785, 69.2005, "Noma'lum", "24/7", "Metan gaz to'ldirish shoxobchasi"),
    ("zapravka_gaz", "Rohat Propan Gaz", "O'zbekiston", "Toshkent shahri", "Bektemir tumani", "Rohat aylanmasi yaqinida", 41.2512, 69.3512, "Noma'lum", "24/7", "Suyuqlantirilgan propan gaz shoxobchasi"),

    # 🛢️ Benzin zapravkalar
    ("zapravka_benzin", "UNG Petro Sergeli (80, 92, 95)", "O'zbekiston", "Toshkent shahri", "Sergeli tumani", "Obihayot ko'chasi", 41.2312, 69.2215, "+998 71 200-01-02", "24/7", "O'zbekneftgaz yoqilg'i quyish shoxobchasi"),
    ("zapravka_benzin", "Mustang Petrol Chilonzor", "O'zbekiston", "Toshkent shahri", "Chilonzor tumani", "Bunyodkor shoh ko'chasi", 41.2812, 69.2201, "Noma'lum", "24/7", "Sifatli AI-92 va AI-95 benzini"),
    ("zapravka_benzin", "Lukoil Yakkasaroy", "O'zbekiston", "Toshkent shahri", "Yakkasaroy tumani", "Kichik halqa yo'li", 41.2612, 69.2512, "+998 71 203-04-05", "24/7", "Lukoil brendi ostidagi yoqilg'i"),

    # 💊 Dorixonalar
    ("dorixona", "Oila Dorixona Sergeli", "O'zbekiston", "Toshkent shahri", "Sergeli tumani", "Lutfkor ko'chasi", 41.2241, 69.2255, "+998 71 258-44-55", "24/7", "Arzon va sifatli dori-darmonlar"),
    ("dorixona", "Grand Pharm Chilonzor", "O'zbekiston", "Toshkent shahri", "Chilonzor tumani", "Muqimiy ko'chasi", 41.2751, 69.2198, "+998 71 200-09-11", "24/7", "Grand Pharm dorixonalar tarmog'i"),
    ("dorixona", "999 Dorixona Yakkasaroy", "O'zbekiston", "Toshkent shahri", "Yakkasaroy tumani", "Shota Rustaveli ko'chasi", 41.2675, 69.2482, "Noma'lum", "08:00 - 23:00", "Keng assortimentdagi dorilar"),

    # 🛒 Do'konlar (Magazinlar)
    ("magazin", "Korzinka Sergeli", "O'zbekiston", "Toshkent shahri", "Sergeli tumani", "Yangi Sergeli ko'chasi", 41.2212, 69.2299, "+998 78 140-14-14", "08:00 - 23:00", "Korzinka supermarketlar tarmog'i"),
    ("magazin", "Havas Chilonzor", "O'zbekiston", "Toshkent shahri", "Chilonzor tumani", "Qatortol ko'chasi", 41.2701, 69.2095, "+998 71 203-00-20", "08:00 - 22:00", "Havas diskounter do'koni"),
    ("magazin", "Makro Yakkasaroy", "O'zbekiston", "Toshkent shahri", "Yakkasaroy tumani", "Boshliq dahasi", 41.2699, 69.2415, "+998 71 205-12-12", "08:00 - 23:00", "Makro supermarketi"),
    # 📍 Additional entries for Sirdaryo tumani
    ("avtosalon", "Toyota Sirdaryo", "O'zbekiston", "Sirdaryo viloyati", "Sirdaryo tumani", "Sirdaryo shahar, Asosiy ko'chasi, 1-uy", 40.5142, 71.5213, "+998 71 300-00-30", "09:00 - 18:00", "Toyota dileri"),
    ("mashina_bozori", "Sirdaryo Avto Bozori", "O'zbekiston", "Sirdaryo viloyati", "Sirdaryo tumani", "Sirdaryo shahar, Bozor ko'chasi", 40.5142, 71.5213, "+998 71 301-01-31", "07:00 - 17:00", "Keng avtomobil bozori"),
    ("zapravka_gaz", "Sirdaryo Metan Gaz", "O'zbekiston", "Sirdaryo viloyati", "Sirdaryo tumani", "Sirdaryo shahar, Gaz ko'chasi", 40.5142, 71.5213, "+998 71 302-02-32", "24/7", "Metan gaz to'ldirish shoxobchasi"),
    ("zapravka_benzin", "Sirdaryo Benzin", "O'zbekiston", "Sirdaryo viloyati", "Sirdaryo tumani", "Sirdaryo shahar, Yonilg'i ko'chasi", 40.5142, 71.5213, "+998 71 303-03-33", "24/7", "Benzin quyish stansiyasi"),
    ("dorixona", "Sirdaryo Dorixona", "O'zbekiston", "Sirdaryo viloyati", "Sirdaryo tumani", "Sirdaryo shahar, Dorixona ko'chasi", 40.5142, 71.5213, "+998 71 304-04-34", "08:00 - 22:00", "Sog'liqni saqlash markazi"),
    ("magazin", "Sirdaryo Supermarket", "O'zbekiston", "Sirdaryo viloyati", "Sirdaryo tumani", "Sirdaryo shahar, Supermarket ko'chasi", 40.5142, 71.5213, "+998 71 305-05-35", "08:00 - 23:00", "Keng mahsulot assortimenti"),
]

CATEGORY_EMOJIS = {
    "avtosalon": "🚗",
    "mashina_bozori": "🏎️",
    "zapravka_gaz": "⛽",
    "zapravka_benzin": "🛢️",
    "dorixona": "💊",
    "magazin": "🛒",
}

# ──────────────────────────────────────────────────────────────────────────
# DATABASE MANAGER
# ──────────────────────────────────────────────────────────────────────────

class Database:
    def __init__(self, path: str):
        self.path = path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self):
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("""
            CREATE TABLE IF NOT EXISTS locations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                region TEXT NOT NULL,
                district TEXT NOT NULL,
                address TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                phone TEXT,
                working_hours TEXT,
                description TEXT
            );
        """)
        await self._conn.commit()

        # Seed data check and insert
        async with self._conn.execute("SELECT COUNT(*) as c FROM locations") as cursor:
            row = await cursor.fetchone()
            if row["c"] == 0:
                await self._conn.executemany(
                    "INSERT INTO locations (category, name, country, region, district, address, latitude, longitude, phone, working_hours, description) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    LOCATIONS_DATA
                )
                await self._conn.commit()
                logger.info("Database initialized and locations data loaded successfully.")

    async def close(self):
        if self._conn:
            await self._conn.close()

    async def get_all_locations(self) -> list[aiosqlite.Row]:
        async with self._conn.execute("SELECT * FROM locations") as cursor:
            return await cursor.fetchall()

    async def get_locations_by_category(self, category: str) -> list[aiosqlite.Row]:
        async with self._conn.execute("SELECT * FROM locations WHERE category = ?", (category,)) as cursor:
            return await cursor.fetchall()

    async def get_countries(self, category: str) -> list[str]:
        async with self._conn.execute(
            "SELECT DISTINCT country FROM locations WHERE category = ? ORDER BY country",
            (category,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [r["country"] for r in rows]

    async def get_regions(self, category: str, country: str) -> list[str]:
        async with self._conn.execute(
            "SELECT DISTINCT region FROM locations WHERE category = ? AND country = ? ORDER BY region",
            (category, country)
        ) as cursor:
            rows = await cursor.fetchall()
            return [r["region"] for r in rows]

    async def get_districts(self, category: str, country: str, region: str) -> list[str]:
        async with self._conn.execute(
            "SELECT DISTINCT district FROM locations WHERE category = ? AND country = ? AND region = ? ORDER BY district",
            (category, country, region)
        ) as cursor:
            rows = await cursor.fetchall()
            return [r["district"] for r in rows]

    async def get_locations_by_district(self, category: str, country: str, region: str, district: str) -> list[aiosqlite.Row]:
        async with self._conn.execute(
            "SELECT * FROM locations WHERE category = ? AND country = ? AND region = ? AND district = ?",
            (category, country, region, district)
        ) as cursor:
            return await cursor.fetchall()


# ──────────────────────────────────────────────────────────────────────────
# STATES (FSM)
# ──────────────────────────────────────────────────────────────────────────

class ShowroomStates(StatesGroup):
    waiting_for_country_selection = State()
    waiting_for_region_selection = State()
    waiting_for_district_selection = State()
    waiting_for_district_location = State()


# ──────────────────────────────────────────────────────────────────────────
# KEYBOARDS
# ──────────────────────────────────────────────────────────────────────────

def get_main_menu_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="🚗 Avtosalonlar")
    builder.button(text="🏎️ Mashina bozorlari")
    builder.button(text="⛽ Zapravkalar (Metan/Propan)")
    builder.button(text="🛢️ Benzin zapravkalar")
    builder.button(text="💊 Dorixonalar")
    builder.button(text="🛒 Do'konlar (Magazinlar)")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)


def get_location_share_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📍 Joylashuvni yuborish", request_location=True)
    builder.button(text="⬅️ Orqaga")
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def get_location_inline_kb(location_id: int, lat: float, lon: float) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🗺️ Telegramda ko'rish", callback_data=f"send_loc_{location_id}")
    builder.button(text="🗺️ Google Maps", url=f"https://www.google.com/maps/search/?api=1&query={lat},{lon}")
    builder.adjust(1)
    return builder.as_markup()


# ──────────────────────────────────────────────────────────────────────────
# GEOLOCATION DISTANCE CALCULATION
# ──────────────────────────────────────────────────────────────────────────

def get_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates geodetic distance between two coordinates in kilometers using Haversine formula."""
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


# ──────────────────────────────────────────────────────────────────────────
# TEXT FORMATTER
# ──────────────────────────────────────────────────────────────────────────

def format_location_text(location: aiosqlite.Row, distance: Optional[float] = None) -> str:
    emoji = CATEGORY_EMOJIS.get(location["category"], "📍")
    text = (
        f"{emoji} <b>{location['name']}</b>\n"
        f"🌍 <b>Joylashuv:</b> {location['country']} ➔ {location['region']} ➔ {location['district']}\n"
        f"📍 <b>Manzil:</b> {location['address']}\n"
    )
    if distance is not None:
        text += f"📏 <b>Masofa:</b> {distance:.2f} km\n"

    text += (
        f"📞 <b>Telefon:</b> {location['phone'] or 'Noma\'lum'}\n"
        f"🕒 <b>Ish vaqti:</b> {location['working_hours'] or 'Noma\'lum'}\n"
    )

    if location["description"]:
        text += f"ℹ️ <b>Izoh:</b> {location['description']}\n"

    return text


# ──────────────────────────────────────────────────────────────────────────
# ROUTERS AND HANDLERS
# ──────────────────────────────────────────────────────────────────────────

router = Router()
db: Optional[Database] = None


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    text = (
        f"Assalomu alaykum, <b>{message.from_user.full_name}</b>!\n\n"
        "📍 <b>Lokalizator Bot</b>ga xush kelibsiz.\n"
        "Ushbu bot orqali siz o'zingizga yaqin bo'lgan avtosalon, mashina bozori, gaz/benzin zapravkalari, dorixona va do'konlarni topishingiz mumkin.\n\n"
        "Quyidagilardan qaysi birini qidirmoqchisiz? Kerakli bo'limni tanlang:"
    )
    await message.answer(text, reply_markup=get_main_menu_kb(), parse_mode=ParseMode.HTML)


@router.message(F.text == "⬅️ Orqaga")
async def cmd_back(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bosh menyu:", reply_markup=get_main_menu_kb())


# General categories map
CATEGORY_MAPPING = {
    "🚗 Avtosalonlar": ("avtosalon", "Avtosalon"),
    "🏎️ Mashina bozorlari": ("mashina_bozori", "Mashina bozori"),
    "⛽ Zapravkalar (Metan/Propan)": ("zapravka_gaz", "Metan/Propan zapravka"),
    "🛢️ Benzin zapravkalar": ("zapravka_benzin", "Benzin zapravka"),
    "💊 Dorixonalar": ("dorixona", "Dorixona"),
    "🛒 Do'konlar (Magazinlar)": ("magazin", "Do'kon (Magazin)"),
}


@router.message(F.text.in_(CATEGORY_MAPPING.keys()))
async def cmd_search_category(message: Message, state: FSMContext):
    key = message.text
    db_cat, label = CATEGORY_MAPPING[key]
    await state.clear()
    await state.set_state(ShowroomStates.waiting_for_country_selection)
    await state.update_data(selected_category=db_cat, category_label=label)

    countries = await db.get_countries(db_cat)
    if not countries:
        await message.answer(f"Kechirasiz, {label} toifasida ma'lumotlar topilmadi.", reply_markup=get_main_menu_kb())
        await state.clear()
        return

    builder = InlineKeyboardBuilder()
    for country in countries:
        builder.button(text=country, callback_data=f"cnt_sel_{country}")
    builder.adjust(2)

    await message.answer(
        f"🌍 Qaysi davlat bo'yicha <b>{label}</b>larni qidirmoqchisiz? Tanlang:",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )


# ──────────────────────────────────────────────────────────────────────────
# DYNAMIC BACK NAVIGATION CALLBACK HANDLERS
# ──────────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "back_to_countries")
async def back_to_countries(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    category = data.get("selected_category")
    label = data.get("category_label", "joy")
    if not category:
        await call.message.answer("Xatolik. Boshidan boshlang.", reply_markup=get_main_menu_kb())
        await state.clear()
        await call.answer()
        return

    await state.set_state(ShowroomStates.waiting_for_country_selection)
    countries = await db.get_countries(category)
    builder = InlineKeyboardBuilder()
    for country in countries:
        builder.button(text=country, callback_data=f"cnt_sel_{country}")
    builder.adjust(2)
    await call.message.edit_text(
        f"🌍 Qaysi davlat bo'yicha <b>{label}</b>larni qidirmoqchisiz? Tanlang:",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "back_to_regions")
async def back_to_regions(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    category = data.get("selected_category")
    country = data.get("selected_country")
    label = data.get("category_label", "joy")
    if not category or not country:
        await call.message.answer("Xatolik. Boshidan boshlang.", reply_markup=get_main_menu_kb())
        await state.clear()
        await call.answer()
        return

    await state.set_state(ShowroomStates.waiting_for_region_selection)
    regions = await db.get_regions(category, country)
    builder = InlineKeyboardBuilder()
    for region in regions:
        builder.button(text=region, callback_data=f"reg_sel_{region}")
    builder.button(text="⬅️ Orqaga", callback_data="back_to_countries")
    builder.adjust(2)
    await call.message.edit_text(
        f"🏙️ <b>{country}</b>. Qaysi viloyat/hududda <b>{label}</b>ni tanlaysiz?",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "back_to_districts")
async def back_to_districts(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    category = data.get("selected_category")
    country = data.get("selected_country")
    region = data.get("selected_region")
    label = data.get("category_label", "joy")
    if not all([category, country, region]):
        await call.message.answer("Xatolik. Boshidan boshlang.", reply_markup=get_main_menu_kb())
        await state.clear()
        await call.answer()
        return

    await state.set_state(ShowroomStates.waiting_for_district_selection)
    districts = await db.get_districts(category, country, region)
    builder = InlineKeyboardBuilder()
    for district in districts:
        builder.button(text=district, callback_data=f"dst_sel_{district}")
    builder.button(text="⬅️ Orqaga", callback_data="back_to_regions")
    builder.adjust(2)
    await call.message.edit_text(
        f"📍 <b>{region}</b> (<i>{country}</i>). Qaysi tumandagi <b>{label}</b>ni tanlaysiz?",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


# ──────────────────────────────────────────────────────────────────────────
# HIERARCHICAL SELECTION CALLBACK HANDLERS
# ──────────────────────────────────────────────────────────────────────────

@router.callback_query(ShowroomStates.waiting_for_country_selection, F.data.startswith("cnt_sel_"))
async def select_country(call: CallbackQuery, state: FSMContext):
    country = call.data.split("_")[2]
    await state.update_data(selected_country=country)
    await state.set_state(ShowroomStates.waiting_for_region_selection)

    data = await state.get_data()
    category = data.get("selected_category")
    label = data.get("category_label", "joy")

    regions = await db.get_regions(category, country)
    builder = InlineKeyboardBuilder()
    for region in regions:
        builder.button(text=region, callback_data=f"reg_sel_{region}")
    builder.button(text="⬅️ Orqaga", callback_data="back_to_countries")
    builder.adjust(2)

    await call.message.edit_text(
        f"🏙️ <b>{country}</b> tanlandi. Qaysi viloyat/hududda <b>{label}</b>ni qidirmoqchisiz?",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(ShowroomStates.waiting_for_region_selection, F.data.startswith("reg_sel_"))
async def select_region(call: CallbackQuery, state: FSMContext):
    region = call.data.split("_")[2]
    await state.update_data(selected_region=region)
    await state.set_state(ShowroomStates.waiting_for_district_selection)

    data = await state.get_data()
    category = data.get("selected_category")
    country = data.get("selected_country")
    label = data.get("category_label", "joy")

    districts = await db.get_districts(category, country, region)
    builder = InlineKeyboardBuilder()
    for district in districts:
        builder.button(text=district, callback_data=f"dst_sel_{district}")
    builder.button(text="⬅️ Orqaga", callback_data="back_to_regions")
    builder.adjust(2)

    await call.message.edit_text(
        f"📍 <b>{region}</b> tanlandi. Qaysi tuman/shaharda <b>{label}</b>ni qidirmoqchisiz?",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(ShowroomStates.waiting_for_district_selection, F.data.startswith("dst_sel_"))
async def select_district(call: CallbackQuery, state: FSMContext):
    district = call.data.split("_")[2]
    await state.update_data(selected_district=district)

    data = await state.get_data()
    category = data.get("selected_category")
    country = data.get("selected_country")
    region = data.get("selected_region")
    label = data.get("category_label", "joy")

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📍 Eng yaqinini topish", callback_data="dst_opt_nearest"),
            InlineKeyboardButton(text="🗂️ Barcha ro'yxatni ko'rish", callback_data="dst_opt_all")
        ],
        [
            InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_to_districts")
        ]
    ])

    await call.message.edit_text(
        f"🏢 <b>Joylashuv:</b> {country} ➔ {region} ➔ {district}\nKategoriya: <b>{label}</b>\nQuyidagi amallardan birini tanlang:",
        reply_markup=kb,
        parse_mode=ParseMode.HTML
    )
    await call.answer()


@router.callback_query(F.data == "dst_opt_nearest")
async def process_dst_opt_nearest(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    category = data.get("selected_category")
    country = data.get("selected_country")
    region = data.get("selected_region")
    district = data.get("selected_district")
    label = data.get("category_label", "joy")
    if not all([category, country, region, district]):
        await call.message.answer("Xatolik. Iltimos qayta tanlang.", reply_markup=get_main_menu_kb())
        await state.clear()
        await call.answer()
        return

    locations = await db.get_locations_by_district(category, country, region, district)
    if not locations:
        await call.message.answer(f"Kechirasiz, bu hududda {label}lar topilmadi.", reply_markup=get_main_menu_kb())
        await state.clear()
        await call.answer()
        return

    nearest = locations[0]
    await call.message.delete()
    await call.message.answer(
        f"📍 <b>{district}</b> hududidagi eng yaqin <b>{label}</b>:",
        reply_markup=get_main_menu_kb(),
        parse_mode=ParseMode.HTML
    )
    text = format_location_text(nearest)
    kb = get_location_inline_kb(nearest["id"], nearest["latitude"], nearest["longitude"])
    await call.message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)
    # Lokatsiyani avtomatik yuborish
    await call.message.answer_location(latitude=nearest["latitude"], longitude=nearest["longitude"])
    await state.clear()
    await call.answer()


@router.callback_query(F.data == "dst_opt_all")
async def process_dst_opt_all(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    category = data.get("selected_category")
    country = data.get("selected_country")
    region = data.get("selected_region")
    district = data.get("selected_district")
    label = data.get("category_label", "joy")
    if not all([category, country, region, district]):
        await call.message.answer("Xatolik. Iltimos qayta tanlang.", reply_markup=get_main_menu_kb())
        await state.clear()
        await call.answer()
        return

    locations = await db.get_locations_by_district(category, country, region, district)
    if not locations:
        await call.message.answer(f"Kechirasiz, bu hududda {label}lar topilmadi.", reply_markup=get_main_menu_kb())
        await state.clear()
        await call.answer()
        return

    await call.message.delete()
    await call.message.answer(f"🗂️ <b>{district}</b> hududidagi {label}lar ro'yxati:", parse_mode=ParseMode.HTML)
    for s in locations:
        text = format_location_text(s)
        kb = get_location_inline_kb(s["id"], s["latitude"], s["longitude"])
        await call.message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)

    await state.clear()
    await call.answer()


# ──────────────────────────────────────────────────────────────────────────
# TELEGRAM LOCATION SENDER CALLBACK
# ──────────────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("send_loc_"))
async def process_send_loc(call: CallbackQuery):
    location_id = int(call.data.split("_")[2])
    async with db._conn.execute("SELECT * FROM locations WHERE id = ?", (location_id,)) as cursor:
        l = await cursor.fetchone()
        if l:
            # Replaced reply_location with answer_location for safe location delivery
            await call.message.answer_location(latitude=l["latitude"], longitude=l["longitude"])
        else:
            await call.answer("Joylashuv topilmadi.", show_alert=True)
    await call.answer()


# ──────────────────────────────────────────────────────────────────────────
# LOCATION SHARED HANDLER
# ──────────────────────────────────────────────────────────────────────────

@router.message(F.location)
async def handle_location(message: Message, state: FSMContext):
    current_state = await state.get_state()
    user_lat = message.location.latitude
    user_lon = message.location.longitude

    if current_state == ShowroomStates.waiting_for_district_location:
        data = await state.get_data()
        category = data.get("selected_category")
        country = data.get("selected_country")
        region = data.get("selected_region")
        district = data.get("selected_district")
        label = data.get("category_label", "joy")
        if not all([category, country, region, district]):
            await message.answer("Xatolik. Boshidan boshlang.", reply_markup=get_main_menu_kb())
            await state.clear()
            return

        locations = await db.get_locations_by_district(category, country, region, district)
        if not locations:
            await message.answer(f"Ushbu hududda {label}lar topilmadi.", reply_markup=get_main_menu_kb())
            await state.clear()
            return

        results = []
        for l in locations:
            dist = get_distance(user_lat, user_lon, l["latitude"], l["longitude"])
            results.append((l, dist))

        results.sort(key=lambda x: x[1])

        nearest, dist = results[0]
        await message.answer(f"📍 <b>{district}</b> hududida sizga eng yaqin bo'lgan {label}:", reply_markup=get_main_menu_kb(), parse_mode=ParseMode.HTML)
        text = format_location_text(nearest, dist)
        kb = get_location_inline_kb(nearest["id"], nearest["latitude"], nearest["longitude"])
        await message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)
        await state.clear()

    else:
        # Fallback when location is shared without a specific FSM state prompt: find top 3 nearest locations overall
        locations = await db.get_all_locations()
        results = []
        for l in locations:
            dist = get_distance(user_lat, user_lon, l["latitude"], l["longitude"])
            results.append((l, dist))

        results.sort(key=lambda x: x[1])

        await message.answer("📍 <b>Sizga eng yaqin bo'lgan 3 ta joy (barcha toifalar bo'yicha):</b>", reply_markup=get_main_menu_kb(), parse_mode=ParseMode.HTML)
        for l, dist in results[:3]:
            text = format_location_text(l, dist)
            kb = get_location_inline_kb(l["id"], l["latitude"], l["longitude"])
            await message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)
        await state.clear()


# ──────────────────────────────────────────────────────────────────────────
# MAIN RUNNER
# ──────────────────────────────────────────────────────────────────────────

async def main():
    global db
    db = Database(DB_PATH)
    await db.connect()

    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    logger.info("Bot is starting...")
    try:
        await dp.start_polling(bot)
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")