import { useState, useEffect, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { apiPost, ApiError } from "@/lib/api";
import { setGame, getGame } from "@/game/store";
import type { ActionResult, CastData, HookData, ResolveData, MinigameTick } from "@/types/game";

const API = "/api";

function playerIdKey() {
  let id = localStorage.getItem("seis_ilhas_player");
  if (!id) {
    id = `p_${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}`;
    localStorage.setItem("seis_ilhas_player", id);
  }
  return id;
}

async function act<D = unknown>(path: string, body: Record<string, unknown> = {}): Promise<ActionResult<D>> {
  const res = await apiPost<ActionResult<D>>(API + path, { player_id: playerIdKey(), ...body });
  setGame({ player: res.player });
  for (const n of res.notes) toast(n.title, { description: n.message });
  return res;
}

function rarityColor(r: string) {
  const c: Record<string, string> = {
    comum: "#94A3B8", incomum: "#22C55E", raro: "#0EA5E9", epico: "#A855F7",
    lendario: "#F59E0B", mitico: "#EC4899", secreto: "#F43F5E",
  };
  return c[r] ?? "#fff";
}

export default function Game() {
  const navigate = useNavigate();
  const [stage, setStage] = useState<"login" | "hud">("login");
  const [phase, setPhase] = useState<"idle" | "shaking" | "biting" | "minigame" | "result">("idle");
  const [castData, setCastData] = useState<CastData | null>(null);
  const [hookData, setHookData] = useState<HookData | null>(null);
  const [shakeCount, setShakeCount] = useState(0);
  const [countdown, setCountdown] = useState(0);
  const [buttonPos, setButtonPos] = useState({ x: 40, y: 40 });
  const [result, setResult] = useState<{ caught: boolean; item?: any; xp?: number; message: string } | null>(null);

  // Minigame state
  const [mg, setMg] = useState<{
    bar: number; fish: number; barVel: number; fishTarget: number;
    progress: number; t: number; holding: boolean; done: boolean;
    log: MinigameTick[];
    diff: any;
  } | null>(null);
  const mgRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const randomButtonPos = () => {
    const pad = 70;
    const x = Math.random() * Math.max(50, window.innerWidth - pad * 2) + pad;
    const y = Math.random() * Math.max(50, window.innerHeight - pad * 2) + pad;
    setButtonPos({ x, y });
  };

  useEffect(() => {
    const p = playerIdKey();
    if (localStorage.getItem("seis_ilhas_started")) {
      setStage("hud");
      act("/player/init");
    }
  }, []);

  useEffect(() => {
    if (phase !== "minigame" || !mg) return;
    const id = setInterval(() => {
      setMg((s) => {
        if (!s || s.done) return s;
        const dt = 0.05;
        const t = s.t + dt;
        // --- peixe ---
        let { fish, fishTarget } = s;
        // decide novo alvo periodicamente
        const changeInterval = 1 / Math.max(0.1, s.diff.direction_changes);
        const nextTarget = Math.random() < dt / changeInterval
          ? Math.min(0.97, Math.max(0.03, fish + (Math.random() * 2 - 1) * s.diff.intensity * 0.8))
          : fishTarget;
        const speed = s.diff.fish_speed;
        const diff2 = nextTarget - fish;
        const nfish = Math.min(1, Math.max(0, fish + Math.sign(diff2) * Math.min(Math.abs(diff2), speed * dt)));
        // --- barra ---
        let { bar, barVel } = s;
        const accel = s.holding ? s.diff.player_force : -s.diff.player_gravity;
        const nvel = (barVel + accel * dt) * 0.94;
        const nbar = Math.min(1, Math.max(0, bar + nvel * dt));
        const half = s.diff.bar_width / 2;
        if (nbar <= half) { barVel = Math.max(0, nvel) * -0.3; }
        else if (nbar >= 1 - half) { barVel = Math.min(0, nvel) * -0.3; }
        else { barVel = nvel; }
        // --- progresso ---
        const overlap = Math.abs(nfish - nbar) <= half;
        const nprogress = Math.min(1, Math.max(0, s.progress + (overlap ? s.diff.catch_rate : -s.diff.loss_rate) * dt));
        const nlog = [...s.log, { t, bar: nbar, fish: nfish, progress: nprogress, holding: s.holding }];
        const done = nprogress >= 1 || t > (s.diff.max_seconds ?? 150) + 5;
        return { ...s, fish: nfish, fishTarget: nextTarget, bar: nbar, barVel, progress: nprogress, t, log: nlog, done };
      });
    }, 50);
    mgRef.current = id;
    return () => clearInterval(id);
  }, [phase, mg]);

  const init = async () => {
    const id = playerIdKey();
    localStorage.setItem("seis_ilhas_player", id);
    localStorage.setItem("seis_ilhas_started", "1");
    try {
      await act("/player/init", { player_id: id });
      setStage("hud");
    } catch (e: any) {
      toast.error("Falha ao conectar ao servidor. Suba o backend em :8001 com MongoDB.");
    }
  };

  const castFish = async () => {
    try {
      const res = await act<CastData>("/fishing/cast", { x: 0, z: 74 });
      setCastData(res.data);
      setShakeCount(0);
      setCountdown(Math.ceil(res.data.bite_delay));
      setPhase("shaking");
      randomButtonPos();
      // contagem regressiva baseada no bite_at do servidor
      const start = Date.now();
      const biteAt = Date.now() + res.data.bite_delay * 1000;
      const iv = setInterval(() => {
        const remaining = Math.ceil((biteAt - Date.now()) / 1000);
        setCountdown(remaining);
        if (remaining <= 0) { clearInterval(iv); setPhase("biting"); }
      }, 200);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao arremessar");
    }
  };

  const shake = async () => {
    if (!castData) return;
    try {
      const res = await act<{ shakes: number; bite_at: number; remaining: number; max_shakes: number }>("/fishing/shake", { cast_id: castData.cast_id });
      setShakeCount(res.data.shakes);
      randomButtonPos();
      // rebase contagem com o novo bite_at do servidor
      const biteAt = res.data.bite_at * 1000;
      const iv = setInterval(() => {
        const remaining = Math.ceil((biteAt - Date.now()) / 1000);
        setCountdown(remaining);
        if (remaining <= 0) { clearInterval(iv); setPhase("biting"); }
      }, 200);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao agitar");
    }
  };

  const hookFish = async () => {
    if (!castData) return;
    try {
      const res = await act<HookData>("/fishing/hook", { cast_id: castData.cast_id });
      setHookData(res.data);
      setPhase("minigame");
      setMg({
        bar: 0.5, fish: 0.5, barVel: 0, fishTarget: 0.5,
        progress: res.data.difficulty.start_progress, t: 0, holding: false, done: false,
        log: [{ t: 0, bar: 0.5, fish: 0.5, progress: res.data.difficulty.start_progress, holding: false }],
        diff: res.data.difficulty,
      });
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao fisgar");
      setPhase("idle");
    }
  };

  const startMinigame = () => {
    setMg((s) => (s ? { ...s, holding: true } : null));
  };
  const stopMinigame = () => {
    setMg((s) => (s ? { ...s, holding: false } : null));
  };

  const resolveMinigame = async () => {
    if (!castData || !mg) return;
    try {
      const res = await act<ResolveData>("/fishing/resolve", { cast_id: castData.cast_id, log: mg.log });
      setPhase("result");
      setResult({
        caught: res.data.caught,
        item: res.data.item,
        xp: res.data.xp_gained,
        message: res.data.caught ? `Capturou ${res.data.item?.name}!` : "O peixe escapou.",
      });
      setMg(null);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao resolver");
      setPhase("idle");
    }
  };

  const giveUp = () => {
    setMg((s) => (s ? { ...s, done: true } : null));
    resolveMinigame();
  };

  const sellAll = async () => {
    try {
      const res = await act<{ earned: number }>("/sell");
      toast.success(`Vendeu tudo por ${res.data.earned} PR`);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao vender");
    }
  };

  const buy = async (category: string, itemId: string) => {
    try {
      await act("/shop/buy", { category, item_id: itemId, qty: 1 });
      toast.success("Comprado");
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao comprar");
    }
  };

  const player = getGame().player;

  if (stage === "login") {
    return (
      <div className="flex min-h-svh flex-col items-center justify-center gap-4 bg-[#06121f] px-6 text-center text-white">
        <h1 className="text-4xl font-semibold tracking-tight sm:text-6xl">As Seis Ilhas</h1>
        <p className="max-w-md text-sm text-white/60">Pesca com botão AGITAR — tudo decidido no servidor.</p>
        <div className="flex flex-col sm:flex-row items-center gap-3">
          <input defaultValue={playerIdKey()} className="px-3 py-2 rounded bg-[#0b1a2c] border border-[#1f3a5c] text-white focus:outline-none focus:border-[#38bdf8]" />
          <button onClick={init} className="px-5 py-2 rounded bg-[#16a34a] text-white hover:bg-[#15803d]">Entrar / Iniciar</button>
        </div>
        <p className="text-xs text-white/40">Backend: http://localhost:8001 (localhost, modo teste)</p>
      </div>
    );
  }

  const mgStyle: React.CSSProperties = {
    position: "absolute", left: buttonPos.x, top: buttonPos.y,
  };

  return (
    <div className="min-h-svh bg-[#06121f] text-white p-4">
      <div className="flex flex-col md:flex-row gap-4">
        <aside className="w-full md:w-80 flex-col gap-3">
          <div className="p-3 rounded-xl bg-[#0b1a2c] border border-[#1f3a5c]">
            <div className="flex justify-between mb-2"><span className="text-sm text-white/70">Jogador</span><span className="text-xs text-[#38bdf8]">{player?.id}</span></div>
            <div className="flex justify-between mb-2"><span className="text-sm text-white/70">Dinheiro</span><span className="text-lg font-bold">{player?.money ?? 0} PR</span></div>
            <div className="flex justify-between mb-2"><span className="text-sm text-white/70">Nível</span><span className="text-lg font-bold">{player?.level?.level ?? 1}</span></div>
            <div className="flex justify-between mb-2"><span className="text-sm text-white/70">Vara</span><span className="text-xs text-[#38bdf8]">{player?.rod_equipped ?? "inicial"}</span></div>
            <div className="flex justify-between mb-2"><span className="text-sm text-white/70">Iscas</span><span className="text-xs text-[#38bdf8]">{player?.baits?.[player?.bait_equipped ?? "inicial"] ?? 0}</span></div>
            <div className="flex justify-between mb-2"><span className="text-sm text-white/70">Totens</span><span className="text-xs text-[#38bdf8]">{player?.totems?.join(", ") ?? "—"}</span></div>
            <button onClick={sellAll} className="w-full mt-3 py-2 rounded bg-[#b45309] text-white hover:bg-[#92400e]">Vender tudo</button>
          </div>
          <div className="p-3 rounded-xl bg-[#0b1a2c] border border-[#1f3a5c]">
            <div className="font-semibold mb-2">Loja</div>
            <div className="flex gap-2 mb-2">
              <button onClick={() => buy("rod", "madeira")} className="flex-1 py-1.5 rounded text-sm bg-[#1f3a5c] hover:bg-[#2c4a70]">Vara Madeira</button>
              <button onClick={() => buy("bait", "minhoca")} className="flex-1 py-1.5 rounded text-sm bg-[#1f3a5c] hover:bg-[#2c4a70]">Isca Minhoca</button>
            </div>
          </div>
          <div className="p-3 rounded-xl bg-[#0b1a2c] border border-[#1f3a5c]">
            <div className="font-semibold mb-2">Inventário</div>
            {(player?.inventory ?? []).slice(0, 12).map((i: any) => (
              <div key={i.uid} className="flex justify-between text-xs mb-1 px-2 py-1 rounded bg-[#112230]">
                <span className="truncate w-32">{i.name}</span>
                <span className="text-[10px] px-1.5 rounded bg-black/30" style={{ color: rarityColor(i.rarity) }}>{i.rarity}</span>
              </div>
            ))}
          </div>
        </aside>

        <main className="flex-1 flex flex-col items-center justify-center gap-4 min-h-[500px] relative">
          {/* Fase: aguardando arremesso */}
          {!castData && phase === "idle" && (
            <button onClick={castFish} disabled={!player} className="px-8 py-4 rounded-2xl bg-[#16a34a] text-white text-lg font-bold hover:bg-[#15803d] disabled:opacity-50">
              {player ? "Arremessar isca (Ilha da Amizade)" : "Conectando…"}
            </button>
          )}

          {/* Fase: agitar */}
          {castData && phase === "shaking" && (
            <div className="p-8 rounded-2xl bg-[#0b1a2c] border border-[#1f3a5c] shadow-lg text-center min-w-[320px]">
              <div className="text-xl font-bold mb-2">🎣 Linha na água</div>
              <div className="text-3xl font-mono font-bold mb-6">{countdown}s até a mordida</div>
              <div className="relative w-full h-64 border-2 border-[#1f3a5c] rounded-xl overflow-hidden bg-[#0b1a2c]/50">
                <button
                  onMouseDown={shake}
                  onMouseUp={stopMinigame}
                  onMouseLeave={stopMinigame}
                  style={mgStyle}
                  className="px-4 py-2 rounded bg-[#ef4444] text-white text-sm font-bold shadow hover:bg-[#dc2626] active:scale-95"
                >
                  AGITAR
                </button>
              </div>
              <div className="mt-4 text-sm text-white/60">Agite para acelerar a mordida ({shakeCount} agitações)</div>
              <button onClick={() => setPhase("idle")} className="mt-4 px-4 py-2 rounded text-sm text-white/50 hover:text-white">Cancelar</button>
            </div>
          )}

          {/* Fase: mordida — esperar e fisgar */}
          {castData && phase === "biting" && (
            <div className="p-8 rounded-2xl bg-[#0b1a2c] border border-[#1f3a5c] shadow-lg text-center min-w-[320px]">
              <div className="text-2xl font-bold text-[#facc15] mb-2">🐟 O peixe fisgou!</div>
              <div className="text-sm text-white/60 mb-6">Clique agora para fisgar (janela de 3,5s)</div>
              <button onClick={hookFish} className="px-8 py-3 rounded bg-[#16a34a] text-white text-lg font-bold hover:bg-[#15803d] active:scale-95">
                FISGAR
              </button>
              <button onClick={() => setPhase("idle")} className="mt-4 px-4 py-2 rounded text-sm text-white/50 hover:text-white">Soltar a linha</button>
            </div>
          )}

          {/* Fase: minigame */}
          {mg && phase === "minigame" && hookData && (
            <div className="p-6 rounded-2xl bg-[#0b1a2c] border border-[#1f3a5c] shadow-lg text-center w-full max-w-md">
              <div className="flex justify-between mb-2">
                <span className="text-sm text-white/70">{hookData.fish.name}</span>
                <span className="text-xs text-white/50">{Math.round(mg.progress * 100)}%</span>
              </div>
              <div className="w-full h-5 bg-[#112230] rounded-full mb-4 relative overflow-hidden border border-[#1f3a5c]">
                <div className="h-full bg-[#f59e0b] rounded-full absolute top-0 bottom-0" style={{ left: `${Math.max(0, mg.fishTarget - mg.diff.bar_width / 2) * 100}%`, width: `${mg.diff.bar_width * 100}%`, opacity: 0.5 }} />
                <div className="h-full bg-white rounded-full absolute top-0 bottom-0 z-10" style={{ left: `${mg.bar * 100}%`, width: "8%" }} />
              </div>
              <div className="text-xs text-white/50 mb-4">Segure para levantar a barra sobre o peixe</div>
              <div className="flex gap-3 mb-4">
                <button onMouseDown={startMinigame} onMouseUp={stopMinigame} onMouseLeave={stopMinigame} className="flex-1 py-3 rounded bg-[#16a34a] text-white font-bold hover:bg-[#15803d] active:scale-95">SEGURAR</button>
                <button onClick={giveUp} className="px-6 py-3 rounded bg-[#b45309] text-white font-bold hover:bg-[#92400e]">Desistir</button>
              </div>
              <p className="text-xs text-white/40">O servidor valida cada tick do seu minigame.</p>
            </div>
          )}

          {/* Fase: resultado */}
          {result && phase === "result" && (
            <div className="p-6 rounded-2xl bg-[#16a34a]/10 border border-[#16a34a] text-center w-full max-w-md">
              {result.caught ? (
                <>
                  <div className="text-2xl font-bold text-[#16a34a] mb-2">🎉 Capturado!</div>
                  <div className="text-lg">{result.item?.name} ({result.item?.rarity})</div>
                  <div className="text-sm text-white/70">{result.item?.weight.toFixed(2)} kg · {result.item?.value} PR · +{result.xp} XP</div>
                </>
              ) : (
                <>
                  <div className="text-2xl font-bold text-[#ef4444] mb-2">😞 Escapeu</div>
                  <div className="text-sm text-white/70">{result.message}</div>
                </>
              )}
              <button onClick={() => { setPhase("idle"); setResult(null); setHookData(null); setCastData(null); }} className="mt-4 px-6 py-2 rounded bg-[#38bdf8] text-[#06121f] font-bold hover:bg-[#7dd3fc]">Pescar novamente</button>
            </div>
          )}

          <p className="text-xs text-white/40 absolute bottom-4 left-4">cast → shake(AGITAR) → hook → minigame validado pelo servidor</p>
        </main>
      </div>
    </div>
  );
}
