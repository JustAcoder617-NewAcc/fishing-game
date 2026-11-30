"""
Modelos Pydantic v2 do jogo (corpos de requisição e respostas).
Cada modelo de resposta tem uma interface TypeScript espelhada em frontend/src/types/game.ts —
ao alterar um, altere o outro na mesma edição.
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ------------------------- Requisições -------------------------
class PlayerReq(BaseModel):
    player_id: str = Field(min_length=6, max_length=64)


class PositionReq(PlayerReq):
    x: float = Field(ge=-5000, le=5000, allow_inf_nan=False)
    z: float = Field(ge=-5000, le=5000, allow_inf_nan=False)


class ClueReq(PositionReq):
    island_id: str = Field(min_length=1, max_length=64)


class CastIdReq(PlayerReq):
    cast_id: str = Field(min_length=1, max_length=128)


class MinigameTick(BaseModel):
    t: float = Field(ge=0, allow_inf_nan=False)
    bar: float = Field(ge=0, le=1, allow_inf_nan=False)
    fish: float = Field(ge=0, le=1, allow_inf_nan=False)
    progress: float = Field(ge=0, le=1, allow_inf_nan=False)
    holding: bool


class ResolveReq(CastIdReq):
    log: List[MinigameTick] = Field(default_factory=list)


class SellReq(PlayerReq):
    uids: Optional[List[str]] = Field(default=None, max_length=10000)  # None = vender tudo


class BuyReq(PlayerReq):
    category: str = Field(min_length=1, max_length=32)
    item_id: str = Field(min_length=1, max_length=64)
    qty: int = Field(default=1, ge=1, le=9999)


class EquipReq(PlayerReq):
    category: str = Field(min_length=1, max_length=32)
    item_id: str = Field(min_length=1, max_length=64)


class QuestReq(PlayerReq):
    quest_id: str = Field(min_length=1, max_length=64)


class UidReq(PlayerReq):
    uid: str = Field(min_length=1, max_length=128)


class BoatReq(PlayerReq):
    boat_id: str = Field(min_length=1, max_length=64)


class DepthReq(PlayerReq):
    depth: float = Field(ge=0, le=5000, allow_inf_nan=False)


class EncounterResolveReq(PlayerReq):
    encounter_id: str = Field(min_length=1, max_length=128)
    log: List[MinigameTick] = Field(default_factory=list)


# ------------------------- Respostas -------------------------
class FishItem(BaseModel):
    uid: str
    fish_id: str
    name: str
    species_name: str
    island_id: str
    rarity: str
    weight: float
    mutation: Optional[str] = None
    mutation_color: Optional[str] = None
    value: int
    caught_at: float
    shape: str
    colors: List[str]
    trophy: bool = False


class BestiaryEntry(BaseModel):
    count: int
    record_weight: float
    mutations: List[str]


class OxygenStatus(BaseModel):
    value: float
    capacity: float
    percent: float
    health: float
    alert: str
    equipment_level: int
    equipment_name: str
    diving: bool
    depth: float
    layer: int
    layer_name: str
    consumption: float
    recommended_ok: bool
    descent_speed: float
    max_depth: float


class QuestView(BaseModel):
    id: str
    name: str
    description: str
    npc: str
    island: str
    category: str
    objective: str
    amount: float
    progress: float
    reward_money: int
    reward_xp: int
    state: str
    event: Optional[str] = None
    daily: bool


class LevelInfo(BaseModel):
    level: int
    xp: int
    current_level_xp: int
    next_level_xp: int


class EncounterReq(BaseModel):
    clues: int
    clues_required: int
    level_ok: bool
    min_level: int
    in_final_layer: bool
    defeated: bool


class PlayerView(BaseModel):
    id: str
    money: int
    level: LevelInfo
    discovered_islands: List[str]
    inventory: List[FishItem]
    inventory_capacity: int
    bestiary: Dict[str, BestiaryEntry]
    bestiary_percent: Dict[str, float]
    bestiary_overall: float
    aquarium: List[FishItem]
    aquarium_capacity: int
    decor_owned: List[str]
    totems: List[str]
    rods_owned: List[str]
    rod_equipped: str
    baits: Dict[str, int]
    bait_equipped: str
    boats_owned: List[str]
    oxygen_owned: List[int]
    oxygen_equipped: int
    oxygen: OxygenStatus
    quests: List[QuestView]
    clues: List[str]
    layers_reached: List[int]
    stats: Dict[str, Any]
    records: Dict[str, Any]
    last_safe_point: List[float]
    leviathan_defeated: bool
    encounter: EncounterReq


class Note(BaseModel):
    kind: str
    title: str
    message: str


class ActionResult(BaseModel):
    player: PlayerView
    notes: List[Note]
    data: Dict[str, Any] = {}
