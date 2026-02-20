import asyncio
from datetime import datetime

import requests
from requests.exceptions import RequestException

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from config import TOKEN

API_V5 = "https://api.spacexdata.com/v5"
API_V4 = "https://api.spacexdata.com/v4"

bot = Bot(token=TOKEN)
dp = Dispatcher()


def api_get(base, path):
    r = requests.get(f"{base}{path}", timeout=20)
    r.raise_for_status()
    return r.json()


def fmt_dt(utc_str):
    try:
        dt = datetime.fromisoformat(utc_str.replace("Z", "+00:00"))
        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return utc_str


def launch_card(launch, rocket_name=None):
    name = launch.get("name", "—")
    date = fmt_dt(launch.get("date_utc", "—"))
    success = launch.get("success")

    if success is True:
        status = "Успешный запуск ✅"
    elif success is False:
        status = "Неудачный запуск ❌"
    else:
        status = "Запуск ещё не состоялся 🚀"

    return (
        f"🚀 {name}\n\n"
        f"📅 Дата: {date}\n"
        f"🛰 Ракета: {rocket_name or '—'}\n"
        f"📊 Статус: {status}"
    )


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я бот SpaceX 🚀\n\n"
        "Команды:\n"
        "/next — следующий запуск\n"
        "/latest — последний запуск\n"
        "/failed — неудачные запуски\n"
        "/company — информация о компании\n"
        "/rocket <название> — информация о ракете\n"
        "/rockets - список ракет"

    )
@dp.message(Command("rockets"))
async def rockets_list(message: Message):
    try:
        rockets = api_get(API_V4, "/rockets")
        names = "\n".join(f"• {r.get('name','—')}" for r in rockets)
        await message.answer("Ракеты:\n\n" + names)
    except Exception as e:
        await message.answer(f"Ошибка /rockets: {type(e).__name__}: {e}")

@dp.message(Command("latest"))
async def latest_launch(message: Message):
    try:
        launch = api_get(API_V5, "/launches/latest")
        rockets = api_get(API_V4, "/rockets")

        rocket_name = next(
            (r["name"] for r in rockets if r["id"] == launch["rocket"]),
            None
        )

        await message.answer(launch_card(launch, rocket_name))

    except RequestException as e:
        await message.answer(f"Ошибка SpaceX API: {e}")


@dp.message(Command("next"))
async def next_launch(message: Message):
    try:
        launch = api_get(API_V5, "/launches/next")
        rockets = api_get(API_V4, "/rockets")

        rocket_name = next(
            (r["name"] for r in rockets if r["id"] == launch["rocket"]),
            None
        )

        await message.answer(launch_card(launch, rocket_name))

    except RequestException as e:
        await message.answer(f"Ошибка SpaceX API: {e}")


@dp.message(Command("failed"))
async def failed_launches(message: Message):
    try:
        launches = api_get(API_V5, "/launches")
        failed = [
            l for l in launches
            if l.get("upcoming") is False and l.get("success") is False
        ]

        failed.sort(key=lambda x: x.get("date_utc", ""), reverse=True)

        text = "\n".join(
            f"❌ {l['name']} — {fmt_dt(l['date_utc'])}"
            for l in failed[:5]
        )

        await message.answer("Последние неудачные запуски:\n\n" + text)

    except RequestException as e:
        await message.answer(f"Ошибка SpaceX API: {e}")


@dp.message(Command("company"))
async def company_info(message: Message):
    try:
        data = api_get(API_V4, "/company")

        await message.answer(
            f"🏢 SpaceX\n\n"
            f"👨 Основатель: {data.get('founder')}\n"
            f"📅 Основана: {data.get('founded')}\n"
            f"👥 Сотрудников: {data.get('employees')}\n"
            f"💰 Оценка: {data.get('valuation')}$\n\n"
            f"{data.get('summary')}"
        )

    except RequestException as e:
        await message.answer(f"Ошибка SpaceX API: {e}")


@dp.message(Command("rocket"))
async def rocket_info(message: Message):
    try:
        text = (message.text or "").strip()

        # поддержка /rocket@BotName falcon 9
        first, *rest = text.split(maxsplit=1)
        query = rest[0].strip().lower() if rest else ""

        if not query:
            await message.answer("Напиши так: /rocket falcon 9")
            return

        rockets = api_get(API_V4, "/rockets")  # список ракет v4

        # пробуем найти по вхождению
        match = None
        for r in rockets:
            name = (r.get("name") or "").lower()
            if query in name:
                match = r
                break

        if not match:
            available = ", ".join(r.get("name", "—") for r in rockets)
            await message.answer(
                "Ракета не найдена 😿\n"
                f"Доступные варианты: {available}\n"
                "Пример: /rocket falcon 9"
            )
            return

        await message.answer(
            f"🚀 {match.get('name','—')}\n\n"
            f"🌍 Страна: {match.get('country','—')}\n"
            f"🏢 Компания: {match.get('company','—')}\n"
            f"♻ Повторное использование: {'Да' if match.get('reusable') else 'Нет'}\n\n"
            f"{match.get('description','Описание отсутствует.')}"
        )

    except Exception as e:
        # чтобы бот НЕ молчал даже при неожиданных ошибках
        await message.answer(f"Ошибка в команде /rocket: {type(e).__name__}: {e}")

@dp.message(Command("rockets"))
async def rockets_list(message: Message):
    try:
        rockets = api_get(API_V4, "/rockets")
        names = "\n".join(f"• {r.get('name','—')}" for r in rockets)
        await message.answer("Доступные ракеты:\n\n" + names)
    except Exception as e:
        await message.answer(f"Ошибка /rockets: {type(e).__name__}: {e}")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())