from datetime import datetime
from pydantic import BaseModel, Field


class HeroOut(BaseModel):
    id: int
    code: str
    name: str
    title: str
    element: str
    role: str
    rarity: int
    base_attack: int
    base_defense: int
    base_speed: int
    ability_name: str
    ability_desc: str
    accent_color: str
    lore: str


class PlayerCardOut(BaseModel):
    card_id: int
    copies: int
    card_level: int
    attack: int
    defense: int
    speed: int
    power: int
    slot_index: int | None = None
    hero: HeroOut


class TeamSlotOut(BaseModel):
    slot_index: int
    card: PlayerCardOut


class TeamUpdateIn(BaseModel):
    card_ids: list[int] = Field(..., min_length=1, max_length=3)


class BattleLogSummaryOut(BaseModel):
    id: int
    opponent_name: str
    won: bool
    rounds: int
    xp_earned: int
    coins_earned: int
    created_at: datetime


class PlayerProfileOut(BaseModel):
    id: int
    telegram_id: int
    username: str
    display_name: str
    avatar: str | None = None
    name_price: int = 0
    level: int
    xp: int
    xp_to_next: int
    coins: int
    wins: int
    battles_played: int
    owned_heroes_count: int
    total_heroes_count: int
    squad_power: int
    team: list[TeamSlotOut]
    recent_battles: list[BattleLogSummaryOut]
    dev_mode: bool = False


class CapsuleOpenIn(BaseModel):
    world_id: str = "origin"
    capsule_type: str = Field(..., pattern="^(free|standard|ten)$")


class CapsuleResultOut(BaseModel):
    is_duplicate: bool
    bonus_coins: int
    card: PlayerCardOut


class CapsuleOpenOut(BaseModel):
    capsule_type: str
    cost: int
    is_duplicate: bool
    bonus_coins: int
    bonus_xp: int
    coins_remaining: int
    level: int
    xp: int
    xp_to_next: int
    leveled_up: bool
    card: PlayerCardOut
    results: list[CapsuleResultOut]


class TrainingTierOut(BaseModel):
    code: str
    name: str
    subtitle: str
    recommended_power: int
    reward_coins: int
    reward_xp: int
    enemies: list[dict]


class BattleStartIn(BaseModel):
    tier_code: str = Field(..., pattern="^(tier_1|tier_2|tier_3)$")


class BattleEventOut(BaseModel):
    round: int
    actor_side: str  # "player" | "enemy"
    actor_name: str
    target_side: str
    target_name: str
    damage: int
    is_crit: bool
    is_ability: bool
    ability_name: str | None = None
    target_hp_after: int
    target_max_hp: int
    message: str


class BattleResultOut(BaseModel):
    won: bool
    tier_name: str
    rounds: int
    xp_earned: int
    coins_earned: int
    leveled_up: bool
    new_level: int
    new_xp: int
    xp_to_next: int
    new_coins: int
    player_units: list[dict]
    enemy_units: list[dict]
    events: list[BattleEventOut]


class MissionOut(BaseModel):
    code: str
    title: str
    description: str
    progress: int
    target: int
    reward_coins: int
    reward_xp: int
    completed: bool
    claimed: bool


class MissionClaimOut(BaseModel):
    code: str
    reward_coins: int
    reward_xp: int
    coins: int
    level: int
    xp: int
    xp_to_next: int
    leveled_up: bool


class LeaderboardEntryOut(BaseModel):
    rank: int
    player_id: int
    username: str
    display_name: str
    level: int
    xp: int
    wins: int
    squad_power: int
    is_me: bool


class LeaderboardOut(BaseModel):
    entries: list[LeaderboardEntryOut]
    my_rank: int | None
