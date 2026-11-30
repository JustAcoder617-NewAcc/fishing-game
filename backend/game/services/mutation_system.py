"""
MutationSystem — sorteia e aplica a mutação exclusiva da ilha.

A chance é INDEPENDENTE da raridade: chance = base da ilha + bônus da isca + bônus do evento da ilha.
A mutação altera aparência (cliente lê cor/partícula de MUTATIONS), aparece no nome,
é registrada no bestiário e multiplica o preço (EconomySystem).
"""
import random

from game.config.mutation_config import MUTATIONS


def mutation_chance(island: dict, bait: dict, event: dict | None) -> float:
    """Chance final de mutação (0..1) para a ilha atual."""
    chance = island["mutation_chance"] + bait["mutation_bonus"]
    if event and event["island"] == island["id"]:
        chance += event["mutation_boost"]
    return min(chance, 0.6)


def roll_mutation(island: dict, bait: dict, event: dict | None, rng: random.Random):
    """Retorna o id da mutação da ilha ou None."""
    if island.get("mutation") in MUTATIONS and rng.random() < mutation_chance(island, bait, event):
        return island["mutation"]
    return None


def multiplier(mutation_id) -> float:
    """Multiplicador de valor da mutação (1.0 se não houver)."""
    return MUTATIONS[mutation_id]["multiplier"] if mutation_id in MUTATIONS else 1.0


def display_name(fish_name: str, mutation_id) -> str:
    """Nome exibido no inventário, ex.: 'Sardinha Praiana [Dourado]'."""
    return f"{fish_name} [{MUTATIONS[mutation_id]['name']}]" if mutation_id in MUTATIONS else fish_name
