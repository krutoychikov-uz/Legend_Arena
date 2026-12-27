import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)
from app.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("legend_arena_bot")

settings = get_settings()
dp = Dispatcher()


def build_launch_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⚔️ Launch LEGEND ARENA",
                    web_app=WebAppInfo(url=settings.WEBAPP_URL),
                )
            ]
        ]
    )


@dp.message(CommandStart())
async def handle_start(message: Message) -> None:
    user_name = message.from_user.first_name if message.from_user else "Guardian"
    text = (
        f"⚡ Welcome to <b>LEGEND ARENA</b>, {user_name}!\n\n"
        "Assemble your 3-hero anime squad, open Aether Capsules for 1★–5★ Guardians, "
        "complete daily missions, and climb the Neo-Aetheris Leaderboard.\n\n"
        "Tap below to enter the Arena:"
    )
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=build_launch_keyboard(),
    )


@dp.message(Command("arena"))
async def handle_arena(message: Message) -> None:
    await message.answer(
        "🌌 Ready for combat? Launch <b>LEGEND ARENA</b> below:",
        parse_mode="HTML",
        reply_markup=build_launch_keyboard(),
    )


@dp.message(Command("help"))
async def handle_help(message: Message) -> None:
    await message.answer(
        "<b>LEGEND ARENA Commands</b>\n"
        "/start — Welcome & Mini App launcher\n"
        "/arena — Open the Mini App\n"
        "/help — Show instructions",
        parse_mode="HTML",
    )

async def run_bot() -> None:
    if not settings.BOT_TOKEN or settings.BOT_TOKEN == "DEV_BOT_TOKEN":
        raise RuntimeError("Please set a valid BOT_TOKEN.")

    async with Bot(token=settings.BOT_TOKEN) as bot:
        if settings.WEBAPP_URL.startswith("https://"):
            try:
                await bot.set_chat_menu_button(
                    menu_button=MenuButtonWebApp(
                        text="Play Arena",
                        web_app=WebAppInfo(url=settings.WEBAPP_URL),
                    )
                )
                logger.info("Configured WebApp menu button -> %s", settings.WEBAPP_URL)
            except Exception as exc:
                logger.warning("Could not set menu button automatically: %s", exc)

        logger.info("Starting LEGEND ARENA Telegram bot...")
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(run_bot())

