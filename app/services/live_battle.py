import random

from app.services.battle import TRAINING_TIERS, build_enemy_unit, build_player_unit, enemy_multiplier

BEATS = {"Pyro": "Cryo", "Cryo": "Aero", "Aero": "Geo", "Geo": "Volt",
         "Volt": "Pyro", "Solar": "Void", "Void": "Solar"}
MAX_ROUNDS = 20


def element_mult(a: str, b: str) -> float:
    if BEATS.get(a) == b:
        return 1.3
    if BEATS.get(b) == a:
        return 0.8
    return 1.0


class Fight:
    def __init__(self, team, tier_code: str, level: int):
        tier = TRAINING_TIERS[tier_code]
        self.tier_code, self.tier_name = tier_code, tier["name"]
        mult = enemy_multiplier(tier_code, level)
        self.units = [build_player_unit(s, c, h) for s, c, h in team]
        self.units += [build_enemy_unit(i + 1, spec, mult) for i, spec in enumerate(tier["enemies"])]
        self.energy = {u.uid: 0 for u in self.units}
        self.guard: set[str] = set()
        self.queue: list = []
        self.rounds = 0
        self.log: list[str] = []
        self.done = self.won = False
        self.advance()

    def alive(self, side: str) -> list:
        return [u for u in self.units if u.side == side and u.hp > 0]

    def advance(self):
        """O'yinchi navbatigacha dushman yurishlarini bajaradi."""
        while True:
            if not self.alive("enemy") or not self.alive("player"):
                self.done, self.won = True, bool(self.alive("player"))
                return
            if not self.queue:
                if self.rounds >= MAX_ROUNDS:
                    self.done = True
                    return
                self.rounds += 1
                self.queue = sorted((u for u in self.units if u.hp > 0),
                                    key=lambda u: u.spd + random.randint(0, 6), reverse=True)
            actor = self.queue[0]
            if actor.hp <= 0:
                self.queue.pop(0)
                continue
            self.guard.discard(actor.uid)
            if actor.side == "player":
                return
            self.queue.pop(0)
            self.enemy_turn(actor)

    def enemy_turn(self, actor):
        target = min(self.alive("player"), key=lambda u: u.hp / element_mult(actor.element, u.element))
        self.energy[actor.uid] += 1
        use = self.energy[actor.uid] >= 3
        if use:
            self.energy[actor.uid] = 0
        self.hit(actor, target, use)

    def enemy_turn_single(self, actor):
        target = min(self.alive("player"), key=lambda u: u.hp / element_mult(actor.element, u.element))
        self.hit(actor, target, False)

    def hit(self, actor, target, ability: bool):
        em = element_mult(actor.element, target.element)
        raw = actor.atk * (actor.ability_mult + 0.15 if ability else 1.0) - target.defn * 0.45
        dmg = max(8, int(raw * em * random.uniform(0.92, 1.08)))
        crit = random.random() < 0.10 + min(0.15, actor.spd / 400.0)
        if crit:
            dmg = int(dmg * 1.45)
        if target.uid in self.guard:
            dmg = max(4, dmg // 2)
        target.hp = max(0, target.hp - dmg)
        what = actor.ability_name if ability else "Zarba"
        note = " (ustunlik!)" if em > 1 else " (kuchsiz)" if em < 1 else ""
        self.log.append(f"{actor.name} — {what}: {target.name} -{dmg}{note}{' KRITIK!' if crit else ''}")

    def act(self, action: str, target_uid: str | None):
        actor = self.queue[0]
        if action == "ability" and self.energy[actor.uid] < 2:
            raise ValueError("Energiya yetarli emas.")
        self.log = []
        if action == "guard":
            self.guard.add(actor.uid)
            self.energy[actor.uid] += 1
            self.log.append(f"{actor.name} himoyalandi.")
        else:
            foes = self.alive("enemy")
            target = next((u for u in foes if u.uid == target_uid), foes[0])
            self.energy[actor.uid] += -2 if action == "ability" else 1
            self.hit(actor, target, action == "ability")
        self.queue.pop(0)
        self.advance()

    def view(self) -> dict:
        return {
            "title": self.tier_name,
            "round": self.rounds,
            "turn": None if self.done else self.queue[0].uid,
            "done": self.done,
            "won": self.won,
            "log": self.log,
            "units": [{"uid": u.uid, "side": u.side, "name": u.name, "element": u.element,
                       "hp": u.hp, "max_hp": u.max_hp, "energy": min(self.energy[u.uid], 2),
                       "ability": u.ability_name} for u in self.units],
        }
