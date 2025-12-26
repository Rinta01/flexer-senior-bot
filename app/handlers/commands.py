from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()


@router.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "Я — <b>Флексер старший</b>.\n" "Раз в неделю я выбираю дежурного для мероприятий."
    )


@router.message(Command("who"))
async def who(message: Message):
    # пока заглушка
    await message.answer("Дежурный недели ещё не выбран.")
