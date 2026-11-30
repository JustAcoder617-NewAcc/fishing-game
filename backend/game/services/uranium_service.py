"""
UraniumService — troca de Urânio Mítico pelo Totem da Radiação e ativação do evento global.

Regras (100% validadas no servidor):
- O NPC radioativo das Minas de Poder troca 5 Urânios Míticos do INVENTÁRIO pelo totem.
- O jogador só pode possuir um Totem da Radiação (a troca é única).
- Ativar o totem inicia o evento "radiativo" para TODO o servidor durante a duração dele.
- O totem NÃO é consumido na ativação; só é possível ativar quando não há evento ativo.
- A troca consome os 5 primeiros urânios encontrados (peixes no aquário não contam).
"""
import time

from game.services import progression as P, world_service

URANIUM_ID = "uranio"
TOTEM_ID = "radiacao"
EVENT_ID = "radiativo"
URANIUM_COST = 5


class UraniumError(Exception):
    """Erro de regra do urânio/totem (vira HTTP 400 com a mensagem em português)."""


def _uranium_items(player: dict) -> list:
    """Peixes de urânio presentes no inventário (mutados também contam)."""
    return [item for item in player["inventory"] if item.get("fish_id") == URANIUM_ID]


def exchange_totem(player: dict, notes: list) -> dict:
    """Troca 5 Urânios Míticos pelo Totem da Radiação (uma única vez por jogador)."""
    if "minas" not in player.get("discovered_islands", []):
        raise UraniumError("Descubra as Minas de Poder antes de negociar com o minerador radioativo.")
    if TOTEM_ID in player["totems"]:
        raise UraniumError("Você já possui o Totem da Radiação.")
    uranium = _uranium_items(player)
    if len(uranium) < URANIUM_COST:
        raise UraniumError(
            f"Você precisa de {URANIUM_COST} Urânios Míticos para a troca (possui {len(uranium)})."
        )
    consumed = {item["uid"] for item in uranium[:URANIUM_COST]}
    player["inventory"] = [item for item in player["inventory"] if item["uid"] not in consumed]
    player["totems"].append(TOTEM_ID)
    P.note(notes, "success", "Totem da Radiação adquirido!",
           "Segure o totem para iniciar o Evento Radiativo em todo o servidor.")
    return {
        "totem": TOTEM_ID,
        "uranium_spent": URANIUM_COST,
        "uranium_left": len(uranium) - URANIUM_COST,
        "totems": list(player["totems"]),
    }


def activate_totem(player: dict, notes: list, world: dict) -> dict:
    """Ativa o totem e força o evento radiativo global (bloqueado se já houver evento)."""
    if TOTEM_ID not in player["totems"]:
        raise UraniumError("Você ainda não possui o Totem da Radiação.")
    if world.get("event"):
        raise UraniumError("Já existe um evento mundial ativo. Aguarde ele terminar.")
    event, ends_at = world_service.force_event(EVENT_ID, time.time())
    P.note(notes, "danger", "EVENTO RADIATIVO INICIADO!", event["message"])
    return {"event": event, "event_ends_at": ends_at, "totem": TOTEM_ID}
