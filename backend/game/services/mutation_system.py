"""
MutationSystem — sorteia e aplica mutações exclusivas de ilha ou globais.

A chance é INDEPENDENTE da raridade e é resolvida nesta ordem:
1) Evento com "global_mutation" (Brilho Solar -> Brilhante, Totem -> Radiativo):
   chance própria do evento (global_mutation_chance).
2) Mutações globais (radiativo, fantasma, brilhante...): chance base em qualquer ilha.
3) Mutação exclusiva da ilha: base da ilha + bônus da isca + bônus do evento da ilha.

O peixe guarda no máximo UMA mutação (modelo atual). Uma mutação global substitui a da ilha
quando sorteada. A mutação altera aparência (cor/partícula), aparece no nome, é registrada no
bestiário e multiplica o preço (EconomySystem).
"""
import random

from game.config.event_config import event_applies_to
from game.config.mutation_config import (
    BRIGHT_COLORS, GLOBAL_MUTATION_CHANCE, GLOBAL_MUTATION_IDS, ISLAND_MUTATIONS, MUTATIONS,
)


def mutation_chance(island: dict, bait: dict, event: dict | None) -> float:
    """Chance final de mutação exclusiva da ilha (0..1), já com bônus de isca e evento."""
    chance = island["mutation_chance"] + bait["mutation_bonus"]
    if event_applies_to(event, island["id"]):
        chance += event.get("mutation_boost", 0)
    return min(chance, 0.6)


def roll_mutation(island: dict, bait: dict, event: dict | None, rng: random.Random):
    """
    Retorna o id da mutação aplicada ao peixe (ou None).
    rng deve oferecer random() e choice() (SystemRandom, random.Random, etc.).
    """
    # 1) Evento com mutação global própria (Brilho Solar -> Brilhante, Radiativo -> Radiativo).
    if event_applies_to(event, island["id"]) and event.get("global_mutation"):
        if rng.random() < event.get("global_mutation_chance", 0):
            return event["global_mutation"]

    # 2) Mutações globais: podem surgir em qualquer bioma, com a chance base do config.
    if GLOBAL_MUTATION_IDS and rng.random() < GLOBAL_MUTATION_CHANCE:
        return rng.choice(GLOBAL_MUTATION_IDS)

    # 3) Mutação exclusiva da ilha (nunca uma mutação global configurada por engano como ilha).
    island_mutation = island.get("mutation")
    if island_mutation in ISLAND_MUTATIONS and rng.random() < mutation_chance(island, bait, event):
        return island_mutation
    return None


def mutation_color(mutation_id, rng: random.Random | None = None):
    """Cor da mutação; a Brilhante sorteia uma cor brilhante aleatória por peixe."""
    mutation = MUTATIONS.get(mutation_id)
    if not mutation:
        return None
    if mutation.get("random_color"):
        return (rng or random).choice(BRIGHT_COLORS)
    return mutation["color"]


def multiplier(mutation_id) -> float:
    """Multiplicador de valor da mutação (1.0 se não houver)."""
    return MUTATIONS[mutation_id]["multiplier"] if mutation_id in MUTATIONS else 1.0


def display_name(fish_name: str, mutation_id) -> str:
    """Nome exibido no inventário, ex.: 'Sardinha Praiana [Dourado]'."""
    return f"{fish_name} [{MUTATIONS[mutation_id]['name']}]" if mutation_id in MUTATIONS else fish_name
