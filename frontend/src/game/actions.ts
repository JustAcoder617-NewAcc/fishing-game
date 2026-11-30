// Camada de ações do cliente ("Remotes"): toda ação chama o servidor via src/lib/api.ts,
// atualiza o jogador no store e exibe as notificações retornadas.
// O cliente apenas PEDE; dinheiro, raridade, recompensas e capturas são decididos no servidor.
import { toast } from "sonner";
import { apiPost, ApiError } from "@/lib/api";
import type { ActionResult, Note } from "@/types/game";
import { getGame, setGame } from "./store";
import { audio } from "./audio";

/** ID persistente do jogador neste navegador (perfil salvo no servidor). */
export function playerId(): string {
  let id = localStorage.getItem("seis_ilhas_player");
  if (!id) {
    id = `p_${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}`;
    localStorage.setItem("seis_ilhas_player", id);
  }
  return id;
}

/** Exibe notificações: tipos importantes viram banner central, o resto vira toast. */
export function showNotes(notes: Note[]) {
  for (const n of notes) {
    if (["island", "level", "clue", "event", "death"].includes(n.kind)) {
      setGame({ banner: { ...n, id: Date.now() + Math.random() } });
      if (n.kind === "death") audio.sfx("fail");
      else audio.sfx("fanfare");
    }
    if (n.kind === "danger" || n.kind === "death") toast.error(n.title, { description: n.message });
    else if (n.kind === "warning") toast.warning(n.title, { description: n.message });
    else if (n.kind === "info") toast(n.title, { description: n.message });
    else toast.success(n.title, { description: n.message });
  }
}

/** Mensagem legível de um erro da API (FastAPI devolve {detail}). */
export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) {
    const body = e.body as { detail?: unknown } | null;
    if (typeof body?.detail === "string") return body.detail;
    return "Requisição inválida.";
  }
  return "Falha de conexão com o servidor.";
}

/**
 * Executa uma ação no servidor. Em caso de erro de regra, mostra toast (se silent=false)
 * e relança o erro para quem chamou poder reagir.
 */
export async function act<D = Record<string, unknown>>(path: string, body: Record<string, unknown> = {}, silent = false): Promise<D> {
  try {
    const res = await apiPost<ActionResult<D>>(path, { player_id: playerId(), ...body });
    setGame({ player: res.player });
    showNotes(res.notes);
    return res.data;
  } catch (e) {
    if (!silent) toast.error(errorMessage(e));
    throw e;
  }
}

/** Formata PR com separador brasileiro. */
export const fmt = (n: number) => Math.round(n).toLocaleString("pt-BR");

/** Nome da ilha a partir do id. */
export const islandName = (id: string) => getGame().config?.islands.find((i) => i.id === id)?.name ?? id;
