// Terreno procedural das ilhas.
// heightAt(x, z) é usado pelo motor para: gerar a malha das ilhas, saber se o jogador está
// em terra firme ou na água e impedir barcos de atravessarem a terra.
// COMO ADICIONAR UMA ILHA: basta existir na config do servidor; o formato vem do campo "theme".
import type { Island } from "@/types/game";

/** Ruído suave determinístico (soma de senos) — barato e sem dependências. */
export function noise2(x: number, z: number): number {
  return (
    Math.sin(x * 0.045 + Math.sin(z * 0.03) * 2) * 0.5 +
    Math.sin(z * 0.06 + x * 0.02) * 0.3 +
    Math.sin((x + z) * 0.11) * 0.2
  );
}

const smooth = (e0: number, e1: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
};

export const SEA_FLOOR = -16;
export const CRATER_SCALE = 4.5; // metros de profundidade por unidade do mundo dentro da cratera

/** Altura de UMA ilha no ponto (sem considerar as outras). */
export function islandHeight(isl: Island, x: number, z: number): number {
  const dx = x - isl.x;
  const dz = z - isl.z;
  const d = Math.hypot(dx, dz);
  if (isl.theme === "abismos" && isl.inner_radius) {
    // Anel de paredões ao redor da cratera colossal.
    const inner = isl.inner_radius;
    const outer = isl.radius;
    if (d < inner) return -120; // o buraco (fundo visual fica muito abaixo)
    if (d > outer * 1.1) return SEA_FLOOR;
    const ringT = Math.min(smooth(inner, inner + 18, d), 1 - smooth(outer * 0.8, outer * 1.1, d));
    return SEA_FLOOR + (isl.height - SEA_FLOOR) * ringT + noise2(x, z) * 6 * ringT;
  }
  const R = isl.radius * 1.12;
  if (d > R) return SEA_FLOOR;
  const t = 1 - d / R;
  let h = -3 + (isl.height + 3) * smooth(0, 0.55, t);
  const rough = isl.theme === "minas" ? 0.6 : isl.theme === "florestas" ? 0.25 : 0.15;
  h += noise2(x, z) * isl.height * rough * smooth(0.1, 0.5, t);
  if (isl.theme === "minas") h += Math.max(0, 1 - d / (isl.radius * 0.5)) * 28; // montanha central
  // Rios, lagos e manguezais das Florestas são escavados abaixo do nível da água.
  for (const hab of isl.habitats ?? []) {
    const hd = Math.hypot(x - (isl.x + hab.x), z - (isl.z + hab.z));
    if (hd < hab.r) h = Math.min(h, -2 + (hd / hab.r) * 1.2);
    else if (hd < hab.r + 6) h = Math.min(h, -0.8 + ((hd - hab.r) / 6) * (h + 0.8));
  }
  return Math.max(SEA_FLOOR, h);
}

/** Cria a função de altura global (máximo entre todas as ilhas). */
export function makeHeightFn(islands: Island[]) {
  return (x: number, z: number) => {
    let h = SEA_FLOOR;
    for (const isl of islands) {
      if (Math.abs(x - isl.x) > isl.radius * 1.3 || Math.abs(z - isl.z) > isl.radius * 1.3) continue;
      const v = islandHeight(isl, x, z);
      if (isl.theme === "abismos" && v < -100) return v; // dentro da cratera
      h = Math.max(h, v);
    }
    return h;
  };
}

/** Ilha cuja zona de pesca contém o ponto (mesma regra do servidor). */
export function islandAt(islands: Island[], x: number, z: number): Island | null {
  let best: Island | null = null;
  let bestD = Infinity;
  for (const i of islands) {
    const d = Math.hypot(x - i.x, z - i.z);
    if (d <= i.zone_radius && d < bestD) { best = i; bestD = d; }
  }
  return best;
}

/** Nome do habitat (Florestas) na posição, ou null. */
export function habitatAt(isl: Island, x: number, z: number): string | null {
  for (const h of isl.habitats ?? []) if (Math.hypot(x - (isl.x + h.x), z - (isl.z + h.z)) <= h.r) return h.name;
  return null;
}
