import asyncio
import html
import logging
from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)
from app.config import get_settings
from app.database import AsyncSessionLocal
from app.services.referral import remember_invite, share_url
from bot.duel import router as duel_router
from bot.shop import router as shop_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("legend_arena_bot")

settings = get_settings()
dp = Dispatcher()
dp.include_router(duel_router)
dp.include_router(shop_router)


def build_launch_keyboard(message: Message) -> InlineKeyboardMarkup | None:
    # web_app tugmasi faqat shaxsiy chatda ishlaydi
    if message.chat.type != "private":
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⚔️ O‘yinni boshlash",
                    web_app=WebAppInfo(url=settings.WEBAPP_URL),
                )
            ],
            [
                InlineKeyboardButton(
                    text="👥 Do‘stni taklif qilish",
                    url=share_url(message.chat.id),
                )
            ],
        ]
    )


@dp.message(CommandStart())
async def handle_start(message: Message, command: CommandObject) -> None:
    if message.chat.type == "private" and message.from_user:
        try:
            async with AsyncSessionLocal() as db:
                await remember_invite(db, message.from_user.id, command.args)
        except Exception:
            logger.exception("Referral saqlanmadi")
    user_name = message.from_user.first_name if message.from_user else "Guardian"
    text = (
        f"⚡ <b>LEGEND ARENA</b>ga xush kelibsiz, {html.escape(user_name)}!\n\n"
        "3 qahramonli jamoa tuzing, Aether kapsulalaridan 1★–5★ qahramonlar oling, "
        "kunlik topshiriqlarni bajaring va reytingda yuqoriga chiqing.\n\n"
        "Arenaga kirish uchun pastdagi tugmani bosing:"
    )
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=build_launch_keyboard(message),
    )


@dp.message(Command("arena"))
async def handle_arena(message: Message) -> None:
    await message.answer(
        "🌌 Jangga tayyormisiz? <b>LEGEND ARENA</b>ni oching:",
        parse_mode="HTML",
        reply_markup=build_launch_keyboard(message),
    )


@dp.message(Command("help"))
async def handle_help(message: Message) -> None:
    await message.answer(
        "<b>LEGEND ARENA buyruqlari</b>\n"
        "/start — Boshlash\n"
        "/arena — O‘yinni ochish\n"
        "/duel — Guruhda xabarga javob qilib duelga chaqirish\n"
        "/paysupport — To‘lov bo‘yicha yordam\n"
        "/terms — Do‘kon shartlari\n"
        "/help — Yordam",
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
                        text="O‘ynash",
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

