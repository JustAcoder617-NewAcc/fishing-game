"""
RaritySystem — RNG de raridades e escolha da espécie.

Fatores considerados na "sorte" (luck): vara, isca, barco, horário (noite), clima,
evento ativo e profundidade (camada do abismo).
Eventos com "luck_multiplier" (ex.: Liberação de Poder Abissal) multiplicam a sorte final.
Algoritmo: peso_final(r) = peso_base(r) × (1 + luck) ^ tier(r)  -> normaliza -> sorteio.
Assim a soma é sempre 100% e raridades altas crescem mais com a sorte.

Criaturas secretas NÃO participam deste sorteio: são verificadas antes, por condições próprias.
Espécies com "special_chance" (ex.: urânio, 5%) também são verificadas antes e ficam FORA
do sorteio normal, para que a raridade não infle a chance delas.
"""
import random

from game.config.rarity_config import RARITIES, RARITY_BY_ID
from game.config.event_config import NIGHT_LUCK, WEATHER_LUCK, LAYER_LUCK

SECRET_CHANCE = 0.04  # chance de a criatura secreta morder quando TODAS as condições são atendidas


def compute_luck(rod: dict, bait: dict, night: bool, weather: str, event: dict | None, layer: int) -> float:
    """Soma todos os bônus de sorte e aplica o multiplicador do evento, se houver."""
    luck = rod["luck"] + bait["luck"]
    luck += NIGHT_LUCK if night else 0
    luck += WEATHER_LUCK.get(weather, 0)
    luck += LAYER_LUCK * max(0, layer - 1)
    if event:
        luck += event.get("rarity_boost", 0)
        # Alguns eventos multiplicam a sorte final (ex.: 8× em todo o jogo).
        luck *= event.get("luck_multiplier", 1.0)
    return round(luck, 4)


def rarity_distribution(luck: float) -> dict:
    """Probabilidades finais (%) por raridade, já normalizadas para somar 100."""
    raw = {r["id"]: r["weight"] * (1 + luck) ** r["tier"] for r in RARITIES if r["id"] != "secreto"}
    total = sum(raw.values())
    return {k: v / total * 100 for k, v in raw.items()}


def roll_rarity(luck: float, rng: random.Random) -> str:
    """Sorteia uma raridade com base na distribuição ajustada pela sorte."""
    dist = rarity_distribution(luck)
    roll, acc = rng.uniform(0, 100), 0.0
    for rid, pct in dist.items():
        acc += pct
        if roll <= acc:
            return rid
    return "comum"


def conditions_met(fish: dict, ctx: dict) -> bool:
    """Verifica condições especiais (clima, noite, isca, profundidade, evento)."""
    c = fish.get("conditions") or {}
    if "weather" in c and ctx["weather"] not in c["weather"]:
        return False
    if c.get("night") and not ctx["night"]:
        return False
    if "bait" in c and ctx["bait_id"] != c["bait"]:
        return False
    if "min_layer" in c and ctx["layer"] < c["min_layer"]:
        return False
    if "event" in c and (not ctx["event"] or ctx["event"]["id"] != c["event"]):
        return False
    return True


def eligible(fish: dict, ctx: dict) -> bool:
    """Espécie pode aparecer neste local? (habitat, camada mínima, condições)."""
    if fish["habitat"] != "qualquer" and fish["habitat"] != ctx["habitat"]:
        return False
    if fish["layer"] and fish["layer"] > max(1, ctx["layer"]):
        return False
    return conditions_met(fish, ctx)


def pick_species(pool: list, ctx: dict, rng: random.Random) -> dict:
    """
    Escolhe a espécie: primeiro tenta uma secreta elegível; depois sorteia a raridade e
    escolhe entre as espécies elegíveis daquela raridade. Se não houver espécie daquela
    raridade aqui, desce de raridade até encontrar (nunca retorna peixe de outra ilha).
    """
    secrets = [f for f in pool if f["secret"] and eligible(f, ctx)]
    if secrets and rng.random() < SECRET_CHANCE:
        return rng.choice(secrets)
    # Espécies especiais (ex.: urânio): chance fixa e independente da raridade.
    for fish in pool:
        if fish.get("special_chance", 0) > 0 and eligible(fish, ctx):
            if rng.random() < fish["special_chance"]:
                return fish
    normal = [f for f in pool if not f["secret"] and f.get("special_chance", 0) <= 0 and eligible(f, ctx)]
    if not normal:
        return None
    tier = RARITY_BY_ID[roll_rarity(ctx["luck"], rng)]["tier"]
    while tier >= 0:
        options = [f for f in normal if RARITY_BY_ID[f["rarity"]]["tier"] == tier]
        if options:
            # Nos abismos, espécies da camada atual têm peso maior.
            weights = [3 if f["layer"] == ctx["layer"] else 1 for f in options]
            return rng.choices(options, weights=weights)[0]
        tier -= 1
    return rng.choice(normal)
