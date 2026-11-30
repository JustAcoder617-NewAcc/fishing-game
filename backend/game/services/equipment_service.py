"""
EquipmentService — validações de posse/uso de equipamentos no SERVIDOR (anti-trapaça).

O cliente nunca decide o que está equipado: toda ação que usa vara, isca, barco, oxigênio
ou totem passa por aqui. As checagens impedem, por exemplo, pescar com uma vara que não foi
comprada ou ativar um totem que não está no perfil.

EquipmentError herda de ValueError, então o run_action() das rotas já converte em HTTP 400.
"""
from game.config.equipment_database import ROD_BY_ID, BAIT_BY_ID, BOAT_BY_ID
from game.config.oxygen_config import OXYGEN_BY_LEVEL, NO_EQUIPMENT


class EquipmentError(ValueError):
    """Equipamento ausente, inválido ou não possuído (vira HTTP 400)."""


def rod_for(player: dict, rod_id: str | None = None) -> dict:
    """Retorna a vara configurada e confirma que ela está em rods_owned."""
    rid = rod_id if rod_id is not None else player.get("rod_equipped")
    rod = ROD_BY_ID.get(rid)
    if not rod:
        raise EquipmentError("Vara inexistente ou inválida.")
    if rid not in player.get("rods_owned", []):
        raise EquipmentError("Você não possui esta vara. Compre-a na loja antes de usar.")
    return rod


def bait_for(player: dict, bait_id: str | None = None, require_quantity: bool = True) -> dict:
    """Retorna a isca configurada e confirma que existe no inventário (quantidade > 0)."""
    bid = bait_id if bait_id is not None else player.get("bait_equipped")
    bait = BAIT_BY_ID.get(bid)
    if not bait:
        raise EquipmentError("Isca inexistente ou inválida.")
    if require_quantity and player.get("baits", {}).get(bid, 0) <= 0:
        raise EquipmentError("Você não tem essa isca no inventário.")
    return bait


def bait_config(bait_id: str) -> dict:
    """Isca usada no snapshot do arremesso (já foi paga no cast; não exige estoque atual)."""
    bait = BAIT_BY_ID.get(bait_id)
    if not bait:
        raise EquipmentError("Isca inexistente ou inválida.")
    return bait


def boat_for(player: dict, boat_id: str) -> dict:
    """Retorna o barco e confirma que o jogador o desbloqueou."""
    boat = BOAT_BY_ID.get(boat_id)
    if not boat:
        raise EquipmentError("Embarcação inexistente.")
    if boat_id not in player.get("boats_owned", []):
        raise EquipmentError("Você ainda não possui esta embarcação.")
    return boat


def oxygen_for(player: dict) -> dict:
    """Equipamento de oxigênio equipado; se não foi comprado, cai para os pulmões."""
    level = player.get("oxygen_equipped", 0)
    if level in (None, 0):
        return NO_EQUIPMENT
    eq = OXYGEN_BY_LEVEL.get(level)
    if not eq or level not in player.get("oxygen_owned", []):
        return NO_EQUIPMENT
    return eq


def require_oxygen(player: dict) -> dict:
    """Como oxygen_for, mas lança erro se o nível equipado não pertence ao jogador."""
    level = player.get("oxygen_equipped", 0)
    if level in (None, 0):
        return NO_EQUIPMENT
    eq = OXYGEN_BY_LEVEL.get(level)
    if not eq or level not in player.get("oxygen_owned", []):
        raise EquipmentError("Equipamento de oxigênio inválido ou não possuído.")
    return eq


def require_totem(player: dict, totem_id: str) -> None:
    """Confirma que o totem foi realmente obtido pelo jogador (perfil do servidor)."""
    if not totem_id or totem_id not in player.get("totems", []):
        raise EquipmentError("Você ainda não possui este totem.")
