"""
FishingService — fluxo completo de pesca, 100% validado no servidor.

1) cast(x, z):    servidor descobre a ilha/habitat/camada pela posição, consome 1 isca e
                  agenda a mordida (bite_at). Fora de zona de ilha => erro (sem ecossistema).
2) hook(cast_id): o jogador clicou após o aviso. Se estiver dentro da janela, o servidor
                  SORTEIA a espécie (RaritySystem), o peso, a mutação (MutationSystem),
                  o valor (EconomySystem) e os parâmetros do minigame (FishingDifficultySystem).
3) resolve(cast_id, success): o cliente informa se encheu a barra. O servidor confere o tempo
                  real decorrido contra min_duration (impossível capturar mais rápido) e o timeout.
                  Só então o peixe entra no inventário/bestiário e gera XP e progresso de missões.

O cliente nunca envia espécie, raridade, peso, mutação ou valor.
"""
import random
import time
import uuid

from game.config.fish_database import fish_for_island
from game.config.equipment_database import ROD_BY_ID, BAIT_BY_ID
from game.config.fishing_difficulty_config import MAX_MINIGAME_SECONDS, HOOK_WINDOW_SECONDS
from game.config.event_config import event_applies_to
from game.config.oxygen_config import layer_for_depth
from game.config.rarity_config import RARITY_BY_ID
from game.config.xp_config import LEGENDARY_BONUS_XP, EVENT_CATCH_BONUS_XP
from game.services import island_service, rarity_system, mutation_system, fishing_difficulty_system
from game.services import progression as P
from game.services.data_service import next_uid

_rng = random.SystemRandom()  # RNG criptograficamente seguro para os sorteios


class FishingError(Exception):
    """Erro de regra de pesca (vira HTTP 400 com a mensagem em português)."""


def _context(player: dict, island: dict, x: float, z: float, world: dict) -> dict:
    """Monta o contexto (ilha, habitat, camada, clima, evento, sorte) da pescaria."""
    if player["dive"]["active"]:
        if island["id"] != "abismos":
            raise FishingError("Você está mergulhando — só é possível pescar nos Abismos.")
        layer = layer_for_depth(player["dive"]["depth"])["layer"] if player["dive"]["depth"] > 0 else 1
    else:
        layer = 1 if island["id"] == "abismos" else 0
    habitat = island_service.habitat_at(island, x, z)
    # Eventos globais (island=None) valem aqui também; eventos de ilha só na ilha deles.
    event = world["event"] if event_applies_to(world["event"], island["id"]) else None
    rod = ROD_BY_ID[player["rod_equipped"]]
    bait = BAIT_BY_ID[player["bait_equipped"]]
    weather = world["weather"][island["id"]]
    luck = rarity_system.compute_luck(rod, bait, world["is_night"], weather, event, layer)
    return {"island": island, "habitat": habitat, "layer": layer, "event": event, "weather": weather,
            "night": world["is_night"], "bait_id": bait["id"], "luck": luck, "rod": rod, "bait": bait}


def cast(player: dict, x: float, z: float, world: dict) -> dict:
    """Arremessa a linha. Retorna dados do arremesso e quando o peixe vai morder."""
    island = island_service.island_at(x, z)
    if not island:
        raise FishingError("Não há ecossistema aqui. Pesque perto de uma ilha.")
    if island["id"] not in player["discovered_islands"]:
        raise FishingError("Descubra esta ilha (chegue até a terra firme) antes de pescar aqui.")
    if len(player["inventory"]) >= P.inventory_capacity(player):
        raise FishingError("Inventário cheio! Venda peixes ao Vendedor.")
    bait_id = player["bait_equipped"]
    if player["baits"].get(bait_id, 0) <= 0:
        raise FishingError("Você está sem esta isca. Compre mais na loja ou equipe outra.")
    ctx = _context(player, island, x, z, world)
    player["baits"][bait_id] -= 1
    delay = _rng.uniform(2.5, 7.0) * ctx["rod"]["lure"] * ctx["bait"]["bite"]
    now = time.time()
    player["pending_cast"] = {
        "id": str(uuid.uuid4()), "island": island["id"], "habitat": ctx["habitat"], "layer": ctx["layer"],
        "x": x, "z": z, "created": now, "bite_at": now + delay, "hooked": False, "item": None, "difficulty": None,
    }
    return {"cast_id": player["pending_cast"]["id"], "bite_delay": round(delay, 3), "island_id": island["id"],
            "habitat": ctx["habitat"], "layer": ctx["layer"], "luck": ctx["luck"],
            "baits_left": player["baits"][bait_id]}


def hook(player: dict, cast_id: str, world: dict) -> dict:
    """Fisga o peixe: sorteia tudo no servidor e devolve os parâmetros do minigame."""
    pc = player.get("pending_cast")
    if not pc or pc["id"] != cast_id or pc["hooked"]:
        raise FishingError("Nenhum peixe mordendo esta linha.")
    now = time.time()
    if now < pc["bite_at"] - 0.35:
        player["pending_cast"] = None
        raise FishingError("Cedo demais! O peixe se assustou.")
    if now > pc["bite_at"] + HOOK_WINDOW_SECONDS:
        player["pending_cast"] = None
        raise FishingError("Tarde demais! O peixe roubou a isca.")
    from game.config.island_config import ISLAND_BY_ID
    island = ISLAND_BY_ID[pc["island"]]
    ctx = _context(player, island, pc["x"], pc["z"], world)
    ctx["layer"] = pc["layer"]
    fish = rarity_system.pick_species(fish_for_island(island["id"]), ctx, _rng)
    if not fish:
        player["pending_cast"] = None
        raise FishingError("Nenhuma espécie vive neste ponto agora.")
    span = fish["max_weight"] - fish["min_weight"]
    weight = round(fish["min_weight"] + span * (_rng.random() ** 2.2), 2)  # pesados são mais raros
    mutation = mutation_system.roll_mutation(island, ctx["bait"], ctx["event"], _rng)
    # Cor final da mutação; a Brilhante sorteia uma cor aleatória e ela é salva no peixe.
    mutation_color = mutation_system.mutation_color(mutation, _rng) if mutation else None
    item = {
        "uid": next_uid(player), "fish_id": fish["id"], "name": mutation_system.display_name(fish["name"], mutation),
        "species_name": fish["name"], "island_id": island["id"], "rarity": fish["rarity"], "weight": weight,
        "mutation": mutation, "mutation_color": mutation_color,
        "value": P.fish_value(fish, weight, mutation), "caught_at": now,
        "shape": fish["shape"], "colors": fish["colors"],
    }
    diff = fishing_difficulty_system.compute(fish, weight, ctx["rod"])
    pc.update({"hooked": True, "hooked_at": now, "item": item, "difficulty": diff,
               "event_id": ctx["event"]["id"] if ctx["event"] else None})
    return {"cast_id": cast_id, "fish": {k: item[k] for k in ("name", "species_name", "rarity", "weight", "mutation", "mutation_color", "shape", "colors", "fish_id")},
            "difficulty": diff}


def resolve(player: dict, cast_id: str, success: bool, notes: list, world: dict) -> dict:
    """Finaliza o minigame. Valida tempo mínimo/máximo e aplica todas as recompensas."""
    pc = player.get("pending_cast")
    if not pc or pc["id"] != cast_id or not pc["hooked"]:
        raise FishingError("Não há captura em andamento.")
    player["pending_cast"] = None  # consome o arremesso (impede resolver duas vezes)
    elapsed = time.time() - pc["hooked_at"]
    item, diff = pc["item"], pc["difficulty"]
    if not success:
        P.note(notes, "warning", "O peixe escapou!", f"{item['name']} conseguiu fugir.")
        return {"caught": False, "item": None, "xp_gained": 0, "new_species": False}
    if elapsed < diff["min_duration"] or elapsed > MAX_MINIGAME_SECONDS + 5:
        P.note(notes, "danger", "Captura inválida", "O resultado do minigame não pôde ser validado pelo servidor.")
        return {"caught": False, "item": None, "xp_gained": 0, "new_species": False}

    player["inventory"].append(item)
    player["stats"]["caught"] += 1
    if item["mutation"]:
        player["stats"]["mutations"] += 1
    new_species = P.register_catch(player, item)
    tier = RARITY_BY_ID[item["rarity"]]["tier"]
    xp = RARITY_BY_ID[item["rarity"]]["xp"]
    if tier >= 4:
        xp += LEGENDARY_BONUS_XP
    if pc.get("event_id"):
        xp += EVENT_CATCH_BONUS_XP
    if new_species:
        xp += P.species_discovery_xp(item)
        P.note(notes, "species", "NOVA ESPÉCIE REGISTRADA!", f"{item['species_name']} foi adicionada ao bestiário.")
    # Recordes pessoais
    rec = player["records"]
    if not rec["heaviest"] or item["weight"] > rec["heaviest"]["weight"]:
        rec["heaviest"] = {"name": item["name"], "weight": item["weight"]}
    if not rec["most_valuable"] or item["value"] > rec["most_valuable"]["value"]:
        rec["most_valuable"] = {"name": item["name"], "value": item["value"]}
    P.add_xp(player, xp, notes, "captura")
    data = {"island": item["island_id"], "tier": tier, "mutation": item["mutation"], "fish_id": item["fish_id"]}
    P.quest_notify(player, "catch", data, notes, world)
    if new_species:
        P.quest_notify(player, "discover_species", data, notes, world)
        P.maybe_bestiary_complete(player, item["island_id"], notes, world)
    return {"caught": True, "item": item, "xp_gained": xp, "new_species": new_species}
