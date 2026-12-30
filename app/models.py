from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    xp: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    coins: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    wins: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    battles_played: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    cards: Mapped[list["PlayerCard"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )
    team_slots: Mapped[list["TeamSlot"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )
    missions: Mapped[list["MissionProgress"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )
    battle_logs: Mapped[list["BattleLog"]] = relationship(
        back_populates="player", cascade="all, delete-orphan"
    )


class Hero(Base):
    __tablename__ = "heroes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    element: Mapped[str] = mapped_column(String(32), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    rarity: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 to 5 stars
    base_attack: Mapped[int] = mapped_column(Integer, nullable=False)
    base_defense: Mapped[int] = mapped_column(Integer, nullable=False)
    base_speed: Mapped[int] = mapped_column(Integer, nullable=False)
    ability_name: Mapped[str] = mapped_column(String(80), nullable=False)
    ability_desc: Mapped[str] = mapped_column(Text, nullable=False)
    accent_color: Mapped[str] = mapped_column(String(16), nullable=False)
    lore: Mapped[str] = mapped_column(Text, nullable=False)


class PlayerCard(Base):
    __tablename__ = "player_cards"
    __table_args__ = (
        UniqueConstraint("player_id", "hero_id", name="uq_player_hero"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="CASCADE"), index=True, nullable=False
    )
    hero_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("heroes.id", ondelete="CASCADE"), nullable=False
    )
    copies: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    card_level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    acquired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    player: Mapped["Player"] = relationship(back_populates="cards")
    hero: Mapped["Hero"] = relationship()


class TeamSlot(Base):
    __tablename__ = "team_slots"
    __table_args__ = (
        UniqueConstraint("player_id", "slot_index", name="uq_player_slot"),
        UniqueConstraint("player_id", "player_card_id", name="uq_player_card_slot"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="CASCADE"), index=True, nullable=False
    )
    slot_index: Mapped[int] = mapped_column(Integer, nullable=False)  # 1, 2, 3
    player_card_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("player_cards.id", ondelete="CASCADE"), nullable=False
    )

    player: Mapped["Player"] = relationship(back_populates="team_slots")
    player_card: Mapped["PlayerCard"] = relationship()


class MissionProgress(Base):
    __tablename__ = "mission_progress"
    __table_args__ = (
        UniqueConstraint("player_id", "mission_code", "mission_date", name="uq_player_mission_day"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="CASCADE"), index=True, nullable=False
    )
    mission_code: Mapped[str] = mapped_column(String(64), nullable=False)
    mission_date: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # YYYY-MM-DD
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    target: Mapped[int] = mapped_column(Integer, nullable=False)
    claimed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    player: Mapped["Player"] = relationship(back_populates="missions")


class BattleLog(Base):
    __tablename__ = "battle_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="CASCADE"), index=True, nullable=False
    )
    opponent_code: Mapped[str] = mapped_column(String(64), nullable=False)
    opponent_name: Mapped[str] = mapped_column(String(80), nullable=False)
    won: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rounds: Mapped[int] = mapped_column(Integer, nullable=False)
    xp_earned: Mapped[int] = mapped_column(Integer, nullable=False)
    coins_earned: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    player: Mapped["Player"] = relationship(back_populates="battle_logs")


class WorldReward(Base):
    __tablename__ = "world_rewards"
    __table_args__ = (UniqueConstraint("player_id", "world_id", name="uq_player_world"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    world_id: Mapped[str] = mapped_column(String(32), nullable=False)


class GachaPity(Base):
    __tablename__ = "gacha_pity"

    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), primary_key=True)
    pulls: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    target: Mapped[int] = mapped_column(Integer, nullable=False)


class FreeCapsule(Base):
    __tablename__ = "free_capsules"

    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), primary_key=True)
    stock: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    last_refill: Mapped[int] = mapped_column(Integer, nullable=False)


class Referral(Base):
    __tablename__ = "referrals"

    invitee_telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    inviter_telegram_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    rewarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class WeeklyReward(Base):
    __tablename__ = "weekly_rewards"
    __table_args__ = (UniqueConstraint("player_id", "week"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True)
    week: Mapped[str] = mapped_column(String(10), nullable=False)


class PlayerCustom(Base):
    __tablename__ = "player_custom"

    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), primary_key=True)
    nickname: Mapped[str | None] = mapped_column(String(20), nullable=True)
    avatar: Mapped[str | None] = mapped_column(Text, nullable=True)
    name_changes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class StarPayment(Base):
    __tablename__ = "star_payments"

    charge_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), nullable=False, index=True)
    stars: Mapped[int] = mapped_column(Integer, nullable=False)
    coins: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
