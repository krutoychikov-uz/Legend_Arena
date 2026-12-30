import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import Player, PlayerCustom
from app.seed import grant_starter_pack
from app.services.missions import ensure_daily_missions
from app.services.referral import reward_referral


@dataclass
class TelegramUser:
    telegram_id: int
    username: str
    display_name: str
    dev_mode: bool = False


def verify_telegram_init_data(init_data: str, bot_token: str, max_age_seconds: int) -> TelegramUser:
    """
    Cryptographically verify Telegram Mini App initData using HMAC-SHA256
    as specified in https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    """
    if not init_data or not bot_token or bot_token == "DEV_BOT_TOKEN":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kirishda xatolik. Botga /start yuboring va o‘yinni qayta oching.",
        )

    parsed_pairs = parse_qsl(init_data, keep_blank_values=True)
    data_dict = dict(parsed_pairs)

    received_hash = data_dict.pop("hash", None)
    if not received_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Telegram initData hash.",
        )

    auth_date_raw = data_dict.get("auth_date")
    if not auth_date_raw or not auth_date_raw.isdigit():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid auth_date in initData.",
        )

    auth_date = int(auth_date_raw)
    now = int(time.time())
    if auth_date > now + 60 or (now - auth_date) > max_age_seconds:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Telegram initData session has expired. Please reopen the Mini App.",
        )

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(data_dict.items()))
    secret_key = hmac.new(
        key=b"WebAppData",
        msg=bot_token.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    expected_hash = hmac.new(
        key=secret_key,
        msg=data_check_string.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Telegram initData signature verification failed.",
        )

    user_raw = data_dict.get("user")
    if not user_raw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing user payload in Telegram initData.",
        )

    try:
        user_obj = json.loads(user_raw)
        tg_id = int(user_obj["id"])
    except (ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed user payload in Telegram initData.",
        )

    first_name = (user_obj.get("first_name") or "").strip()
    last_name = (user_obj.get("last_name") or "").strip()
    username = (user_obj.get("username") or "").strip()
    display_name = " ".join(p for p in [first_name, last_name] if p).strip() or username or f"Guardian_{tg_id}"
    clean_username = username or f"guardian_{tg_id}"

    return TelegramUser(
        telegram_id=tg_id,
        username=clean_username[:64],
        display_name=display_name[:128],
        dev_mode=False,
    )


async def get_current_player(
    db: AsyncSession = Depends(get_db),
    x_telegram_init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data"),
    x_dev_user_id: str | None = Header(default=None, alias="X-Dev-User-Id"),
) -> tuple[Player, bool]:
    settings = get_settings()

    if x_telegram_init_data:
        tg_user = verify_telegram_init_data(
            init_data=x_telegram_init_data,
            bot_token=settings.BOT_TOKEN,
            max_age_seconds=settings.INIT_DATA_MAX_AGE_SECONDS,
        )
    elif settings.ALLOW_DEV_AUTH:
        dev_id = 100001
        if x_dev_user_id and x_dev_user_id.isdigit():
            dev_id = int(x_dev_user_id)
        tg_user = TelegramUser(
            telegram_id=dev_id,
            username=f"dev_guardian_{dev_id}",
            display_name=f"Guardian #{dev_id}",
            dev_mode=True,
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Open this app inside Telegram to authenticate.",
        )

    result = await db.execute(select(Player).where(Player.telegram_id == tg_user.telegram_id))
    player = result.scalar_one_or_none()

    if player is None:
        player = Player(
            telegram_id=tg_user.telegram_id,
            username=tg_user.username,
            display_name=tg_user.display_name,
            level=1,
            xp=0,
            coins=300,
        )
        db.add(player)
        await db.flush()
        await grant_starter_pack(db, player.id)
        await ensure_daily_missions(db, player.id)
        await reward_referral(db, player)
        await db.commit()
        await db.refresh(player)
    else:
        changed = False
        if player.username != tg_user.username:
            player.username = tg_user.username
            changed = True
        custom = await db.get(PlayerCustom, player.id)
        if not (custom and custom.nickname) and player.display_name != tg_user.display_name:
            player.display_name = tg_user.display_name
            changed = True
        await ensure_daily_missions(db, player.id)
        if changed:
            await db.commit()
            await db.refresh(player)

    return player, tg_user.dev_mode
