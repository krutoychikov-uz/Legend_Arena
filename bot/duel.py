import html
import time
from datetime import datetime, timezone

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.database import AsyncSessionLocal
from app.models import BattleLog, Player, PlayerCard, TeamSlot
from app.services.battle import simulate_duel
from app.services.progression import apply_xp_and_level_up

router = Router()

DAILY_LIMIT = 5          # mukofotli duellar soni
WIN_COINS, WIN_XP = 50, 30
TTL = 300                # chaqiruv 5 daqiqa amal qiladi
done: set[tuple[int, int]] = set()


async def load(db, telegram_id: int):
    res = await db.execute(select(Player).where(Player.telegram_id == telegram_id))
    player = res.scalar_one_or_none()
    if player is None:
        return None, []
    res = await db.execute(
        select(TeamSlot)
        .where(TeamSlot.player_id == player.id)
        .options(selectinload(TeamSlot.player_card).selectinload(PlayerCard.hero))
        .order_by(TeamSlot.slot_index)
    )
    return player, [(s.slot_index, s.player_card, s.player_card.hero) for s in res.scalars()]


async def duels_today(db, player_id: int) -> int:
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    res = await db.execute(
        select(func.count(BattleLog.id)).where(
            BattleLog.player_id == player_id,
            BattleLog.opponent_code == "duel",
            BattleLog.created_at >= start,
        )
    )
    return res.scalar_one()


@router.message(Command("duel"))
async def challenge(message: Message) -> None:
    if message.chat.type == "private":
        await message.answer("⚔️ Duel faqat guruhda ishlaydi.")
        return
    reply = message.reply_to_message
    a, b = message.from_user, reply.from_user if reply else None
    if b is None or b.is_bot or a.is_bot or a.id == b.id:
        await message.reply("Raqibingizning xabariga javob qilib /duel yozing.")
        return
    async with AsyncSessionLocal() as db:
        for user in (a, b):
            _, team = await load(db, user.id)
            if not team:
                await message.reply(
                    f"{user.first_name} avval botga shaxsiy chatda /start yuborib, "
                    "o‘yinni ochishi va jamoa tuzishi kerak."
                )
                return
    data = f"{a.id}:{b.id}:{int(time.time())}"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Qabul qilish", callback_data=f"duel:y:{data}"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"duel:n:{data}"),
    ]])
    await message.answer(
        f"⚔️ <b>{html.escape(a.first_name)}</b> "
        f"<a href=\"tg://user?id={b.id}\">{html.escape(b.first_name)}</a>ni duelga chaqirdi!",
        parse_mode="HTML",
        reply_markup=keyboard,
    )


@router.callback_query(F.data.startswith("duel:"))
async def answer(call: CallbackQuery) -> None:
    _, choice, a_id, b_id, ts = call.data.split(":")
    a_id, b_id = int(a_id), int(b_id)
    if call.from_user.id != b_id:
        await call.answer("Bu chaqiruv sizga emas.", show_alert=True)
        return
    key = (call.message.chat.id, call.message.message_id)
    if key in done:
        await call.answer()
        return
    done.add(key)
    await call.answer()

    if time.time() - int(ts) > TTL:
        await call.message.edit_text("⌛ Chaqiruv muddati tugadi.")
        return
    if choice == "n":
        await call.message.edit_text("❌ Duel rad etildi.")
        return

    async with AsyncSessionLocal() as db:
        pa, team_a = await load(db, a_id)
        pb, team_b = await load(db, b_id)
        if not team_a or not team_b:
            await call.message.edit_text("Jamoa topilmadi, duel bekor qilindi.")
            return
        a_won, rounds = simulate_duel(team_a, team_b)
        winner, loser = (pa, pb) if a_won else (pb, pa)

        rewarded = (await duels_today(db, pa.id) < DAILY_LIMIT
                    and await duels_today(db, pb.id) < DAILY_LIMIT)
        if rewarded:
            for player, other in ((winner, loser), (loser, winner)):
                won = player is winner
                player.battles_played += 1
                coins, xp = (WIN_COINS, WIN_XP) if won else (0, 0)
                if won:
                    player.wins += 1
                    player.coins += coins
                    apply_xp_and_level_up(player, xp)
                db.add(BattleLog(
                    player_id=player.id, opponent_code="duel",
                    opponent_name=other.display_name[:80], won=won, rounds=rounds,
                    xp_earned=xp, coins_earned=coins,
                ))
            await db.commit()

        prize = (f"Mukofot: +{WIN_COINS} tanga, +{WIN_XP} XP" if rewarded
                 else "Kunlik limit tugagan, mukofot yo‘q.")
        await call.message.edit_text(
            f"🏆 <b>{html.escape(winner.display_name)}</b> "
            f"{html.escape(loser.display_name)} ustidan g‘alaba qozondi!\n"
            f"Raundlar: {rounds}\n{prize}",
            parse_mode="HTML",
        )
