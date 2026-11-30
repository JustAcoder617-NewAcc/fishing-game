"""
Serviços de progressão: XPSystem, BestiarySystem, InventorySystem, EconomySystem,
DiscoverySystem e QuestSystem.

Todos recebem o documento do jogador (dict) e uma lista "notes" para notificações.
Eles NÃO salvam no banco — quem salva é a rota, uma única vez, ao final da ação.
"""
import hashlib
import time

from game.config.xp_config import (
    level_for_xp, xp_required_for, SPECIES_DISCOVERY_XP_PER_TIER, BESTIARY_COMPLETE_XP,
)
from game.config.rarity_config import RARITY_BY_ID
from game.config.fish_database import FISH_BY_ID, fish_for_island
from game.config.mutation_config import MUTATIONS
from game.config.island_config import ISLANDS, ISLAND_BY_ID
from game.config.equipment_database import RODS, BOATS, BOAT_BY_ID, BASE_INVENTORY_CAPACITY
from game.config.oxygen_config import OXYGEN_EQUIPMENT
from game.config.quest_database import QUESTS, DAILY_POOL, DAILY_COUNT, QUEST_BY_ID
from game.services import mutation_system
from game.services.island_service import distance, world_pos


def note(notes: list, kind: str, title: str, message: str) -> None:
    """Adiciona uma notificação que o cliente exibirá (toast/banner)."""
    notes.append({"kind": kind, "title": title, "message": message})


# =============================== XPSystem ===============================
def add_xp(player: dict, amount: int, notes: list, reason: str = "") -> None:
    """Soma XP, recalcula o nível e anuncia desbloqueios ao subir de nível."""
    if amount <= 0:
        return
    old_level = player["level"]
    player["xp"] += int(amount)
    player["level"] = level_for_xp(player["xp"])
    for lvl in range(old_level + 1, player["level"] + 1):
        unlocks = [r["name"] for r in RODS if r["level"] == lvl] + [b["name"] for b in BOATS if b["level"] == lvl]
        unlocks += [o["name"] for o in OXYGEN_EQUIPMENT if o["unlock_level"] == lvl]
        extra = f" Desbloqueado: {', '.join(unlocks)}." if unlocks else ""
        note(notes, "level", f"NÍVEL {lvl}!", f"Você subiu para o nível {lvl}.{extra}")


def level_progress(player: dict) -> dict:
    """XP do nível atual e do próximo (para a barra da HUD)."""
    lvl = player["level"]
    return {"level": lvl, "xp": player["xp"], "current_level_xp": xp_required_for(lvl), "next_level_xp": xp_required_for(lvl + 1)}


# =============================== BestiarySystem ===============================
def register_catch(player: dict, item: dict) -> bool:
    """Registra captura no bestiário (contagem, recorde de peso, mutações). Retorna True se espécie nova."""
    entry = player["bestiary"].get(item["fish_id"])
    is_new = entry is None
    if is_new:
        entry = {"count": 0, "record_weight": 0.0, "mutations": [], "first_at": time.time()}
    entry["count"] += 1
    entry["record_weight"] = max(entry["record_weight"], item["weight"])
    if item["mutation"] and item["mutation"] not in entry["mutations"]:
        entry["mutations"].append(item["mutation"])
    player["bestiary"][item["fish_id"]] = entry
    return is_new


def bestiary_percent(player: dict, island_id: str) -> float:
    """Porcentagem de espécies descobertas na ilha."""
    species = fish_for_island(island_id)
    found = sum(1 for f in species if f["id"] in player["bestiary"])
    return round(found / len(species) * 100, 1) if species else 0.0


def bestiary_overall(player: dict) -> float:
    """Porcentagem geral de todas as ilhas."""
    total = sum(len(fish_for_island(i["id"])) for i in ISLANDS)
    found = sum(1 for fid in player["bestiary"] if fid in FISH_BY_ID)
    return round(found / total * 100, 1) if total else 0.0


# =============================== InventorySystem ===============================
def inventory_capacity(player: dict) -> int:
    """Capacidade = base + maior capacidade entre os barcos possuídos."""
    extra = max([BOAT_BY_ID[b]["capacity"] for b in player["boats_owned"] if b in BOAT_BY_ID] or [0])
    return BASE_INVENTORY_CAPACITY + extra


# =============================== EconomySystem ===============================
def fish_value(fish: dict, weight: float, mutation) -> int:
    """
    Preço calculado no SERVIDOR: valor_base(espécie) × multiplicador(raridade)
    × fator_de_peso × multiplicador(mutação).
    """
    avg = (fish["min_weight"] + fish["max_weight"]) / 2
    weight_factor = 0.5 + 0.5 * (weight / avg)
    value = fish["base_value"] * RARITY_BY_ID[fish["rarity"]]["value_mult"] * weight_factor * mutation_system.multiplier(mutation)
    return max(1, int(round(value)))


def sell(player: dict, uids: list | None, notes: list, world: dict) -> int:
    """
    Vende os peixes indicados (ou todos se uids=None). Retorna o total ganho.

    O valor NUNCA é confiado ao item salvo: ele é recalculado no servidor a partir da
    espécie, do peso (limitado ao intervalo oficial) e da mutação validada. Troféus não
    são vendidos (ficam no inventário/aquário).
    """
    keep, sold = [], []
    for item in player["inventory"]:
        chosen = uids is None or item.get("uid") in uids
        if not chosen:
            keep.append(item)
            continue
        if item.get("trophy"):
            if uids is None:
                keep.append(item)  # "vender tudo" não vende troféus
                continue
            raise ValueError("Troféus não podem ser vendidos.")
        fish = FISH_BY_ID.get(item.get("fish_id"))
        if not fish:
            raise ValueError("Peixe inválido no inventário.")
        mutation = item.get("mutation")
        if mutation and mutation not in MUTATIONS:
            raise ValueError("Mutação inválida no peixe.")
        weight = float(item.get("weight", fish["min_weight"]))
        weight = min(max(weight, fish["min_weight"]), fish["max_weight"])
        item.update({
            "species_name": fish["name"], "island_id": fish["island"], "rarity": fish["rarity"],
            "weight": weight, "name": mutation_system.display_name(fish["name"], mutation),
            "shape": fish["shape"], "colors": fish["colors"],
            "value": fish_value(fish, weight, mutation),
        })
        sold.append(item)
    if not sold:
        return 0
    total = sum(i["value"] for i in sold)
    player["inventory"] = keep
    player["money"] += total
    player["stats"]["sold"] += len(sold)
    player["stats"]["earned"] += total
    note(notes, "success", "Venda concluída", f"{len(sold)} peixe(s) vendidos por {total:,} PR.".replace(",", "."))
    quest_notify(player, "sell", {"amount": len(sold)}, notes, world)
    return total


# =============================== DiscoverySystem ===============================
def discover(player: dict, x: float, z: float, notes: list, world: dict):
    """
    Marca a ilha como descoberta quando o jogador chega perto da terra firme.
    XP é concedido UMA única vez (lista salva permanentemente no perfil).
    Também atualiza o último ponto seguro (doca da ilha) para respawn.
    """
    for isl in ISLANDS:
        if distance(x, z, isl["x"], isl["z"]) <= isl["radius"] + 45:
            player["last_safe_point"] = list(world_pos(isl, isl["dock"]))
            if isl["id"] not in player["discovered_islands"]:
                player["discovered_islands"].append(isl["id"])
                note(notes, "island", "ILHA DESCOBERTA!", f"Você descobriu a {isl['name']}! +{isl['discovery_xp']} XP.")
                add_xp(player, isl["discovery_xp"], notes, "ilha")
                quest_notify(player, "visit_island", {"island": isl["id"]}, notes, world)
            return isl["id"]
    return None


def claim_clue(player: dict, island_id: str, x: float, z: float, notes: list) -> bool:
    """Coleta a pista do Leviatã da ilha se o jogador estiver perto do objeto da pista."""
    isl = ISLAND_BY_ID.get(island_id)
    if not isl or island_id in player["clues"]:
        return False
    cx, cz = world_pos(isl, isl["clue"]["pos"])
    if distance(x, z, cx, cz) > 14:
        return False
    player["clues"].append(island_id)
    note(notes, "clue", f"PISTA DO LEVIATÃ ({len(player['clues'])}/6)", isl["clue"]["text"])
    add_xp(player, 300, notes, "pista")
    if len(player["clues"]) == 6:
        note(notes, "clue", "O CHAMADO DO ABISMO", "Todas as pistas reunidas. Algo aguarda no Abismo Final...")
    return True


# =============================== QuestSystem ===============================
SET_OBJECTIVES = {"bestiary_percent", "reach_layer", "visit_island"}  # progresso absoluto, não acumulativo


def daily_ids(today: str) -> list:
    """Escolhe as missões diárias do dia de forma determinística (mesmas para todos)."""
    ranked = sorted(DAILY_POOL, key=lambda q: hashlib.md5(f"{today}:{q['id']}".encode()).hexdigest())
    return [q["id"] for q in ranked[:DAILY_COUNT]]


def ensure_daily(player: dict, today: str) -> None:
    """Remove diárias de dias anteriores (reinício diário ancorado na data do servidor)."""
    for qid in list(player["quests"].keys()):
        q = QUEST_BY_ID.get(qid)
        if q and q["daily"] and player["quests"][qid].get("day") != today:
            del player["quests"][qid]


def requirements_met(player: dict, q: dict) -> bool:
    """Verifica nível, missões anteriores concluídas e ilha descoberta."""
    r = q["requirements"]
    if player["level"] < r.get("level", 1):
        return False
    if r.get("island") and r["island"] not in player["discovered_islands"]:
        return False
    for dep in r.get("quests", []):
        if player["quests"].get(dep, {}).get("state") not in ("concluida", "resgatada"):
            return False
    return True


def _target_matches(q: dict, data: dict) -> bool:
    """Confere o filtro 'target' da missão contra os dados do acontecimento."""
    t = q["target"]
    if "island" in t and data.get("island") != t["island"]:
        return False
    if "fish_id" in t and data.get("fish_id") != t["fish_id"]:
        return False
    if "min_tier" in t and data.get("tier", -1) < t["min_tier"]:
        return False
    if "mutation" in t:
        if t["mutation"] == "any" and not data.get("mutation"):
            return False
        if t["mutation"] != "any" and data.get("mutation") != t["mutation"]:
            return False
    if "category" in t and data.get("category") != t["category"]:
        return False
    if "layer" in t and q["objective"] == "survive" and data.get("layer") != t["layer"]:
        return False
    return True


def _set_value(player: dict, q: dict) -> float:
    """Valor atual para objetivos absolutos (usado ao aceitar e ao atualizar)."""
    t = q["target"]
    if q["objective"] == "bestiary_percent":
        return bestiary_percent(player, t["island"])
    if q["objective"] == "reach_layer":
        return 1 if t["layer"] in player["layers_reached"] else 0
    if q["objective"] == "visit_island":
        return 1 if t["island"] in player["discovered_islands"] else 0
    return 0


def _check_complete(player: dict, q: dict, state: dict, notes: list) -> None:
    """Marca como concluída quando atinge a quantidade."""
    if state["state"] == "andamento" and state["progress"] >= q["amount"]:
        state["progress"] = q["amount"]
        state["state"] = "concluida"
        note(notes, "quest", "MISSÃO CONCLUÍDA!", f"{q['name']} — resgate a recompensa no painel de Missões.")


def quest_notify(player: dict, objective: str, data: dict, notes: list, world: dict) -> None:
    """Atualiza automaticamente todas as missões em andamento que observam este objetivo."""
    event_id = world["event"]["id"] if world.get("event") else None
    for qid, state in player["quests"].items():
        q = QUEST_BY_ID.get(qid)
        if not q or state["state"] != "andamento" or q["objective"] != objective:
            continue
        if q["event"] and q["event"] != event_id:
            continue
        if objective in SET_OBJECTIVES:
            state["progress"] = max(state["progress"], _set_value(player, q))
        elif _target_matches(q, data):
            state["progress"] += data.get("amount", 1)
        _check_complete(player, q, state, notes)


def accept_quest(player: dict, qid: str, today: str, notes: list) -> None:
    """Disponível -> Em andamento (valida requisitos e se a missão está visível hoje)."""
    q = QUEST_BY_ID.get(qid)
    if not q or qid in player["quests"]:
        raise ValueError("Missão indisponível ou já aceita")
    if q["daily"] and qid not in daily_ids(today):
        raise ValueError("Esta missão diária não está disponível hoje")
    if not requirements_met(player, q):
        raise ValueError("Requisitos da missão não cumpridos")
    state = {"state": "andamento", "progress": 0, "day": today if q["daily"] else None}
    if q["objective"] in SET_OBJECTIVES:
        state["progress"] = _set_value(player, q)
    player["quests"][qid] = state
    note(notes, "info", "Missão aceita", q["name"])
    _check_complete(player, q, state, notes)


def claim_quest(player: dict, qid: str, notes: list) -> None:
    """Concluída -> Recompensa resgatada. O estado impede resgatar duas vezes."""
    q = QUEST_BY_ID.get(qid)
    state = player["quests"].get(qid)
    if not q or not state or state["state"] != "concluida":
        raise ValueError("Recompensa indisponível")
    state["state"] = "resgatada"
    player["money"] += q["reward_money"]
    note(notes, "success", "Recompensa resgatada", f"+{q['reward_money']} PR e +{q['reward_xp']} XP ({q['name']})")
    add_xp(player, q["reward_xp"], notes, "missao")


def quests_view(player: dict, today: str) -> list:
    """Lista de missões visíveis ao jogador com estado e progresso."""
    out = []
    for q in QUESTS + [QUEST_BY_ID[i] for i in daily_ids(today)]:
        st = player["quests"].get(q["id"])
        reqs = requirements_met(player, q)
        if q["hidden"] and not reqs and not st:
            continue
        state = st["state"] if st else ("disponivel" if reqs else "bloqueada")
        out.append({
            "id": q["id"], "name": q["name"], "description": q["description"], "npc": q["npc"], "island": q["island"],
            "category": q["category"], "objective": q["objective"], "amount": q["amount"],
            "progress": st["progress"] if st else 0, "reward_money": q["reward_money"], "reward_xp": q["reward_xp"],
            "state": state, "event": q["event"], "daily": q["daily"],
        })
    return out


def catch_tier(item: dict) -> int:
    """Tier da raridade de um item capturado."""
    return RARITY_BY_ID[item["rarity"]]["tier"]


def maybe_bestiary_complete(player: dict, island_id: str, notes: list, world: dict) -> None:
    """Concede bônus único ao completar 100% do bestiário de uma ilha."""
    quest_notify(player, "bestiary_percent", {"island": island_id}, notes, world)
    flag = f"bestiary_done_{island_id}"
    if bestiary_percent(player, island_id) >= 100 and not player["stats"].get(flag):
        player["stats"][flag] = True
        note(notes, "level", "BESTIÁRIO COMPLETO!", f"{ISLAND_BY_ID[island_id]['name']} 100%! +{BESTIARY_COMPLETE_XP} XP")
        add_xp(player, BESTIARY_COMPLETE_XP, notes, "bestiario")


def species_discovery_xp(item: dict) -> int:
    """XP extra por descobrir uma espécie nova (maior para raridades altas)."""
    return SPECIES_DISCOVERY_XP_PER_TIER * (catch_tier(item) + 1)
