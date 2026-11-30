// AudioManager — sons e músicas 100% sintetizados com Web Audio API (sem arquivos externos).
// - sfx(nome): efeitos (arremesso, splash, mordida, captura, falha, alarme, batimento, rugido).
// - setMusic(ilha): música própria de cada ilha (escala/timbre diferentes).
// - setUnderwater(nível): filtro passa-baixa que abafa todos os sons debaixo d'água.
type Sfx = "cast" | "splash" | "bite" | "catch" | "fail" | "fanfare" | "alarm" | "heartbeat" | "roar" | "click" | "coin";

// Escalas (semitons a partir da tônica) e timbre por estilo musical de ilha.
const MUSIC: Record<string, { root: number; scale: number[]; wave: OscillatorType; tempo: number }> = {
  relaxante: { root: 60, scale: [0, 2, 4, 7, 9, 12], wave: "sine", tempo: 520 },
  futurista: { root: 57, scale: [0, 3, 5, 7, 10, 12], wave: "square", tempo: 300 },
  misterioso: { root: 45, scale: [0, 1, 5, 6, 10], wave: "triangle", tempo: 900 },
  industrial: { root: 48, scale: [0, 3, 6, 7, 10], wave: "sawtooth", tempo: 380 },
  celestial: { root: 67, scale: [0, 4, 7, 11, 14], wave: "sine", tempo: 640 },
  tropical: { root: 62, scale: [0, 2, 5, 7, 9], wave: "triangle", tempo: 260 },
  mar: { root: 55, scale: [0, 4, 7, 12], wave: "sine", tempo: 800 },
};

class AudioManager {
  ctx: AudioContext | null = null;
  master: GainNode | null = null;
  filter: BiquadFilterNode | null = null;
  musicGain: GainNode | null = null;
  musicTimer: number | null = null;
  currentMusic = "";
  muted = false;

  /** Cria o contexto de áudio (precisa de um gesto do usuário). */
  ensure() {
    if (this.ctx) {
      if (this.ctx.state === "suspended") void this.ctx.resume();
      return;
    }
    this.ctx = new AudioContext();
    this.filter = this.ctx.createBiquadFilter();
    this.filter.type = "lowpass";
    this.filter.frequency.value = 18000;
    this.master = this.ctx.createGain();
    this.master.gain.value = 0.5;
    this.musicGain = this.ctx.createGain();
    this.musicGain.gain.value = 0.12;
    this.musicGain.connect(this.filter);
    this.filter.connect(this.master).connect(this.ctx.destination);
  }

  setMuted(m: boolean) {
    this.muted = m;
    if (this.master) this.master.gain.value = m ? 0 : 0.5;
  }

  /** 0 = superfície, 1 = profundo: abafa os sons progressivamente. */
  setUnderwater(level: number) {
    if (!this.filter || !this.ctx) return;
    this.filter.frequency.setTargetAtTime(level > 0 ? 1400 - level * 1000 : 18000, this.ctx.currentTime, 0.3);
  }

  private tone(freq: number, dur: number, type: OscillatorType = "sine", vol = 0.3, delay = 0, slide = 0) {
    if (!this.ctx || !this.filter) return;
    const t = this.ctx.currentTime + delay;
    const o = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, t);
    if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(20, freq + slide), t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(this.filter);
    o.start(t);
    o.stop(t + dur + 0.05);
  }

  private noise(dur: number, vol = 0.2, freq = 1200) {
    if (!this.ctx || !this.filter) return;
    const buf = this.ctx.createBuffer(1, this.ctx.sampleRate * dur, this.ctx.sampleRate);
    const data = buf.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = (Math.random() * 2 - 1) * (1 - i / data.length);
    const src = this.ctx.createBufferSource();
    src.buffer = buf;
    const f = this.ctx.createBiquadFilter();
    f.type = "bandpass";
    f.frequency.value = freq;
    const g = this.ctx.createGain();
    g.gain.value = vol;
    src.connect(f).connect(g).connect(this.filter);
    src.start();
  }

  /** Toca um efeito sonoro. */
  sfx(name: Sfx) {
    this.ensure();
    switch (name) {
      case "cast": this.noise(0.35, 0.25, 2500); break;
      case "splash": this.noise(0.5, 0.35, 700); break;
      case "bite": this.tone(1318, 0.15, "triangle", 0.4); this.tone(1760, 0.25, "triangle", 0.35, 0.12); break;
      case "catch": [523, 659, 784, 1046].forEach((f, i) => this.tone(f, 0.25, "triangle", 0.3, i * 0.09)); break;
      case "fail": this.tone(330, 0.5, "sawtooth", 0.15, 0, -180); break;
      case "fanfare": [392, 523, 659, 784].forEach((f, i) => this.tone(f, 0.4, "square", 0.12, i * 0.12)); break;
      case "alarm": this.tone(880, 0.18, "square", 0.15); this.tone(660, 0.18, "square", 0.15, 0.2); break;
      case "heartbeat": this.tone(60, 0.15, "sine", 0.7); this.tone(55, 0.18, "sine", 0.6, 0.22); break;
      case "roar": this.tone(70, 2.2, "sawtooth", 0.4, 0, -40); this.noise(2, 0.25, 180); break;
      case "click": this.tone(900, 0.05, "square", 0.08); break;
      case "coin": this.tone(1568, 0.08, "square", 0.12); this.tone(2093, 0.15, "square", 0.12, 0.07); break;
    }
  }

  /** Troca a música ambiente conforme a ilha (estilo definido em island_config.music). */
  setMusic(style: string) {
    if (style === this.currentMusic || !this.ctx) return;
    this.currentMusic = style;
    if (this.musicTimer) window.clearInterval(this.musicTimer);
    const m = MUSIC[style] ?? MUSIC.mar;
    let step = 0;
    this.musicTimer = window.setInterval(() => {
      if (!this.ctx || !this.musicGain || this.muted) return;
      const note = m.root + m.scale[(step * 3 + (step >> 2)) % m.scale.length];
      const f = 440 * Math.pow(2, (note - 69) / 12);
      const t = this.ctx.currentTime;
      const o = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      o.type = m.wave;
      o.frequency.value = f;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.5, t + 0.05);
      g.gain.exponentialRampToValueAtTime(0.0001, t + (m.tempo / 1000) * 1.8);
      o.connect(g).connect(this.musicGain);
      o.start(t);
      o.stop(t + 2);
      step++;
    }, m.tempo);
  }
}

export const audio = new AudioManager();
