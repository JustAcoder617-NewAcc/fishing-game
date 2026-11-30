"""
OxygenService + DrowningService — sobrevivência subaquática controlada pelo servidor.

Fluxo:
- start_dive(): só na Ilha dos 7 Abismos. Ativa a sessão de mergulho.
- tick(depth): o cliente informa a profundidade desejada ~1×/s. O servidor:
    1. limita a variação de profundidade pela velocidade máxima (anti-teleporte);
    2. calcula o consumo com CalculateOxygenConsumption() usando o tempo REAL decorrido
       (parar de enviar ticks não economiza oxigênio);
    3. aplica dano progressivo quando o oxigênio zera (DrowningSystem);
    4. registra tempo por camada (missões de sobrevivência) e camadas alcançadas (XP/missões);
    5. em caso de morte: encerra o mergulho, reposiciona no último ponto seguro e notifica.
- Fora d'água o oxigênio recupera gradualmente (RECOVERY_RATE), nunca instantaneamente.
"""
import time

from game.config.oxygen_config import (
    OXYGEN_BY_LEVEL, NO_EQUIPMENT, DEPTH_LAYERS, MAX_DEPTH, RECOVERY_RATE, BASE_DESCENT_SPEED,
    DESCENT_TOLERANCE, DROWNING, CalculateOxygenConsumption, layer_for_depth,
)
from game.config.equipment_database import BOAT_BY_ID
from game.config.island_config import ISLAND_BY_ID
from game.config.xp_config import LAYER_EXPLORE_XP
from game.services import equipment_service, progression as P
from game.services.island_service import world_pos


class OxygenError(Exception):
    """Erro de regra de mergulho (HTTP 400)."""


def equipment(player: dict) -> dict:
    """Equipamento de oxigênio equipado (ou pulmões se nenhum/não possuído)."""
    return equipment_service.oxygen_for(player)


def descent_speed(player: dict) -> float:
    """Velocidade de descida: a melhor entre os barcos possuídos (submarino desce mais rápido)."""
    return max([BOAT_BY_ID[b]["descent"] for b in player["boats_owned"] if b in BOAT_BY_ID] or [BASE_DESCENT_SPEED])


def recover(player: dict, now: float) -> None:
    """Recuperação gradual fora d'água (chamada em toda leitura do perfil)."""
    ox = player["oxygen"]
    cap = equipment(player)["capacity"]
    if player["dive"]["active"]:
        ox["value"] = min(ox["value"], cap)
        return
    dt = max(0.0, now - ox["updated_at"])
    ox["value"] = min(cap, ox["value"] + RECOVERY_RATE * dt)
    ox["health"] = min(DROWNING["max_health"], ox["health"] + DROWNING["health_regen"] * dt)
    ox["updated_at"] = now


def status(player: dict) -> dict:
    """Resumo do oxigênio para a HUD (capacidade, %, alerta, camada, consumo atual)."""
    eq = equipment(player)
    ox, dive = player["oxygen"], player["dive"]
    pct = round(ox["value"] / eq["capacity"] * 100, 1) if eq["capacity"] else 0
    alert = "normal"
    if pct <= 0:
        alert = "critico"
    elif pct <= DROWNING["sound_alert_pct"]:
        alert = "perigo"
    elif pct <= DROWNING["visual_alert_pct"]:
        alert = "baixo"
    layer = layer_for_depth(dive["depth"]) if dive["active"] and dive["depth"] > 0 else None
    return {
        "value": round(ox["value"], 2), "capacity": eq["capacity"], "percent": pct, "health": round(ox["health"], 1),
        "alert": alert, "equipment_level": eq["level"], "equipment_name": eq["name"],
        "diving": dive["active"], "depth": round(dive["depth"], 1), "layer": layer["layer"] if layer else 0,
        "layer_name": layer["name"] if layer else "Superfície",
        "consumption": CalculateOxygenConsumption(dive["depth"], eq) if dive["active"] else 0,
        "recommended_ok": (layer is None) or eq["level"] >= layer["layer"],
        "descent_speed": descent_speed(player), "max_depth": MAX_DEPTH,
    }


def start_dive(player: dict, notes: list) -> None:
    """Inicia o mergulho na cratera (exige a Ilha dos 7 Abismos descoberta)."""
    if "abismos" not in player["discovered_islands"]:
        raise OxygenError("Descubra a Ilha dos 7 Abismos primeiro.")
    if player["dive"]["active"]:
        return
    # O cilindro equipado precisa existir em oxygen_owned (não confia no perfil do cliente).
    eq = equipment_service.require_oxygen(player)
    now = time.time()
    recover(player, now)
    player["dive"].update({"active": True, "depth": 0.0, "last_tick": now, "encounter": None})
    P.note(notes, "info", "Mergulho iniciado", f"Equipamento: {eq['name']} ({eq['capacity']} unidades). Planeje o retorno!")


def _die(player: dict, notes: list, now: float) -> None:
    """Morte por afogamento: não perde equipamentos, dinheiro nem bestiário."""
    isl = ISLAND_BY_ID["abismos"]
    player["dive"].update({"active": False, "depth": 0.0, "encounter": None})
    player["oxygen"].update({"value": equipment(player)["capacity"] * 0.25, "health": DROWNING["max_health"], "updated_at": now})
    player["last_safe_point"] = list(world_pos(isl, isl["npcs"]["descent"]))
    player["stats"]["deaths"] += 1
    player["pending_cast"] = None
    P.note(notes, "death", "VOCÊ MORREU", "Você morreu por falta de oxigênio. Reapareceu no último ponto seguro.")


def tick(player: dict, requested_depth: float, notes: list, world: dict) -> dict:
    """Atualiza o oxigênio no servidor. Retorna {'died': bool}."""
    now = time.time()
    dive = player["dive"]
    if not dive["active"]:
        recover(player, now)
        return {"died": False}
    # O consumo usa o tempo REAL decorrido (não enviar ticks não economiza oxigênio).
    # Já o deslocamento usa no máximo 30 s por tick para impedir teleporte de profundidade.
    elapsed = max(0.0, now - dive["last_tick"])
    move_dt = min(30.0, elapsed)
    dive["last_tick"] = now
    prev = dive["depth"]
    max_change = descent_speed(player) * DESCENT_TOLERANCE * move_dt + 3
    new_depth = max(0.0, min(MAX_DEPTH, max(prev - max_change, min(prev + max_change, requested_depth))))
    dive["depth"] = new_depth
    dive["max_depth"] = max(dive["max_depth"], new_depth)

    # Se o jogador subir para fora do Abismo Final, o Leviatã escapa (evita lutar e fugir).
    if dive.get("encounter") and new_depth < DEPTH_LAYERS[-1]["min"]:
        dive["encounter"] = None
        P.note(notes, "warning", "O Leviatã voltou para a escuridão", "Você deixou o Abismo Final e o encontro foi cancelado.")

    eq = equipment(player)
    ox = player["oxygen"]
    rate = CalculateOxygenConsumption((prev + new_depth) / 2, eq)
    ox["value"] -= rate * elapsed
    if ox["value"] <= 0:
        drowning_time = (-ox["value"] / rate) if rate > 0 else elapsed
        ox["value"] = 0.0
        ox["health"] -= DROWNING["damage_per_second"] * min(elapsed, drowning_time)
    elif new_depth <= 0.5:
        ox["value"] = min(eq["capacity"], ox["value"] + RECOVERY_RATE * elapsed)  # na superfície da cratera respira
    ox["updated_at"] = now

    if new_depth > 0:
        layer = layer_for_depth(new_depth)
        P.quest_notify(player, "survive", {"layer": layer["layer"], "amount": elapsed}, notes, world)
        for lyr in DEPTH_LAYERS:
            if lyr["layer"] <= layer["layer"] and lyr["layer"] not in player["layers_reached"]:
                player["layers_reached"].append(lyr["layer"])
                P.note(notes, "island", "NOVA PROFUNDIDADE!", f"Você alcançou o {lyr['name']}! +{LAYER_EXPLORE_XP * lyr['layer']} XP")
                P.add_xp(player, LAYER_EXPLORE_XP * lyr["layer"], notes, "camada")
                P.quest_notify(player, "reach_layer", {"layer": lyr["layer"]}, notes, world)

    if ox["health"] <= 0:
        _die(player, notes, now)
        return {"died": True}
    return {"died": False}


def end_dive(player: dict, notes: list) -> None:
    """Encerra o mergulho — só é permitido perto da superfície."""
    if not player["dive"]["active"]:
        return
    if player["dive"]["depth"] > 12:
        raise OxygenError("Suba até a superfície antes de sair do mergulho.")
    player["dive"].update({"active": False, "depth": 0.0, "encounter": None})
    player["oxygen"]["updated_at"] = time.time()
    P.note(notes, "info", "Mergulho encerrado", "Seu oxigênio vai se recuperar gradualmente.")
