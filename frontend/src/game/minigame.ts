// FishingMinigame — lógica pura (sem React) do minigame da haste.
//
// Regras (seção 4 da especificação):
// - A barra vai de 0 (esquerda) a 1 (direita). A haste do peixe começa no meio.
// - A barra branca do jogador sofre "gravidade" para a esquerda; segurar o botão esquerdo
//   aplica força para a direita. Ao soltar, ela volta a ir para a esquerda.
// - Barra branca sobre a haste => progresso sobe (catch_rate). Fora => desce (loss_rate).
// - 0% => peixe escapa. 100% => capturado.
// - A haste se move segundo os parâmetros do servidor (velocidade, intensidade e frequência
//   de mudanças de direção), já reduzidos pelo Domínio da vara.
// O mesmo motor é usado no encontro com o Leviatã (fases + investidas "lunge").

export interface MinigameParams {
  fish_speed: number; intensity: number; direction_changes: number; catch_rate: number; loss_rate: number;
  start_progress: number; bar_width: number; player_gravity: number; player_force: number;
  lunge_chance?: number;
}

export interface MinigameState { fish: number; bar: number; progress: number; overlapping: boolean; done: "caught" | "lost" | null; lunging: boolean }

export class FishingMinigame {
  p: MinigameParams;
  fish = 0.5;            // posição da haste do peixe
  fishTarget = 0.5;      // destino atual da haste
  bar: number;           // centro da barra branca
  barVel = 0;            // velocidade da barra branca
  progress: number;      // 0..1
  changeTimer = 0;       // tempo até a próxima mudança de direção
  lunging = false;       // investida especial (Leviatã)
  done: "caught" | "lost" | null = null;

  constructor(params: MinigameParams) {
    this.p = params;
    this.bar = 0.5;
    this.progress = params.start_progress;
  }

  /** Troca os parâmetros em tempo real (fases do Leviatã). */
  setParams(p: Partial<MinigameParams>) {
    this.p = { ...this.p, ...p };
  }

  /** Escolhe um novo destino para a haste; a intensidade define o tamanho do salto. */
  private pickTarget() {
    const jump = (Math.random() * 2 - 1) * this.p.intensity * 0.8;
    this.fishTarget = Math.min(0.97, Math.max(0.03, this.fish + jump));
    this.lunging = !!this.p.lunge_chance && Math.random() < this.p.lunge_chance;
    if (this.lunging) this.fishTarget = Math.random() < 0.5 ? 0.04 : 0.96;
    // Frequência de mudanças: média 1/direction_changes segundos, com variação aleatória.
    this.changeTimer = (0.4 + Math.random() * 1.2) / this.p.direction_changes;
  }

  /** Avança a simulação dt segundos. holding = botão esquerdo pressionado. */
  step(dt: number, holding: boolean): MinigameState {
    if (this.done) return this.snapshot();
    dt = Math.min(dt, 0.05);
    // --- haste do peixe ---
    this.changeTimer -= dt;
    if (this.changeTimer <= 0) this.pickTarget();
    const speed = this.p.fish_speed * (this.lunging ? 2.4 : 1);
    const diff = this.fishTarget - this.fish;
    this.fish += Math.sign(diff) * Math.min(Math.abs(diff), speed * dt);
    // --- barra branca do jogador ---
    const accel = holding ? this.p.player_force : -this.p.player_gravity;
    this.barVel = (this.barVel + accel * dt) * 0.94;
    this.bar += this.barVel * dt;
    const half = this.p.bar_width / 2;
    if (this.bar < half) { this.bar = half; this.barVel = Math.max(0, this.barVel) * -0.3; }
    if (this.bar > 1 - half) { this.bar = 1 - half; this.barVel = Math.min(0, this.barVel) * -0.3; }
    // --- progresso ---
    const over = Math.abs(this.fish - this.bar) <= half;
    this.progress += (over ? this.p.catch_rate : -this.p.loss_rate) * dt;
    if (this.progress >= 1) { this.progress = 1; this.done = "caught"; }
    if (this.progress <= 0) { this.progress = 0; this.done = "lost"; }
    return this.snapshot(over);
  }

  snapshot(over = false): MinigameState {
    return { fish: this.fish, bar: this.bar, progress: this.progress, overlapping: over, done: this.done, lunging: this.lunging };
  }
}
