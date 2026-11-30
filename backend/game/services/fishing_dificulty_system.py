"""
FishingDifficultySystem — transforma peixe + peso + vara em parâmetros do minigame.

Fórmula (por aspecto: velocidade, intensidade, mudanças de direção):
  valor = BASE × raridade × comportamento × (1 + penalidade_de_peso) × (1 - redução_do_Domínio)
  e nunca abaixo do piso (FLOORS) -> Domínio alto ajuda, mas não automatiza.

Também calcula min_duration: o menor tempo fisicamente possível para encher a barra de
progresso. O FishingService rejeita resultados de "captura" mais rápidos que isso (anti-trapaça).
"""
from game.config import fishing_difficulty_config as C


def compute(fish: dict, weight: float, rod: dict) -> dict:
    """Retorna o dicionário de parâmetros enviados ao cliente para rodar o minigame."""
    rarity_mult = C.RARITY_DIFFICULTY.get(fish["rarity"], 1.0)
    behavior = C.BEHAVIORS.get(fish["behavior"], C.BEHAVIORS["calmo"])
    span = max(0.001, fish["max_weight"] - fish["min_weight"])
    weight_frac = min(1.0, max(0.0, (weight - fish["min_weight"]) / span))
    weight_mult = 1 + C.WEIGHT_PENALTY * weight_frac
    dom = rod["dominio"] / 100.0

    def aspect(base, key, beh_key):
        raw = base * rarity_mult * behavior[beh_key] * weight_mult * (1 - C.DOMINIO_REDUCTION[key] * dom)
        return round(max(C.FLOORS[key] * rarity_mult, raw), 4)

    speed = aspect(C.BASE["fish_speed"], "speed", "speed")
    intensity = min(1.0, aspect(C.BASE["intensity"], "intensity", "intensity"))
    changes = aspect(C.BASE["direction_changes"], "changes", "changes")
    catch_rate = round(C.BASE["catch_rate"] * (1 - C.WEIGHT_CATCH_PENALTY * weight_frac) / (rarity_mult ** 0.35), 4)
    loss_rate = round(C.BASE["loss_rate"] * (rarity_mult ** 0.3), 4)

    score = speed * intensity * changes / (C.BASE["fish_speed"] * C.BASE["intensity"] * C.BASE["direction_changes"])
    label = "Fácil" if score < 0.8 else "Médio" if score < 1.6 else "Difícil" if score < 3 else "Extremo"
    min_duration = round((1 - C.BASE["start_progress"]) / catch_rate * 0.85, 2)
    return {
        "fish_speed": speed, "intensity": intensity, "direction_changes": changes,
        "catch_rate": catch_rate, "loss_rate": loss_rate, "start_progress": C.BASE["start_progress"],
        "bar_width": rod["bar_width"], "player_gravity": C.BASE["player_gravity"], "player_force": C.BASE["player_force"],
        "dominio": rod["dominio"], "label": label, "score": round(score, 3), "min_duration": min_duration,
    }
