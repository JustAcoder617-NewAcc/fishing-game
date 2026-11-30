"""
FinalEncounterService — o encontro com o LEVIATÃ (chefe final).

O Leviatã NÃO está no FishDatabase e nunca aparece no RNG. Para iniciar o encontro:
  1. reunir as 6 pistas (uma por ilha);
  2. nível mínimo;
  3. estar mergulhando no Abismo Final (profundidade validada pelo servidor).
O minigame especial tem 3 fases, haste larga e investidas imprevisíveis. O oxigênio continua
sendo consumido durante a luta: se o jogador morrer, o encontro é cancelado.
"""
import time
import uuid

from game.config.oxygen_config import DEPTH_LAYERS
from game.services import progression as P

LEVIATHAN = {
    "name": "Leviatã", "title": "O Devorador do Abismo Final", "length_m": 900,
    "min_level": 10, "clues_required": 6,
    "reward_money": 250000, "reward_xp": 12000, "repeat_reward_money": 40000, "repeat_reward_xp": 3000,
    # Parâmetros do minigame especial, por fase (ficam mais difíceis).
    "phases": [
        {"name": "Despertar", "fish_speed": 0.42, "intensity": 0.7, "direction_changes": 1.6, "lunge_chance": 0.15},
        {"name": "Fúria", "fish_speed": 0.55, "intensity": 0.85, "direction_changes": 2.0, "lunge_chance": 0.25},
        {"name": "Último Suspiro", "fish_speed": 0.68, "intensity": 1.0, "direction_changes": 2.4, "lunge_chance": 0.35},
    ],
    "catch_rate": 0.045, "loss_rate": 0.05, "start_progress": 0.25, "bar_width": 0.24,
    "player_gravity": 1.7, "player_force": 2.2, "min_duration": 40, "max_duration": 240,
}
FINAL_DEPTH = DEPTH_LAYERS[-1]["min"]


class EncounterError(Exception):
    """Erro de regra do encontro final (HTTP 400)."""


def requirements(player: dict) -> dict:
    """Checklist de requisitos para a UI."""
    return {
        "clues": len(player["clues"]), "clues_required": LEVIATHAN["clues_required"],
        "level_ok": player["level"] >= LEVIATHAN["min_level"], "min_level": LEVIATHAN["min_level"],
        "in_final_layer": player["dive"]["active"] and player["dive"]["depth"] >= FINAL_DEPTH,
        "defeated": player["leviathan_defeated"],
    }


def start(player: dict, notes: list) -> dict:
    """Inicia o encontro se todos os requisitos forem cumpridos."""
    req = requirements(player)
    if req["clues"] < req["clues_required"]:
        raise EncounterError(f"Você precisa das 6 pistas do Leviatã ({req['clues']}/6).")
    if not req["level_ok"]:
        raise EncounterError(f"Requer nível {LEVIATHAN['min_level']}.")
    if not req["in_final_layer"]:
        raise EncounterError("Desça até o Abismo Final para iniciar o encontro.")
    enc = {"id": str(uuid.uuid4()), "started_at": time.time()}
    player["dive"]["encounter"] = enc
    P.note(notes, "event", "O LEVIATÃ DESPERTOU", "O abismo inteiro treme. Resista!")
    return {"encounter_id": enc["id"], "params": LEVIATHAN}


def resolve(player: dict, encounter_id: str, success: bool, notes: list, world: dict) -> dict:
    """Finaliza o encontro, validando sessão de mergulho ativa e duração mínima."""
    enc = player["dive"].get("encounter")
    if not enc or enc["id"] != encounter_id:
        raise EncounterError("Encontro inexistente ou cancelado (você morreu ou saiu do mergulho).")
    player["dive"]["encounter"] = None
    elapsed = time.time() - enc["started_at"]
    if not success:
        P.note(notes, "warning", "O Leviatã escapou", "Ele voltou para a escuridão... prepare-se melhor.")
        return {"victory": False}
    if elapsed < LEVIATHAN["min_duration"] or elapsed > LEVIATHAN["max_duration"] + 10:
        P.note(notes, "danger", "Resultado inválido", "O servidor não validou o encontro.")
        return {"victory": False}
    first = not player["leviathan_defeated"]
    money = LEVIATHAN["reward_money"] if first else LEVIATHAN["repeat_reward_money"]
    xp = LEVIATHAN["reward_xp"] if first else LEVIATHAN["repeat_reward_xp"]
    player["leviathan_defeated"] = True
    player["money"] += money
    if first:
        player["aquarium"].append({
            "uid": f"leviata-{player['id'][:8]}", "fish_id": "leviata", "name": "Troféu: Escama do Leviatã",
            "species_name": "Leviatã", "island_id": "abismos", "rarity": "secreto", "weight": 99999.0,
            "mutation": "abissal", "value": 0, "caught_at": time.time(), "shape": "dragon",
            "colors": ["#05040a", "#ff2a2a"], "trophy": True,
        })
    P.note(notes, "event", "VOCÊ DERROTOU O LEVIATÃ!", f"+{money:,} PR e +{xp:,} XP. O maior mistério do arquipélago foi revelado.".replace(",", "."))
    P.add_xp(player, xp, notes, "leviata")
    P.quest_notify(player, "defeat_leviathan", {}, notes, world)
    return {"victory": True, "first": first, "reward_money": money, "reward_xp": xp}
