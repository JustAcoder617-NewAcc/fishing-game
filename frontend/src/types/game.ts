// Interfaces TypeScript espelhando os modelos Pydantic (backend/models/game.py) e a
// configuração enviada por GET /api/config. Ao mudar um modelo no Python, mude aqui também.

export interface Rarity { id: string; name: string; weight: number; tier: number; value_mult: number; xp: number; color: string }
export interface Mutation { id: string; name: string; multiplier: number; color: string; particle: string; description: string; global?: boolean; random_color?: boolean }
export interface Habitat { id: string; name: string; x: number; z: number; r: number }
export interface Island {
  id: string; name: string; theme: string; x: number; z: number; radius: number; inner_radius?: number;
  zone_radius: number; height: number; mutation: string; mutation_chance: number; discovery_xp: number;
  accent: string; water: string; music: string; description: string;
  npcs: Record<string, [number, number]>; dock: [number, number];
  clue: { pos: [number, number]; text: string }; habitats?: Habitat[]; weathers: string[];
}
export interface FishDef {
  id: string; name: string; island: string; rarity: string; min_weight: number; max_weight: number;
  base_value: number; behavior: string; shape: string; colors: [string, string]; description: string;
  habitat: string; layer: number; secret: boolean; special_chance?: number; conditions: Record<string, unknown>;
}
export interface Rod { id: string; name: string; dominio: number; luck: number; bar_width: number; lure: number; price: number; level: number; shop: string; color: string }
export interface Bait { id: string; name: string; luck: number; bite: number; mutation_bonus: number; price: number; level: number; description: string }
export interface Boat { id: string; name: string; speed: number; resistance: number; capacity: number; descent: number; price: number; level: number; color: string; kind: string }
export interface Decor { id: string; name: string; price: number; color: string }
export interface OxygenEquipment {
  level: number; id: string; name: string; capacity: number; efficiency: number; recommended_layer: number;
  unlock_level: number; color: string; price: number; fibonacci: number;
}
export interface DepthLayer { layer: number; id: string; name: string; min: number; max: number; rate: number; label: string; fog: string }
export interface WorldEvent {
  id: string; name: string; island: string | null; rarity_boost: number; mutation_boost: number; weather: string | null; message: string;
  global?: boolean; luck_multiplier?: number; global_mutation?: string | null; global_mutation_chance?: number;
  totem_only?: boolean; duration?: number;
}
export interface LeviathanPhase { name: string; fish_speed: number; intensity: number; direction_changes: number; lunge_chance: number }
export interface LeviathanConfig {
  name: string; title: string; length_m: number; min_level: number; clues_required: number;
  phases: LeviathanPhase[]; catch_rate: number; loss_rate: number; start_progress: number; bar_width: number;
  player_gravity: number; player_force: number; min_duration: number; max_duration: number;
}
export interface GameConfig {
  islands: Island[]; fish: FishDef[]; rarities: Rarity[]; mutations: Record<string, Mutation>;
  rods: Rod[]; baits: Bait[]; boats: Boat[]; decor: Decor[];
  oxygen_equipment: OxygenEquipment[]; no_equipment: OxygenEquipment; depth_layers: DepthLayer[];
  drowning: { visual_alert_pct: number; sound_alert_pct: number; max_health: number; damage_per_second: number };
  oxygen_price_multiplier: number; oxygen_recovery: number;
  xp_table: { level: number; xp: number }[]; events: WorldEvent[]; rarity_distribution: Record<string, number>;
  leviathan: LeviathanConfig;
}
export interface WorldState {
  server_time: number; time_of_day: number; is_night: boolean; day_length: number;
  weather: Record<string, string>; event: WorldEvent | null; event_ends_at: number | null;
}

// ---------- Modelos de resposta (espelham Pydantic) ----------
export interface FishItem {
  uid: string; fish_id: string; name: string; species_name: string; island_id: string; rarity: string;
  weight: number; mutation: string | null; mutation_color?: string | null; value: number; caught_at: number; shape: string; colors: string[]; trophy: boolean;
}
export interface BestiaryEntry { count: number; record_weight: number; mutations: string[] }
export interface OxygenStatus {
  value: number; capacity: number; percent: number; health: number; alert: string; equipment_level: number;
  equipment_name: string; diving: boolean; depth: number; layer: number; layer_name: string; consumption: number;
  recommended_ok: boolean; descent_speed: number; max_depth: number;
}
export interface QuestView {
  id: string; name: string; description: string; npc: string; island: string; category: string; objective: string;
  amount: number; progress: number; reward_money: number; reward_xp: number; state: string; event: string | null; daily: boolean;
}
export interface LevelInfo { level: number; xp: number; current_level_xp: number; next_level_xp: number }
export interface EncounterReq { clues: number; clues_required: number; level_ok: boolean; min_level: number; in_final_layer: boolean; defeated: boolean }
export interface PlayerView {
  id: string; money: number; level: LevelInfo; discovered_islands: string[]; inventory: FishItem[]; inventory_capacity: number;
  bestiary: Record<string, BestiaryEntry>; bestiary_percent: Record<string, number>; bestiary_overall: number;
  aquarium: FishItem[]; aquarium_capacity: number; decor_owned: string[]; totems: string[]; rods_owned: string[]; rod_equipped: string;
  baits: Record<string, number>; bait_equipped: string; boats_owned: string[]; oxygen_owned: number[]; oxygen_equipped: number;
  oxygen: OxygenStatus; quests: QuestView[]; clues: string[]; layers_reached: number[];
  stats: Record<string, number | boolean>; records: { heaviest: { name: string; weight: number } | null; most_valuable: { name: string; value: number } | null };
  last_safe_point: number[]; leviathan_defeated: boolean; encounter: EncounterReq;
}
export interface Note { kind: string; title: string; message: string }
export interface ActionResult<D = Record<string, unknown>> { player: PlayerView; notes: Note[]; data: D }

// ---------- Dados específicos de ações ----------
export interface CastData { cast_id: string; bite_delay: number; island_id: string; habitat: string; layer: number; luck: number; baits_left: number }
export interface Difficulty {
  fish_speed: number; intensity: number; direction_changes: number; catch_rate: number; loss_rate: number;
  start_progress: number; bar_width: number; player_gravity: number; player_force: number; dominio: number;
  label: string; score: number; min_duration: number;
}
export interface HookData {
  cast_id: string; difficulty: Difficulty;
  fish: { name: string; species_name: string; rarity: string; weight: number; mutation: string | null; mutation_color?: string | null; shape: string; colors: string[]; fish_id: string };
}
export interface ResolveData { caught: boolean; item: FishItem | null; xp_gained: number; new_species: boolean }
export interface MinigameTick { t: number; bar: number; fish: number; progress: number; holding: boolean }
export interface UraniumTotemData { totem: string; uranium_spent: number; uranium_left: number; totems: string[] }
export interface RadiativoEventData { event: WorldEvent; event_ends_at: number; totem: string }
export interface EncounterStartData { encounter_id: string; params: LeviathanConfig }
