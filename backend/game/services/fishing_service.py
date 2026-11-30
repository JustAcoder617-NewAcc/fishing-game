"""
FishingService — fluxo completo de pesca, 100% validado no servidor.

Fluxo com botão AGITAR:
1) cast(x, z):    servidor descobre ilha/habitat/camada, consome 1 isca, agenda a mordida
                  (bite_at). O cliente NÃO escolhe quando o peixe morde.
2) shake(cast_id): jogador clica em AGITAR. O servidor valida intervalo/máximo de agitações
                  e reduz o tempo restante até a mordida. Nunca aceita agitação fora de hora.
3) hook(cast_id):  quando a mordida ocorre (bite_at), o jogador clica para fisgar dentro da
                  janela de 3,5s. O servidor valida o tempo real contra bite_at.
                  AQUI o servidor SORTEIA espécie, peso, mutação, valor e dificuldade.
                  O peixe é decidido pelo SERVIDOR, nunca pelo cliente.
4) resolve(cast_id, log): o cliente envia o LOG completo de ticks do minigame (barra, peixe,
                  progresso, segurando, timestamps). O servidor REPLAY a física e decide sozinho
                  se capturou ou perdeu. O cliente nunca envia "ganhou/perdeu".
                  Só então o peixe entra no inventário/bestiário e gera XP.

O cliente nunca envia espécie, raridade, peso, mutação, valor nem resultado do minigame.
"""
import random
import time
import uuid

from game.config.fish_database import fish_for_island
from game.config.fishing_difficulty_config import MAX_MINIGAME_SECONDS, HOOK_WINDOW_SECONDS
from game.config.event_config import event_applies_to
from game.config.oxygen_config import layer_for_depth
from game.config.rarity_config import RARITY_BY_ID
from game.config.xp_config import LEGENDARY_BONUS_XP, EVENT_CATCH_BONUS_XP
from game.services import equipment_service, island_service, rarity_system, mutation_system, fishing_difficulty_system
from game.services import progression as P
from game.services.data_service import next_uid

_rng = random.SystemRandom()  # RNG criptograficamente seguro para os sorteios

# --- Config do botão AGITAR ---
SHAKE_MIN_INTERVAL = 0.30      # segundos mínimos entre duas agitações (anti-spam)
SHAKE_MAX = 20                 # agitações máximas por arremesso
SHAKE_DELAY_REDUCTION = 0.70   # segundos retirados do restante por agitação
SHAKE_MIN_DELAY = 0.90         # piso do tempo restante, não importa quantas agite


class FishingError(Exception):
    """Erro de regra de pesca (vira HTTP 400 com a mensagem em português)."""


def _context(player: dict, island: dict, x: float, z: float, world: dict,
             rod: dict | None = None, bait: dict | None = None) -> dict:
    """Monta o contexto (ilha, habitat, camada, clima, evento, sorte) da pescaria."""
    if player["dive"]["active"]:
        if island["id"] != "abismos":
            raise FishingError("Você está mergulhando — só é possível pescar nos Abismos.")
        layer = layer_for_depth(player["dive"]["depth"])["layer"] if player["dive"]["depth"] > 0 else 1
    else:
        layer = 1 if island["id"] == "abismos" else 0
    habitat = island_service.habitat_at(island, x, z)
    event = world["event"] if event_applies_to(world["event"], island["id"]) else None
    rod = rod or equipment_service.rod_for(player)
    bait = bait or equipment_service.bait_for(player)
    weather = world["weather"][island["id"]]
    luck = rarity_system.compute_luck(rod, bait, world["is_night"], weather, event, layer)
    return {"island": island, "habitat": habitat, "layer": layer, "event": event, "weather": weather,
            "night": world["is_night"], "bait_id": bait["id"], "luck": luck, "rod": rod, "bait": bait}


def cast(player: dict, x: float, z: float, world: dict) -> dict:
    """Arremessa a linha. Agenda a mordida; o cliente só pode AGITAR após isso."""
    island = island_service.island_at(x, z)
    if not island:
        raise FishingError("Não há ecossistema aqui. Pesque perto de uma ilha.")
    if island["id"] not in player["discovered_islands"]:
        raise FishingError("Descubra esta ilha (chegue até a terra firme) antes de pescar aqui.")
    if len(player["inventory"]) >= P.inventory_capacity(player):
        raise FishingError("Inventário cheio! Venda peixes ao Vendedor.")
    rod = equipment_service.rod_for(player)
    bait = equipment_service.bait_for(player)
    ctx = _context(player, island, x, z, world, rod=rod, bait=bait)
    player["baits"][bait["id"]] -= 1
    delay = _rng.uniform(2.5, 7.0) * rod["lure"] * bait["bite"]
    now = time.time()
    player["pending_cast"] = {
        "id": str(uuid.uuid4()), "island": island["id"], "habitat": ctx["habitat"], "layer": ctx["layer"],
        "x": x, "z": z, "created": now, "bite_at": now + delay, "base_delay": delay,
        "shakes": 0, "last_shake_at": now, "hooked": False, "hooked_at": None,
        "item": None, "difficulty": None, "event_id": None,
        "rod_id": rod["id"], "bait_id": bait["id"],
    }
    return {"cast_id": player["pending_cast"]["id"], "bite_delay": round(delay, 3),
            "island_id": island["id"], "habitat": ctx["habitat"], "layer": ctx["layer"],
            "luck": ctx["luck"], "baits_left": player["baits"][bait["id"]],
            "max_shakes": SHAKE_MAX}


def shake(player: dict, cast_id: str, world: dict) -> dict:
    """Jogador clicou em AGITAR. O servidor reduz o tempo até a mordida, com limites."""
    pc = player.get("pending_cast")
    if not pc or pc["id"] != cast_id or pc["hooked"]:
        raise FishingError("Não há linha arremessada para agitar.")
    now = time.time()
    last = pc.get("last_shake_at", pc["created"])
    if now - last < SHAKE_MIN_INTERVAL:
        raise FishingError("Agite com mais calma. A linha precisa descansar entre agitações.")
    if pc.get("shakes", 0) >= SHAKE_MAX:
        raise FishingError("Você já agitou o suficiente nesta pescaria.")
    rod = equipment_service.rod_for(player, pc["rod_id"])
    reduction = SHAKE_DELAY_REDUCTION * rod["lure"]
    new_bite_at = max(now + SHAKE_MIN_DELAY, pc["bite_at"] - reduction)
    pc["shakes"] = pc.get("shakes", 0) + 1
    pc["last_shake_at"] = now
    pc["bite_at"] = new_bite_at
    return {"shakes": pc["shakes"], "bite_at": new_bite_at,
            "remaining": max(0.0, new_bite_at - now), "max_shakes": SHAKE_MAX,
            "lure": rod["lure"]}


def hook(player: dict, cast_id: str, world: dict) -> dict:
    """Fisga o peixe após a mordida. O servidor sorteia tudo; o cliente não escolhe o peixe."""
    pc = player.get("pending_cast")
    if not pc or pc["id"] != cast_id or pc["hooked"]:
        raise FishingError("Nenhuma linha para fisgar.")
    now = time.time()
    if now < pc["bite_at"] - 0.35:
        player["pending_cast"] = None
        raise FishingError("O peixe ainda não mordeu. Espere a isca afundar.")
    if now > pc["bite_at"] + HOOK_WINDOW_SECONDS:
        player["pending_cast"] = None
        raise FishingError("Tarde demais! O peixe roubou a isca e fugiu.")
    from game.config.island_config import ISLAND_BY_ID
    island = ISLAND_BY_ID[pc["island"]]
    rod = equipment_service.rod_for(player, pc.get("rod_id"))
    bait = (equipment_service.bait_config(pc["bait_id"]) if pc.get("bait_id")
            else equipment_service.bait_for(player, require_quantity=False))
    ctx = _context(player, island, pc["x"], pc["z"], world, rod=rod, bait=bait)
    ctx["layer"] = pc["layer"]
    fish = rarity_system.pick_species(fish_for_island(island["id"]), ctx, _rng)
    if not fish:
        player["pending_cast"] = None
        raise FishingError("Nenhuma espécie vive neste ponto agora.")
    span = fish["max_weight"] - fish["min_weight"]
    weight = round(fish["min_weight"] + span * (_rng.random() ** 2.2), 2)
    mutation = mutation_system.roll_mutation(island, ctx["bait"], ctx["event"], _rng)
    mutation_color = mutation_system.mutation_color(mutation, _rng) if mutation else None
    item = {
        "uid": next_uid(player), "fish_id": fish["id"],
        "name": mutation_system.display_name(fish["name"], mutation),
        "species_name": fish["name"], "island_id": island["id"], "rarity": fish["rarity"],
        "weight": weight, "mutation": mutation, "mutation_color": mutation_color,
        "value": P.fish_value(fish, weight, mutation), "caught_at": now,
        "shape": fish["shape"], "colors": fish["colors"],
    }
    diff = fishing_difficulty_system.compute(fish, weight, ctx["rod"])
    pc.update({"hooked": True, "hooked_at": now, "item": item, "difficulty": diff,
               "event_id": ctx["event"]["id"] if ctx["event"] else None})
    return {"cast_id": cast_id, "bite_at": pc["bite_at"],
            "fish": {k: item[k] for k in ("name", "species_name", "rarity", "weight",
                                          "mutation", "mutation_color", "shape", "colors", "fish_id")},
            "difficulty": diff}


def validate_minigame_log(log: list, difficulty: dict) -> tuple:
    """Replay do servidor: valida cada tick do minigame e decide capturou/perdeu.

    Retorna (capturou: bool, valido: bool). O cliente NÃO decide.
    """
    if not log:
        return False, False
    ticks = sorted(log, key=lambda t: t["t"])
    if ticks[0]["t"] > 0.5:
        return False, False
    total_time = ticks[-1]["t"]
    if total_time > MAX_MINIGAME_SECONDS + 5:
        return False, False
    catch_rate = difficulty["catch_rate"]
    loss_rate = difficulty["loss_rate"]
    start_progress = difficulty["start_progress"]
    bar_width = difficulty["bar_width"]
    progress = start_progress
    max_progress = start_progress
    tol = 0.10
    prev_t = ticks[0]["t"]
    prev_bar = ticks[0]["bar"]
    prev_fish = ticks[0]["fish"]
    for tick in ticks[1:]:
        t = tick["t"]
        dt = t - prev_t
        if dt <= 0 or dt > 0.5:
            return False, False
        # Física da barra: variação máxima possível entre dois ticks
        max_accel = max(difficulty["player_force"], abs(difficulty["player_gravity"]))
        max_bar_change = max_accel * dt + 0.06
        if abs(tick["bar"] - prev_bar) > max_bar_change:
            return False, False
        max_fish_change = difficulty["fish_speed"] * dt + 0.06
        if abs(tick["fish"] - prev_fish) > max_fish_change:
            return False, False
        overlap = abs(tick["fish"] - tick["bar"]) <= bar_width / 2
        expected = progress + (catch_rate if overlap else -loss_rate) * dt
        expected = max(0.0, min(1.0, expected))
        if abs(tick["progress"] - expected) > tol:
            return False, False
        progress = tick["progress"]
        max_progress = max(max_progress, progress)
        prev_t, prev_bar, prev_fish = t, tick["bar"], tick["fish"]
    capturou = max_progress >= 1.0
    tempo_ok = total_time >= difficulty["min_duration"] if capturou else True
    return (capturou and tempo_ok), True


def resolve(player: dict, cast_id: str, notes: list, world: dict, log: list) -> dict:
    """Finaliza o minigame pelo replay do servidor. O cliente nunca envia 'ganhou/perdeu'."""
    pc = player.get("pending_cast")
    if not pc or pc["id"] != cast_id or not pc["hooked"]:
        raise FishingError("Não há captura em andamento.")
    player["pending_cast"] = None  # consome o arremesso
    elapsed = time.time() - pc["hooked_at"]
    item, diff = pc["item"], pc["difficulty"]
    if elapsed > MAX_MINIGAME_SECONDS + 5:
        P.note(notes, "danger", "Tempo esgotado", "O minigame demorou demais.")
        return {"caught": False, "item": None, "xp_gained": 0, "new_species": False}
    capturou, valido = validate_minigame_log(log, diff)
    if not valido or not capturou:
        P.note(notes, "warning", "O peixe escapou!", f"{item['name']} conseguiu fugir.")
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
