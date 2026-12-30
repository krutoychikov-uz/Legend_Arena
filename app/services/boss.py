"""Olam boss janglari: 1 ta kuchli boss, har 3-yurishida butun jamoaga zarba."""
from app.services.battle import build_enemy_unit, build_player_unit
from app.services.live_battle import Fight

# tartib muhim: keyingi boss oldingisi yengilgach ochiladi
BOSSES: dict[str, dict] = {}
for _wid, _world, _name, _element, _ability, _atk, _def, _spd, _hp, _first, _daily in [
    ("origin", "Afsonalar olami", "Temir Titan", "Volt", "Momaqaldiroq", 46, 26, 30, 900, 200, 60),
    ("shadow", "Soyalar vodiysi", "Soya Hukmdori", "Void", "Zulmat to‘lqini", 58, 32, 36, 1250, 300, 80),
    ("ice", "Muz saltanati", "Muz Ajdari", "Cryo", "Qor bo‘roni", 70, 40, 40, 1650, 400, 100),
    ("fire", "Olov cho‘li", "Olov Shohi", "Pyro", "Alanga yomg‘iri", 84, 46, 46, 2100, 500, 120),
    ("sky", "Osmon qal’asi", "Bo‘ron Qiroli", "Aero", "Samo g‘azabi", 98, 54, 52, 2700, 700, 150),
    ("forest", "Abadiy O‘rmon", "Chirigan Daraxt", "Void", "Ildiz changali", 106, 58, 50, 3100, 900, 180),
]:
    BOSSES[f"boss_{_wid}"] = {
        "world": _world, "name": _name, "element": _element, "ability": _ability,
        "attack": _atk, "defense": _def, "speed": _spd, "hp": _hp,
        "first_coins": _first, "daily_coins": _daily, "rarity": 5,
    }


class BossFight(Fight):
    def __init__(self, team, code: str):
        spec = BOSSES[code]
        self.tier_code, self.tier_name = code, spec["name"]
        boss = build_enemy_unit(1, spec)
        boss.hp = boss.max_hp = spec["hp"]
        self.units = [build_player_unit(s, c, h) for s, c, h in team] + [boss]
        self.energy = {u.uid: 0 for u in self.units}
        self.guard: set[str] = set()
        self.queue: list = []
        self.rounds = 0
        self.log: list[str] = []
        self.done = self.won = False
        self.advance()

    def enemy_turn(self, actor):
        self.energy[actor.uid] += 1
        if self.energy[actor.uid] >= 3:  # hammaga zarba
            self.energy[actor.uid] = 0
            for target in self.alive("player"):
                self.hit(actor, target, True)
        else:
            self.enemy_turn_single(actor)

    def view(self) -> dict:
        data = super().view()
        boss = self.units[-1]
        if not self.done and self.energy[boss.uid] >= 2:
            data["warning"] = f"⚠️ {boss.name} hammaga zarba tayyorlayapti! Himoyalaning."
        return data
