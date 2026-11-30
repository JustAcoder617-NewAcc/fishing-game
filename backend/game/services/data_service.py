"""
DataService — carrega, cria e salva o perfil do jogador no MongoDB (equivalente ao DataStoreService).

Segurança e integridade:
- player_lock(pid): trava assíncrona por jogador. Toda ação que altera o perfil roda dentro
  dela, impedindo que duas requisições simultâneas dupliquem recompensas.
- migrate(): preenche campos novos em perfis antigos -> preserva dados durante atualizações.
- Salvamento com replace_one(upsert) em uma única operação atômica por documento.
"""
import asyncio
import time
from collections import defaultdict
from fastapi import HTTPException

from lib.db import db
from game.config.equipment_database import STARTING_MONEY, STARTING_BAITS

_locks: dict = defaultdict(asyncio.Lock)


def player_lock(pid: str) -> asyncio.Lock:
    """Retorna a trava exclusiva do jogador (serializa ações concorrentes)."""
    return _locks[pid]


def default_player(pid: str) -> dict:
    """Estado inicial: vara básica, iscas iniciais, dinheiro inicial, inventário e bestiário vazios."""
    now = time.time()
    return {
        "id": pid, "created_at": now, "schema_version": 1,
        "money": STARTING_MONEY, "xp": 0, "level": 1,
        "discovered_islands": [], "inventory": [], "bestiary": {}, "aquarium": [], "decor_owned": [], "totems": [],
        "rods_owned": ["inicial"], "rod_equipped": "inicial",
        "baits": dict(STARTING_BAITS), "bait_equipped": "inicial",
        "boats_owned": ["basico"], "oxygen_owned": [], "oxygen_equipped": 0,
        "quests": {}, "clues": [], "layers_reached": [],
        "stats": {"caught": 0, "sold": 0, "earned": 0, "deaths": 0, "mutations": 0},
        "records": {"heaviest": None, "most_valuable": None},
        "last_safe_point": [0, 74],
        # Oxigênio: valor atual, vida e sessão de mergulho controlados pelo servidor.
        "oxygen": {"value": 40.0, "health": 100.0, "updated_at": now},
        "dive": {"active": False, "depth": 0.0, "last_tick": now, "max_depth": 0.0, "encounter": None},
        "pending_cast": None, "leviathan_defeated": False, "uid_counter": 0,
    }


def migrate(player: dict) -> dict:
    """Adiciona chaves que faltarem (perfis salvos em versões anteriores continuam válidos)."""
    base = default_player(player["id"])
    for key, value in base.items():
        if key not in player:
            player[key] = value
    return player


async def load_player(pid: str, create: bool = False) -> dict:
    """Busca o perfil; cria um novo se create=True. Lança 404 se não existir."""
    if not pid or len(pid) > 64:
        raise HTTPException(status_code=400, detail="ID de jogador inválido")
    doc = await db.players.find_one({"id": pid}, {"_id": 0})
    if not doc:
        if not create:
            raise HTTPException(status_code=404, detail="Jogador não encontrado")
        doc = default_player(pid)
        await db.players.insert_one(dict(doc))
    return migrate(doc)


async def save_player(player: dict) -> None:
    """Grava o documento completo do jogador (operação atômica por documento)."""
    player.pop("_id", None)
    await db.players.replace_one({"id": player["id"]}, player, upsert=True)


def next_uid(player: dict) -> str:
    """Gera um identificador único e sequencial para cada peixe capturado (evita duplicação)."""
    player["uid_counter"] = player.get("uid_counter", 0) + 1
    return f"{player['id'][:8]}-{player['uid_counter']}"
