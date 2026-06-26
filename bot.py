import asyncio # Инструмент для асинхронности чтобы бот мог обрабатывать сразу многих клиентов
import logging # Журнал событий куда бот записывает все свои действия и ошибки если они есть
import aiohttp # Это инструмент благодаря которому бот умеет переходить по ссылкам в интернете и брать оттуда данные
import os # Встроенный модуль для работы с операционной системой
from dotenv import load_dotenv # Инструмент для загрузки переменных из .env

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Загружаем данные из файла .env в память
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN: # Проверка есть токен или нет
    exit("Ошибка: Токен бота не найден! Проверьте файл .env")

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher() # Диспетчер сортирует новое сообщение от пользователя по функциям

# Создаем клавиатуру с двумя кнопками
main_kb = ReplyKeyboardMarkup(
    keyboard=[ # Это список в котором мы создаем внутренние списки рядов
        [KeyboardButton(text="💵 Фиатные валюты")],
        [KeyboardButton(text="🪙 Криптовалюты")]
    ],
    resize_keyboard=True,
    input_field_placeholder="Выберите категорию..."
)

# Асинхронная функция для получения данных из url
async def fetch_data(url: str):
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, timeout=10, ssl=False) as response: # Переходим по указанному в параметрах url
                if response.status == 200: # Если получится зайти на сайт по url то возвращаем ответ в виде json
                    return await response.json(content_type=None)
        except Exception as e: # Если по url зайти не получится выводим текст в журнал событий
            logging.error(f"Ошибка запроса к {url}: {e}")
    return None

# Хэндлеры

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        f"Привет, <b>{message.from_user.first_name}</b>! 👋\n\n"
        "Я бот для получения актуальных курсов валют и криптовалют.\n"
        "Воспользуйся кнопками ниже, чтобы получить данные.",
        reply_markup=main_kb
    )

@dp.message(F.text == "💵 Фиатные валюты")
async def get_fiat(message: types.Message): # Парсинг курсов обычных валют
    msg = await message.answer("⏳ Получаю свежие данные ЦБ РФ...")
    
    url = "https://www.cbr-xml-daily.ru/daily_json.js"# url бесплатного неофициального API ЦБ РФ
    data = await fetch_data(url)

    if data and "Valute" in data:
        usd = data["Valute"]["USD"]["Value"]
        eur = data["Valute"]["EUR"]["Value"]
        cny = data["Valute"]["CNY"]["Value"]
        gbp = data["Valute"]["GBP"]["Value"]

        text = (
            "🏦 <b>Официальные курсы валют (ЦБ РФ):</b>\n\n"
            f"🇺🇸 USD: <code>{usd:.2f} ₽</code>\n"
            f"🇪🇺 EUR: <code>{eur:.2f} ₽</code>\n"
            f"🇨🇳 CNY: <code>{cny:.2f} ₽</code>\n"
            f"🇬🇧 GBP: <code>{gbp:.2f} ₽</code>"
        )
    else:
        text = "❌ Произошла ошибка при получении данных о валютах. Попробуйте позже."

    # Редактируем сообщение с "загрузкой" на итоговый результат
    await msg.edit_text(text)

@dp.message(F.text == "🪙 Криптовалюты")
async def get_crypto(message: types.Message): # Парсинг курсов криптовалют
    msg = await message.answer("⏳ Связываюсь с криптобиржей...")
    
    # Список торговых пар на Binance для парсинга
    symbols = ["BTCUSDT", "ETHUSDT", "TONUSDT", "SOLUSDT", "BNBUSDT"]
    text = "📈 <b>Актуальные курсы криптовалют:</b>\n\n"

    async with aiohttp.ClientSession() as session:
        for symbol in symbols:
            url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
            try:
                async with session.get(url, timeout=5) as response:
                    if response.status == 200:
                        data = await response.json()
                        price = float(data["price"])
                        # Форматируем название: убираем 'USDT' (например, BTCUSDT -> BTC)
                        coin = symbol.replace("USDT", "")
                        # Форматируем цену с запятыми для тысяч (например: 65,000.50)
                        text += f"💎 {coin}: <code>${price:,.2f}</code>\n"
                    else:
                        text += f"❌ <i>Ошибка загрузки {symbol}</i>\n"
            except Exception:
                text += f"❌ <i>Таймаут {symbol}</i>\n"

    await msg.edit_text(text)

# Запуск бота
async def main():
    # Настраиваем логирование чтобы видеть ошибки и статусы в консоли
    logging.basicConfig(level=logging.INFO)
    print("Бот успешно запущен! Нажмите Ctrl+C для остановки.")
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен пользователем.")