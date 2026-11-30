"""
ShopService — compras, equipamentos, barcos e aquário, 100% validados no servidor.

Categorias aceitas por buy(): "rod" (vara), "bait" (isca), "boat" (barco),
"oxygen" (equipamento de oxigênio) e "decor" (decoração do aquário).

O cliente envia apenas categoria + id + quantidade. Preço, nível mínimo e posse são
conferidos aqui; o dinheiro só é debitado depois de todas as validações passarem.
Equipar apenas troca o item ativo do jogador. O aquário move peixes entre o inventário
e a exposição — nunca cria, duplica ou apaga peixes.
"""
from game.config.equipment_database import (
    ROD_BY_ID, BAIT_BY_ID, BOAT_BY_ID, DECOR_BY_ID, AQUARIUM_CAPACITY,
)
from game.config.oxygen_config import OXYGEN_BY_LEVEL, OXYGEN_EQUIPMENT
from game.services import progression as P


class ShopError(Exception):
    """Erro de regra de loja (vira HTTP 400 com a mensagem em português)."""


def _oxygen_entry(item_id):
    """Aceita o id textual ("respirador_basico") ou o nível ("1") do equipamento de oxigênio."""
    text = str(item_id)
    if text.isdigit():
        return OXYGEN_BY_LEVEL.get(int(text))
    for eq in OXYGEN_EQUIPMENT:
        if eq["id"] == text:
            return eq
    return None


def _resolve(category: str, item_id: str):
    """
    Busca o item e devolve (item, preço, nível mínimo, repetível).
    Lança ShopError se a categoria ou o item não existirem.
    """
    if category == "oxygen":
        item = _oxygen_entry(item_id)
        if not item:
            raise ShopError("Equipamento de oxigênio inexistente.")
        return item, item["price"], item["unlock_level"], False

    tables = {"rod": ROD_BY_ID, "bait": BAIT_BY_ID, "boat": BOAT_BY_ID, "decor": DECOR_BY_ID}
    if category not in tables:
        raise ShopError("Categoria de loja inválida.")
    item = tables[category].get(item_id)
    if not item:
        raise ShopError("Item inexistente nesta loja.")
    # Iscas são consumíveis (compra repetida); os demais são desbloqueios permanentes.
    return item, item["price"], item.get("level", 1), category == "bait"


def _owned(player: dict, category: str, item: dict) -> bool:
    """Confere se o jogador já possui um desbloqueio permanente."""
    if category == "rod":
        return item["id"] in player["rods_owned"]
    if category == "boat":
        return item["id"] in player["boats_owned"]
    if category == "decor":
        return item["id"] in player["decor_owned"]
    if category == "oxygen":
        return item["level"] in player["oxygen_owned"]
    return False


def _grant(player: dict, category: str, item: dict, qty: int) -> None:
    """Aplica a compra ao perfil (soma iscas ou registra o desbloqueio permanente)."""
    if category == "bait":
        player["baits"][item["id"]] = player["baits"].get(item["id"], 0) + qty
    elif category == "rod":
        player["rods_owned"].append(item["id"])
    elif category == "boat":
        player["boats_owned"].append(item["id"])
    elif category == "decor":
        player["decor_owned"].append(item["id"])
    elif category == "oxygen":
        player["oxygen_owned"].append(item["level"])
        player["oxygen_owned"].sort()


def buy(player: dict, category: str, item_id: str, qty: int, notes: list, world: dict) -> dict:
    """Compra um item da loja. Valida item, nível, posse e dinheiro antes de debitar."""
    qty = max(1, int(qty or 1))
    item, price, level, repeatable = _resolve(category, item_id)
    name = item["name"]

    if not repeatable and _owned(player, category, item):
        raise ShopError(f"Você já possui {name}.")
    if player["level"] < level:
        raise ShopError(f"Nível {level} necessário para comprar {name}.")

    total = price * qty
    if player["money"] < total:
        raise ShopError(f"Dinheiro insuficiente: {name} custa {total:,} PR.".replace(",", "."))

    player["money"] -= total
    _grant(player, category, item, qty)
    label = f"{name} x{qty}" if qty > 1 else name
    P.note(notes, "success", "Compra realizada", f"{label} por {total:,} PR.".replace(",", "."))
    # Missões do tipo "compre um equipamento" contam a compra (categoria usada no filtro).
    P.quest_notify(player, "buy_equipment", {"category": category, "amount": 1}, notes, world)
    return {"category": category, "item_id": item["id"], "qty": qty, "spent": total, "money": player["money"]}


def equip(player: dict, category: str, item_id: str, notes: list) -> dict:
    """Equipa vara, isca ou equipamento de oxigênio que o jogador já possua."""
    if category == "rod":
        rod = ROD_BY_ID.get(item_id)
        if not rod:
            raise ShopError("Vara inexistente.")
        if item_id not in player["rods_owned"]:
            raise ShopError("Você ainda não possui esta vara.")
        player["rod_equipped"] = item_id
        P.note(notes, "success", "Vara equipada", rod["name"])
        return {"category": "rod", "equipped": item_id}

    if category == "bait":
        bait = BAIT_BY_ID.get(item_id)
        if not bait:
            raise ShopError("Isca inexistente.")
        if player["baits"].get(item_id, 0) <= 0:
            raise ShopError("Você não tem esta isca.")
        player["bait_equipped"] = item_id
        P.note(notes, "success", "Isca equipada", bait["name"])
        return {"category": "bait", "equipped": item_id}

    if category == "oxygen":
        eq = _oxygen_entry(item_id)
        if not eq:
            raise ShopError("Equipamento de oxigênio inexistente.")
        if eq["level"] not in player["oxygen_owned"]:
            raise ShopError("Você ainda não possui este equipamento.")
        if player["dive"]["active"]:
            raise ShopError("Não é possível trocar o oxigênio durante o mergulho.")
        player["oxygen_equipped"] = eq["level"]
        # Ao trocar para um cilindro menor, o valor atual é limitado à nova capacidade.
        player["oxygen"]["value"] = min(player["oxygen"]["value"], eq["capacity"])
        P.note(notes, "success", "Oxigênio equipado", f"{eq['name']} ({eq['capacity']} unidades)")
        return {"category": "oxygen", "equipped": eq["level"], "capacity": eq["capacity"]}

    raise ShopError("Só é possível equipar vara, isca ou oxigênio.")


def spawn_boat(player: dict, boat_id: str) -> dict:
    """O Arquiteto valida que o barco pertence ao jogador e devolve sua configuração."""
    boat = BOAT_BY_ID.get(boat_id)
    if not boat:
        raise ShopError("Embarcação inexistente.")
    if boat_id not in player["boats_owned"]:
        raise ShopError("Você ainda não possui esta embarcação.")
    return boat


def aquarium_add(player: dict, uid: str, notes: list) -> dict:
    """Move um peixe do inventário para o aquário (respeita a capacidade)."""
    if len(player["aquarium"]) >= AQUARIUM_CAPACITY:
        raise ShopError(f"Aquário cheio ({AQUARIUM_CAPACITY} peixes).")
    index = next((i for i, item in enumerate(player["inventory"]) if item["uid"] == uid), None)
    if index is None:
        raise ShopError("Peixe não encontrado no inventário.")
    item = player["inventory"].pop(index)
    player["aquarium"].append(item)
    P.note(notes, "success", "Peixe no aquário", f"{item['name']} agora está em exibição.")
    return {"uid": uid, "aquarium": len(player["aquarium"])}


def aquarium_remove(player: dict, uid: str, notes: list) -> dict:
    """Devolve um peixe do aquário para o inventário (se houver espaço)."""
    index = next((i for i, item in enumerate(player["aquarium"]) if item["uid"] == uid), None)
    if index is None:
        raise ShopError("Peixe não encontrado no aquário.")
    if len(player["inventory"]) >= P.inventory_capacity(player):
        raise ShopError("Inventário cheio! Venda peixes ou amplie com um barco maior.")
    item = player["aquarium"].pop(index)
    player["inventory"].append(item)
    P.note(notes, "info", "Peixe retirado", f"{item['name']} voltou para o inventário.")
    return {"uid": uid, "aquarium": len(player["aquarium"])}
