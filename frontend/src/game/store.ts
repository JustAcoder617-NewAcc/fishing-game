// Store global do jogo (UISystem <-> motor 3D).
// O motor 3D escreve (localização, prompt, fase da pesca) e a interface React lê via useGame().
// Implementado com useSyncExternalStore: sem dependências extras e com seletores.
import { useSyncExternalStore } from "react";
import type { GameConfig, HookData, PlayerView, WorldState, FishItem, EncounterStartData } from "@/types/game";

export type PanelId = "inventory" | "bestiary" | "quests" | "aquarium" | "vendor" | "architect" | "shop" | "radiation" | "help" | null;
export type FishingPhase = "idle" | "casting" | "waiting" | "bite" | "hooking" | "minigame" | "resolving";

export interface GameState {
  config: GameConfig | null;
  player: PlayerView | null;
  world: WorldState | null;
  panel: PanelId;
  panelIsland: string;              // ilha do NPC que abriu o painel (lojas por ilha)
  prompt: string | null;            // ex.: "[E] Falar com o Vendedor"
  location: { islandId: string | null; name: string; habitat: string | null };
  fishing: { phase: FishingPhase; hook: HookData | null };
  lastCatch: FishItem | null;       // cartão de captura
  banner: { kind: string; title: string; message: string; id: number } | null;
  boat: string | null;              // barco em que o jogador está pilotando
  diving: boolean;
  clientDepth: number;              // profundidade prevista pelo cliente (servidor valida)
  encounter: EncounterStartData | null;
  muted: boolean;
  touch: boolean;
}

const initial: GameState = {
  config: null, player: null, world: null, panel: null, panelIsland: "amizade", prompt: null,
  location: { islandId: null, name: "Mar Aberto", habitat: null },
  fishing: { phase: "idle", hook: null }, lastCatch: null, banner: null, boat: null,
  diving: false, clientDepth: 0, encounter: null, muted: false,
  touch: typeof window !== "undefined" && "ontouchstart" in window,
};

let state: GameState = initial;
const listeners = new Set<() => void>();

/** Lê o estado atual (uso fora do React, ex.: motor 3D). */
export const getGame = () => state;

/** Atualiza parcialmente o estado e notifica os componentes inscritos. */
export function setGame(patch: Partial<GameState> | ((s: GameState) => Partial<GameState>)) {
  const p = typeof patch === "function" ? patch(state) : patch;
  state = { ...state, ...p };
  listeners.forEach((l) => l());
}

function subscribe(l: () => void) {
  listeners.add(l);
  return () => listeners.delete(l);
}

/** Hook React com seletor: o componente só re-renderiza quando o valor selecionado muda. */
export function useGame<T>(selector: (s: GameState) => T): T {
  return useSyncExternalStore(subscribe, () => selector(state), () => selector(state));
}
