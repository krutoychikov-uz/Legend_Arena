import asyncio
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message, PreCheckoutQuery

from app.services.shop import PACKS, SUPPORT, credit, parse_payload

router = Router()
logger = logging.getLogger("legend_arena_shop")


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    parsed = parse_payload(query.invoice_payload)
    ok = bool(parsed) and query.currency == "XTR" and query.total_amount == PACKS[parsed[0]][0]
    await query.answer(ok=ok, error_message=None if ok else "Mahsulot o‘zgargan. Do‘konni qayta oching.")


@router.message(F.successful_payment)
async def paid(message: Message) -> None:
    payment = message.successful_payment
    charge_id = payment.telegram_payment_charge_id
    parsed = parse_payload(payment.invoice_payload)
    for attempt in range(3):
        try:
            if parsed and await credit(charge_id, *parsed):
                await message.answer(f"✅ To‘lov qabul qilindi: +{PACKS[parsed[0]][1]} tanga.")
            return
        except Exception:
            logger.exception("To'lov hisoblanmadi: %s %s", charge_id, payment.invoice_payload)
            await asyncio.sleep(2 * (attempt + 1))
    await message.answer(f"To‘lov qabul qilindi, lekin tanga qo‘shilmadi. {SUPPORT} ga yozing.\nID: {charge_id}")


@router.message(Command("paysupport"))
async def pay_support(message: Message) -> None:
    await message.answer(f"To‘lov bo‘yicha yordam: {SUPPORT}\nXabarga sana va to‘lov miqdorini qo‘shing.")


@router.message(Command("terms"))
async def terms(message: Message) -> None:
    await message.answer(
        "LEGEND ARENA do‘koni shartlari:\n"
        "• Tanga faqat o‘yin ichida ishlatiladi, pulga almashtirilmaydi.\n"
        "• Kapsuladan qahramon tasodifiy tushadi; ehtimollar do‘konda ko‘rsatilgan.\n"
        "• Tanga qo‘shilmasa yoki xato to‘lov bo‘lsa, yulduzlar qaytarilishi mumkin: /paysupport\n"
        "• Telegram yordam xizmati bu xaridlar bo‘yicha yordam bermaydi."
    )
