"""
Rotas do jogo ("Remotes"). Todas ficam sob /api (montadas no api_router em server.py).

Padrão de toda ação: run_action() trava o jogador, carrega o perfil, aplica recuperação de
oxigênio e reinício de diárias, executa a função do serviço, salva UMA vez e devolve
{player, notes, data}. Erros de regra viram HTTP 400 com mensagem em português.
"""
import time
from fastapi import APIRouter, HTTPException

from lib.dates import today_iso
from models.game import (
    PlayerReq, PositionReq, ClueReq, CastIdReq, ResolveReq, SellReq, BuyReq, EquipReq, QuestReq, UidReq,
    BoatReq, DepthReq, EncounterResolveReq, ActionResult,
)
from game.config.island_config import ISLANDS
from game.config.fish_database import FISH
from game.config.rarity_config import RARITIES
from game.config.mutation_config import MUTATIONS
from game.config.equipment_database import RODS, BAITS, BOATS, DECOR, AQUARIUM_CAPACITY
from game.config.oxygen_config import (
    OXYGEN_EQUIPMENT, NO_EQUIPMENT, DEPTH_LAYERS, DROWNING, OXYGEN_PRICE_MULTIPLIER, RECOVERY_RATE,
)
from game.config.xp_config import XP_TABLE
from game.config.event_config import EVENTS
from game.config import fishing_difficulty_config as FDC
from game.services import data_service as D, world_service, fishing_service, shop_service, uranium_service
from game.services import oxygen_service, final_encounter_service as FE, progression as P
from game.services.rarity_system import rarity_distribution

router = APIRouter()
RULE_ERRORS = (fishing_service.FishingError, shop_service.ShopError, uranium_service.UraniumError,
               oxygen_service.OxygenError, FE.EncounterError, ValueError)


def player_view(player: dict, today: str) -> dict:
    """Converte o documento salvo na visão enviada ao cliente (com campos calculados)."""
    return {
        **{k: player[k] for k in (
            "id", "money", "discovered_islands", "inventory", "bestiary", "aquarium", "decor_owned", "totems",
            "rods_owned", "rod_equipped", "baits", "bait_equipped", "boats_owned", "oxygen_owned", "oxygen_equipped",
            "clues", "layers_reached", "stats", "records", "last_safe_point", "leviathan_defeated")},
        "level": P.level_progress(player),
        "inventory_capacity": P.inventory_capacity(player),
        "bestiary_percent": {i["id"]: P.bestiary_percent(player, i["id"]) for i in ISLANDS},
        "bestiary_overall": P.bestiary_overall(player),
        "aquarium_capacity": AQUARIUM_CAPACITY,
        "oxygen": oxygen_service.status(player),
        "quests": P.quests_view(player, today),
        "encounter": FE.requirements(player),
    }


async def run_action(pid: str, fn, create: bool = False) -> dict:
    """Executa uma ação com trava por jogador e salvamento único (anti-duplicação)."""
    async with D.player_lock(pid):
        player = await D.load_player(pid, create=create)
        world = world_service.world_state()
        today = today_iso()
        notes: list = []
        oxygen_service.recover(player, time.time())
        P.ensure_daily(player, today)
        try:
            data = fn(player, notes, world, today) or {}
        except RULE_ERRORS as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        await D.save_player(player)
        return {"player": player_view(player, today), "notes": notes, "data": data}


# ------------------------------- Configuração e mundo -------------------------------
@router.get("/config")
async def get_config():
    """Toda a configuração compartilhada (o cliente NÃO duplica tabelas)."""
    return {
        "islands": ISLANDS, "fish": FISH, "rarities": RARITIES, "mutations": MUTATIONS,
        "rods": RODS, "baits": BAITS, "boats": BOATS, "decor": DECOR,
        "oxygen_equipment": OXYGEN_EQUIPMENT, "no_equipment": NO_EQUIPMENT, "depth_layers": DEPTH_LAYERS,
        "drowning": DROWNING, "oxygen_price_multiplier": OXYGEN_PRICE_MULTIPLIER, "oxygen_recovery": RECOVERY_RATE,
        "xp_table": XP_TABLE, "events": EVENTS, "rarity_distribution": rarity_distribution(0),
        "difficulty": {"base": FDC.BASE, "rarity": FDC.RARITY_DIFFICULTY, "behaviors": FDC.BEHAVIORS,
                       "hook_window": FDC.HOOK_WINDOW_SECONDS, "max_seconds": FDC.MAX_MINIGAME_SECONDS},
        "leviathan": {k: v for k, v in FE.LEVIATHAN.items()},
    }


@router.get("/world")
async def get_world():
    """Horário, clima por ilha e evento mundial ativo (igual para todos os jogadores)."""
    return world_service.world_state()


# ------------------------------- Jogador / descoberta -------------------------------
@router.post("/player/init", response_model=ActionResult)
async def init_player(req: PlayerReq):
    """Carrega (ou cria) o perfil salvo do jogador."""
    return await run_action(req.player_id, lambda p, n, w, t: {}, create=True)


@router.post("/discover", response_model=ActionResult)
async def discover(req: PositionReq):
    """DiscoveryService: XP único ao chegar em uma ilha nova."""
    return await run_action(req.player_id, lambda p, n, w, t: {"island": P.discover(p, req.x, req.z, n, w)})


@router.post("/clue", response_model=ActionResult)
async def clue(req: ClueReq):
    """Coleta uma pista do Leviatã (valida proximidade)."""
    def act(p, n, w, t):
        if not P.claim_clue(p, req.island_id, req.x, req.z, n):
            raise ValueError("Nenhuma pista nova ao alcance.")
    return await run_action(req.player_id, act)


# ------------------------------- Pesca (FishRequest) -------------------------------
@router.post("/fishing/cast", response_model=ActionResult)
async def fishing_cast(req: PositionReq):
    return await run_action(req.player_id, lambda p, n, w, t: fishing_service.cast(p, req.x, req.z, w))


@router.post("/fishing/shake", response_model=ActionResult)
async def fishing_shake(req: CastIdReq):
    """Jogador clica em AGITAR. O servidor valida e reduz o tempo até a mordida."""
    return await run_action(req.player_id, lambda p, n, w, t: fishing_service.shake(p, req.cast_id, w))


@router.post("/fishing/hook", response_model=ActionResult)
async def fishing_hook(req: CastIdReq):
    return await run_action(req.player_id, lambda p, n, w, t: fishing_service.hook(p, req.cast_id, w))


@router.post("/fishing/resolve", response_model=ActionResult)
async def fishing_resolve(req: ResolveReq):
    return await run_action(req.player_id, lambda p, n, w, t: fishing_service.resolve(p, req.cast_id, n, w, req.log))


# ------------------------------- Economia (SellRequest / lojas) -------------------------------
@router.post("/sell", response_model=ActionResult)
async def sell(req: SellReq):
    """Vendedor: preço calculado no servidor."""
    return await run_action(req.player_id, lambda p, n, w, t: {"earned": P.sell(p, req.uids, n, w)})


@router.post("/shop/buy", response_model=ActionResult)
async def shop_buy(req: BuyReq):
    return await run_action(req.player_id, lambda p, n, w, t: shop_service.buy(p, req.category, req.item_id, req.qty, n, w))


@router.post("/equip", response_model=ActionResult)
async def equip(req: EquipReq):
    return await run_action(req.player_id, lambda p, n, w, t: shop_service.equip(p, req.category, req.item_id, n))


@router.post("/boat/spawn", response_model=ActionResult)
async def boat_spawn(req: BoatReq):
    """BoatRequest: o Arquiteto valida o barco desbloqueado."""
    return await run_action(req.player_id, lambda p, n, w, t: {"boat": shop_service.spawn_boat(p, req.boat_id)})


# ------------------------------- Missões (QuestRequest) -------------------------------
@router.post("/quests/accept", response_model=ActionResult)
async def quest_accept(req: QuestReq):
    return await run_action(req.player_id, lambda p, n, w, t: P.accept_quest(p, req.quest_id, t, n))


@router.post("/quests/claim", response_model=ActionResult)
async def quest_claim(req: QuestReq):
    return await run_action(req.player_id, lambda p, n, w, t: P.claim_quest(p, req.quest_id, n))


# ------------------------------- Aquário -------------------------------
@router.post("/aquarium/add", response_model=ActionResult)
async def aquarium_add(req: UidReq):
    return await run_action(req.player_id, lambda p, n, w, t: shop_service.aquarium_add(p, req.uid, n))


@router.post("/aquarium/remove", response_model=ActionResult)
async def aquarium_remove(req: UidReq):
    return await run_action(req.player_id, lambda p, n, w, t: shop_service.aquarium_remove(p, req.uid, n))


# ------------------------------- Urânio / Totem da Radiação -------------------------------
@router.post("/uranium/totem", response_model=ActionResult)
async def uranium_totem(req: PlayerReq):
    """NPC radioativo das Minas: troca 5 Urânios Míticos pelo Totem da Radiação."""
    return await run_action(req.player_id, lambda p, n, w, t: uranium_service.exchange_totem(p, n))


@router.post("/totem/radiativo", response_model=ActionResult)
async def totem_radiativo(req: PlayerReq):
    """Ativa o totem e inicia o Evento Radiativo global para todos os jogadores."""
    return await run_action(req.player_id, lambda p, n, w, t: uranium_service.activate_totem(p, n, w))


# ------------------------------- Oxigênio (OxygenUpdate) -------------------------------
@router.post("/oxygen/dive/start", response_model=ActionResult)
async def dive_start(req: PlayerReq):
    return await run_action(req.player_id, lambda p, n, w, t: oxygen_service.start_dive(p, n))


@router.post("/oxygen/tick", response_model=ActionResult)
async def oxygen_tick(req: DepthReq):
    return await run_action(req.player_id, lambda p, n, w, t: oxygen_service.tick(p, req.depth, n, w))


@router.post("/oxygen/dive/end", response_model=ActionResult)
async def dive_end(req: PlayerReq):
    return await run_action(req.player_id, lambda p, n, w, t: oxygen_service.end_dive(p, n))


# ------------------------------- Leviatã -------------------------------
@router.post("/encounter/start", response_model=ActionResult)
async def encounter_start(req: PlayerReq):
    return await run_action(req.player_id, lambda p, n, w, t: FE.start(p, n))


@router.post("/encounter/resolve", response_model=ActionResult)
async def encounter_resolve(req: EncounterResolveReq):
    return await run_action(req.player_id, lambda p, n, w, t: FE.resolve(p, req.encounter_id, n, w, req.log))
