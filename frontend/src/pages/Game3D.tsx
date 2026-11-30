import { useRef, useEffect, useState, useCallback } from "react";
import * as THREE from "three";
import { apiPost, ApiError } from "@/lib/api";
import { setGame, getGame } from "@/game/store";
import { toast } from "sonner";
import type { ActionResult, CastData, HookData, ResolveData, MinigameTick } from "@/types/game";

const API = "/api";

async function act<D = unknown>(path: string, body: Record<string, unknown> = {}): Promise<ActionResult<D>> {
  const res = await apiPost<ActionResult<D>>(API + path, { player_id: playerIdKey(), ...body });
  setGame({ player: res.player });
  for (const n of res.notes) toast(n.title, { description: n.message });
  return res;
}

const PLAYER_SPEED = 4;
const ROD_COLOR = "#8b4513";

export default function Game3D() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [playerId, setPlayerId] = useState<string>("");
  const [connected, setConnected] = useState(false);
  const [status, setStatus] = useState<"idle" | "casting" | "waiting" | "biting" | "minigame" | "result">("idle");
  const [castData, setCastData] = useState<CastData | null>(null);
  const [hookData, setHookData] = useState<HookData | null>(null);
  const [result, setResult] = useState<{ caught: boolean; item?: any; xp?: number; message: string } | null>(null);
  const [shakeCount, setShakeCount] = useState(0);
  const [countdown, setCountdown] = useState(0);
  const [firstPerson, setFirstPerson] = useState(false);

  // Minigame overlay state
  const [mg, setMg] = useState<{
    bar: number; fish: number; barVel: number; fishTarget: number;
    progress: number; t: number; done: boolean; log: MinigameTick[]; diff: any;
  } | null>(null);
  // Three objects
  const sceneRef = useRef<THREE.Scene | null>(null);
  const cameraRef = useRef<THREE.Camera | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const playerRef = useRef<THREE.Group | null>(null);
  const rodRef = useRef<THREE.Group | null>(null);
  const handRef = useRef<THREE.Object3D | null>(null);
  const lineRef = useRef<THREE.Line | null>(null);
  const keys = useRef<Record<string, boolean>>({});
  const pointerLocked = useRef(false);
  const yaw = useRef(0);
  const pitch = useRef(0);

  const playerIdKey = useCallback(() => {
    let id = localStorage.getItem("seis_ilhas_player");
    if (!id) {
      id = `p_${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}`;
      localStorage.setItem("seis_ilhas_player", id);
    }
    return id;
  }, []);

  const initPlayer = useCallback(async () => {
    const id = playerIdKey();
    setPlayerId(id);
    localStorage.setItem("seis_ilhas_started", "1");
    try {
      await apiAct("/player/init", { player_id: id });
      setConnected(true);
    } catch (e: any) {
      toast.error("Backend não alcançado em http://localhost:8001. Suba o servidor com MongoDB.");
    }
  }, [playerIdKey, apiAct]);

  // ---------- Three.js setup ----------
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x87ceeb);
    scene.fog = new THREE.Fog(0x87ceeb, 20, 120);

    const camera = new THREE.PerspectiveCamera(60, canvas.clientWidth / canvas.clientHeight, 0.1, 200);
    camera.position.set(0, 2, 6);

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setSize(canvas.clientWidth, canvas.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    const ambient = new THREE.AmbientLight(0xffffff, 0.6);
    scene.add(ambient);
    const sun = new THREE.DirectionalLight(0xffffff, 0.8);
    sun.position.set(30, 60, 30);
    scene.add(sun);

    // Água
    const water = new THREE.Mesh(
      new THREE.PlaneGeometry(200, 200),
      new THREE.MeshStandardMaterial({ color: 0x1e5a8a, roughness: 0.8, metalness: 0.1 })
    );
    water.rotation.x = -Math.PI / 2;
    water.position.y = 0;
    scene.add(water);

    // Areia da Ilha da Amizade
    const sand = new THREE.Mesh(
      new THREE.CircleGeometry(22, 32),
      new THREE.MeshStandardMaterial({ color: 0xd4a373, roughness: 1 })
    );
    sand.rotation.x = -Math.PI / 2;
    sand.position.y = 0.01;
    scene.add(sand);

    // Grama da ilha
    const grass = new THREE.Mesh(
      new THREE.CircleGeometry(18, 32),
      new THREE.MeshStandardMaterial({ color: 0x3a8a3a, roughness: 1 })
    );
    grass.rotation.x = -Math.PI / 2;
    grass.position.y = 0.02;
    scene.add(grass);

    // Palminha / decoração da ilha
    for (let i = 0; i < 12; i++) {
      const ang = Math.random() * Math.PI * 2;
      const r = 6 + Math.random() * 10;
      const trunk = new THREE.Mesh(
        new THREE.CylinderGeometry(0.25, 0.35, 2.5, 8),
        new THREE.MeshStandardMaterial({ color: 0x5d4037 })
      );
      trunk.position.set(Math.cos(ang) * r, 1.25, Math.sin(ang) * r);
      scene.add(trunk);
      const leaves = new THREE.Mesh(
        new THREE.ConeGeometry(1.4, 2.2, 8),
        new THREE.MeshStandardMaterial({ color: 0x1b5e20 })
      );
      leaves.position.set(Math.cos(ang) * r, 3.4, Math.sin(ang) * r);
      scene.add(leaves);
    }

    // Marco de spawn da ilha
    const marker = new THREE.Mesh(
      new THREE.BoxGeometry(1, 2, 1),
      new THREE.MeshStandardMaterial({ color: 0xffd54f })
    );
    marker.position.set(0, 1, 0);
    scene.add(marker);

    // Personagem (pescador bloco + vara)
    const player = new THREE.Group();
    scene.add(player);
    player.position.set(0, 0.6, 4);

    const skin = new THREE.MeshStandardMaterial({ color: 0xe0b48a });
    const shirt = new THREE.MeshStandardMaterial({ color: 0x166534 });
    const pants = new THREE.MeshStandardMaterial({ color: 0x1e3a5f });

    const legs = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.9, 0.35), pants);
    legs.position.set(-0.22, 0.05, 0);
    player.add(legs);
    const legs2 = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.9, 0.35), pants);
    legs2.position.set(0.22, 0.05, 0);
    player.add(legs2);

    const body = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.7, 0.35), shirt);
    body.position.set(0, 0.75, 0);
    player.add(body);

    const head = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.45, 0.45), skin);
    head.position.set(0, 1.25, 0);
    player.add(head);

    const hat = new THREE.Mesh(
      new THREE.CylinderGeometry(0.5, 0.55, 0.18, 12),
      new THREE.MeshStandardMaterial({ color: 0xb8860b })
    );
    hat.position.set(0, 1.48, 0);
    player.add(hat);

    // Mão direita (âncora da vara)
    const hand = new THREE.Object3D();
    hand.position.set(0.32, 0.75, 0.18);
    player.add(hand);
    handRef.current = hand;

    // Vara de pesca
    const rod = new THREE.Group();
    const stick = new THREE.Mesh(
      new THREE.CylinderGeometry(0.03, 0.06, 3.2, 8),
      new THREE.MeshStandardMaterial({ color: ROD_COLOR })
    );
    stick.position.y = -1.6;
    stick.rotation.z = Math.PI / 2;
    rod.add(stick);
    const tip = new THREE.Object3D();
    tip.name = "tip";
    tip.position.set(0, -3.2, 0);
    rod.add(tip);
    rod.position.set(0.32, 0.75, 0.18);
    rod.rotation.z = -0.5;
    rod.rotation.x = 0.2;
    player.add(rod);
    rodRef.current = rod;

    const lineGeom = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, -3.2, 0), new THREE.Vector3(0, -3.2, -6)]);
    const line = new THREE.Line(lineGeom, new THREE.LineBasicMaterial({ color: 0xe0e0e0 }));
    rod.add(line);
    lineRef.current = line;

    sceneRef.current = scene;
    cameraRef.current = camera;
    rendererRef.current = renderer;
    playerRef.current = player;

    // Controle de pointer lock (clique para mirar)
    canvas.addEventListener("click", () => {
      canvas.requestPointerLock();
    });
    document.addEventListener("pointerlockchange", () => {
      pointerLocked.current = !!document.pointerLockElement;
    });

    const onKeyDown = (e: KeyboardEvent) => {
      keys.current[e.code] = true;
      if (e.key === "v" || e.key === "V") setFirstPerson((f) => !f);
      if ((e.key === " " || e.code === "Space") && status === "waiting") {
        void doShake();
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      keys.current[e.code] = false;
    };
    const onMouseMove = (e: MouseEvent) => {
      if (!pointerLocked.current) return;
      yaw.current -= e.movementX * 0.002;
      pitch.current -= e.movementY * 0.002;
      pitch.current = Math.max(-Math.PI / 2 + 0.05, Math.min(Math.PI / 2 - 0.05, pitch.current));
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("mousemove", onMouseMove);

    const resize = () => {
      if (!canvas || !camera || !renderer) return;
      camera.aspect = canvas.clientWidth / canvas.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(canvas.clientWidth, canvas.clientHeight);
    };
    window.addEventListener("resize", resize);

    // Loop principal
    let last = performance.now();
    const loop = (now: number) => {
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;

      if (player && camera) {
        // Movimento WASD/setas relativos à câmera (terceira pessoa) ou à vista (primeira)
        const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, yaw.current, 0, "YXZ")));
        const right = new THREE.Vector3(1, 0, 0).applyQuaternion(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, yaw.current, 0, "YXZ")));
        forward.y = 0; right.y = 0;
        forward.normalize(); right.normalize();

        let dx = 0, dz = 0;
        if (keys.current["KeyW"] || keys.current["ArrowUp"]) { dx += forward.x; dz += forward.z; }
        if (keys.current["KeyS"] || keys.current["ArrowDown"]) { dx -= forward.x; dz -= forward.z; }
        if (keys.current["KeyD"] || keys.current["ArrowRight"]) { dx += right.x; dz += right.z; }
        if (keys.current["KeyA"] || keys.current["ArrowLeft"]) { dx -= right.x; dz -= right.z; }

        const len = Math.sqrt(dx * dx + dz * dz);
        if (len > 0) { dx /= len; dz /= len; }
        player.position.x += dx * PLAYER_SPEED * dt;
        player.position.z += dz * PLAYER_SPEED * dt;
        player.position.y = 0.6;
        player.rotation.y = yaw.current;

        // Câmera terceira pessoa atrás do personagem
        if (!firstPerson) {
          const camOffset = new THREE.Vector3(0, 1.6, 5).applyQuaternion(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, yaw.current, 0, "YXZ")));
          camera.position.copy(player.position).add(camOffset);
          camera.lookAt(player.position.clone().add(new THREE.Vector3(0, 1, 0)));
        } else {
          // Primeira pessoa: câmera na cabeça
          const eye = player.position.clone().add(new THREE.Vector3(0, 1.15, 0));
          camera.position.copy(eye);
          camera.rotation.order = "YXZ";
          camera.rotation.set(pitch.current, yaw.current, 0);
        }

        // Animação de andar simples
        const walk = (Math.abs(dx) + Math.abs(dz)) > 0.01;
        if (walk) {
          const t = now / 300;
          legs.position.y = 0.05 + Math.sin(t) * 0.04;
          legs2.position.y = 0.05 + Math.sin(t + Math.PI) * 0.04;
        } else {
          legs.position.y = 0.05;
          legs2.position.y = 0.05;
        }
      }

      // Minigame tick
      if (status === "minigame" && mg) {
        const dt2 = 0.05;
        const t = mg.t + dt2;
        let { fish, fishTarget } = mg;
        const changeInterval = 1 / Math.max(0.1, mg.diff.direction_changes);
        const nextTarget = Math.random() < dt2 / changeInterval
          ? Math.min(0.97, Math.max(0.03, fish + (Math.random() * 2 - 1) * mg.diff.intensity * 0.8))
          : fishTarget;
        const speed = mg.diff.fish_speed;
        const diff2 = nextTarget - fish;
        const nfish = Math.min(1, Math.max(0, fish + Math.sign(diff2) * Math.min(Math.abs(diff2), speed * dt2)));

        let { bar, barVel } = mg;
        const accel = mg.holding ? mg.diff.player_force : -mg.diff.player_gravity;
        const nvel = (barVel + accel * dt2) * 0.94;
        const nbar = Math.min(1, Math.max(0, bar + nvel * dt2));
        const half = mg.diff.bar_width / 2;
        if (nbar <= half) { barVel = Math.max(0, nvel) * -0.3; }
        else if (nbar >= 1 - half) { barVel = Math.min(0, nvel) * -0.3; }
        else { barVel = nvel; }

        const overlap = Math.abs(nfish - nbar) <= half;
        const nprogress = Math.min(1, Math.max(0, mg.progress + (overlap ? mg.diff.catch_rate : -mg.diff.loss_rate) * dt2));
        const nlog = [...mg.log, { t, bar: nbar, fish: nfish, progress: nprogress, holding: mg.holding }];
        const done = nprogress >= 1 || t > (mg.diff.max_seconds ?? 150) + 5;
        setMg({ ...mg, fish: nfish, fishTarget: nextTarget, bar: nbar, barVel, progress: nprogress, t, log: nlog, done });
      }
      renderer.render(scene, camera);
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);

    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("resize", resize);
      document.exitPointerLock();
      renderer.dispose();
    };
  }, [status, playerId, apiAct]);

  // ---------- Ações de pesca ----------
  const doCast = async () => {
    if (!connected) return;
    try {
      const res = await apiAct<CastData>("/fishing/cast", { x: 0, z: 74 });
      setCastData(res.data);
      setShakeCount(0);
      setCountdown(Math.ceil(res.data.bite_delay));
      setStatus("casting");
      const start = Date.now();
      const biteAt = Date.now() + res.data.bite_delay * 1000;
      const iv = setInterval(() => {
        const rem = Math.ceil((biteAt - Date.now()) / 1000);
        setCountdown(rem);
        if (rem <= 0) { clearInterval(iv); setStatus("waiting"); }
      }, 200);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao arremessar");
    }
  };

  const doShake = async () => {
    if (!castData) return;
    try {
      const res = await apiAct<{ shakes: number; bite_at: number; remaining: number }>("/fishing/shake", { cast_id: castData.cast_id });
      setShakeCount(res.data.shakes);
      const biteAt = res.data.bite_at * 1000;
      const iv = setInterval(() => {
        const rem = Math.ceil((biteAt - Date.now()) / 1000);
        setCountdown(rem);
        if (rem <= 0) { clearInterval(iv); setStatus("biting"); }
      }, 200);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao agitar");
    }
  };

  const doHook = async () => {
    if (!castData) return;
    try {
      const res = await apiAct<HookData>("/fishing/hook", { cast_id: castData.cast_id });
      setHookData(res.data);
      setStatus("minigame");
      setMg({
        bar: 0.5, fish: 0.5, barVel: 0, fishTarget: 0.5,
        progress: res.data.difficulty.start_progress, t: 0, done: false,
        log: [{ t: 0, bar: 0.5, fish: 0.5, progress: res.data.difficulty.start_progress, holding: false }],
        diff: res.data.difficulty,
      });
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao fisgar");
      setStatus("idle");
    }
  };

  const startHold = () => setMg((s) => (s ? { ...s, holding: true } : null));
  const stopHold = () => setMg((s) => (s ? { ...s, holding: false } : null));

  const doResolve = async () => {
    if (!castData || !mg) return;
    try {
      const res = await apiAct<ResolveData>("/fishing/resolve", { cast_id: castData.cast_id, log: mg.log });
      setStatus("result");
      setResult({
        caught: res.data.caught,
        item: res.data.item,
        xp: res.data.xp_gained,
        message: res.data.caught ? `Capturou ${res.data.item?.name}!` : "O peixe escapou.",
      });
      setMg(null);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao resolver");
      setStatus("idle");
    }
  };

  const giveUp = () => {
    setMg((s) => (s ? { ...s, done: true } : null));
    void doResolve();
  };

  const sellAll = async () => {
    try {
      const res = await apiAct<{ earned: number }>("/sell");
      toast.success(`Vendeu tudo por ${res.data.earned} PR`);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao vender");
    }
  };

  const buy = async (category: string, itemId: string) => {
    try {
      await apiAct("/shop/buy", { category, item_id: itemId, qty: 1 });
      toast.success("Comprado");
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao comprar");
    }
  };

  const player = getGame().player;
  const rarityColor: Record<string, string> = {
    comum: "#94A3B8", incomum: "#22C55E", raro: "#0EA5E9", epico: "#A855F7",
    lendario: "#F59E0B", mitico: "#EC4899", secreto: "#F43F5E",
  };

  return (
    <div className="relative w-full h-screen bg-[#06121f] text-white overflow-hidden">
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full z-0" tabIndex={0} autoFocus />
      <div className="absolute inset-0 z-10 flex flex-col justify-between p-6 pointer-events-none">
        <div className="flex justify-between items-start pointer-events-auto">
          <div className="p-3 rounded-xl bg-black/50 border border-white/10 backdrop-blur-sm">
            <div className="text-xs text-white/50 uppercase tracking-wider">Jogador</div>
            <div className="text-sm font-bold">{playerId}</div>
            <div className="text-xs text-white/50">{connected ? "Conectado ao servidor" : "Sem conexão"}</div>
            <div className="text-xs text-white/50 mt-1">Nível {player?.level?.level ?? 1} · {player?.money ?? 0} PR</div>
          </div>
          <div className="text-xs text-white/50 pointer-events-auto mt-4">
            WASD/Setas para mover · Clique para mirar · V = 1ª/3ª pessoa · Espaço = AGITAR
          </div>
        </div>

        <div className="flex justify-between items-end pointer-events-auto">
          <div className="text-right">
            <div className="text-xs text-white/40">Status</div>
            <div className="text-sm font-bold capitalize">{status}</div>
            {status === "casting" || status === "waiting" ? (
              <div className="text-xs text-[#facc15] mt-1">{countdown}s até a mordida · {shakeCount} agitações</div>
            ) : null}
          </div>
          <div className="flex gap-2">
            <button
              onClick={initPlayer}
              disabled={connected}
              className="px-4 py-2 rounded bg-[#16a34a] text-white text-sm hover:bg-[#15803d] disabled:opacity-50"
            >
              Iniciar perfil
            </button>
            <button
              onClick={() => setFirstPerson((f) => !f)}
              className="px-4 py-2 rounded bg-[#3b82f6] text-white text-sm hover:bg-[#2563eb]"
            >
              {firstPerson ? "3ª Pessoa" : "1ª Pessoa"}
            </button>
          </div>
        </div>
      </div>

      {/* Botão AGITAR no mundo */}
      {status === "casting" && castData && (
        <div className="absolute bottom-1/4 left-1/2 -translate-x-1/2 z-20 pointer-events-auto">
          <button
            onClick={doShake}
            className="px-8 py-4 rounded-full bg-[#ef4444] text-white text-2xl font-black shadow-[0_0_20px_rgba(239,68,68,0.8)] hover:scale-105 active:scale-95 border border-white/20"
          >
            AGITAR VARA
          </button>
          <div className="text-xs text-white/60 mt-2">Aperte Espaço ou clique no botão</div>
        </div>
      )}

      {/* Fisgar */}
      {status === "biting" && castData && (
        <div className="absolute bottom-1/3 left-1/2 -translate-x-1/2 z-20 pointer-events-auto flex flex-col items-center gap-3">
          <div className="text-2xl font-bold text-[#facc15]">🐏 O peixe fisgou!</div>
          <button onClick={doHook} className="px-8 py-4 rounded-full bg-[#16a34a] text-white text-2xl font-black shadow-[0_0_20px_rgba(22,163,74,0.8)] hover:scale-105 active:scale-95 border border-white/20">
            FISGAR AGORA
          </button>
          <div className="text-xs text-white/60">Janela de 3,5s — servidor decide o peixe</div>
        </div>
      )}

      {/* Minigame 3D overlay */}
      {status === "minigame" && mg && hookData && (
        <div className="absolute inset-0 z-30 pointer-events-none flex flex-col items-center justify-center">
          <div className="pointer-events-auto w-full max-w-md">
            <div className="flex justify-between mb-2 text-sm text-white/80">
              <span>{hookData.fish.name}</span>
              <span>{Math.round(mg.progress * 100)}%</span>
            </div>
            <div className="w-full h-3 bg-[#112230] rounded-full mb-4 relative overflow-hidden border border-white/20">
              <div className="h-full bg-[#f59e0b] rounded-full absolute top-0 bottom-0"
                style={{ left: `${Math.max(0, mg.fishTarget - mg.diff.bar_width / 2) * 100}%`, width: `${mg.diff.bar_width * 100}%`, opacity: 0.6 }} />
              <div className="h-full bg-white rounded-full absolute top-0 bottom-0 z-10"
                style={{ left: `${mg.bar * 100}%`, width: "8%" }} />
            </div>
            <div className="flex gap-3 mb-4">
              <button
                onMouseDown={startHold}
                onMouseUp={stopHold}
                onMouseLeave={stopHold}
                className="flex-1 py-3 rounded bg-[#16a34a] text-white font-bold hover:bg-[#15803d] active:scale-95"
              >
                SEGURAR BARRA
              </button>
              <button onClick={giveUp} className="px-6 py-3 rounded bg-[#b45309] text-white font-bold hover:bg-[#92400e]">
                DESISTIR
              </button>
            </div>
            <p className="text-xs text-white/50">O servidor replaya cada tick e decide se capturou.</p>
          </div>
        </div>
      )}

      {/* Resultado */}
      {result && status === "result" && (
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 z-40 pointer-events-auto flex flex-col items-center gap-3 p-4 rounded-2xl bg-black/60 border border-white/20 backdrop-blur-sm">
          {result.caught ? (
            <>
              <div className="text-2xl font-bold text-[#16a34a]">🎉 Capturado!</div>
              <div className="text-lg">{result.item?.name} ({result.item?.rarity})</div>
              <div className="text-sm text-white/70">{result.item?.weight.toFixed(2)} kg · {result.item?.value} PR · +{result.xp} XP</div>
            </>
          ) : (
            <>
              <div className="text-2xl font-bold text-[#ef4444]">😞 Escapeu</div>
              <div className="text-sm text-white/70">{result.message}</div>
            </>
          )}
          <button
            onClick={() => { setStatus("idle"); setResult(null); setHookData(null); setCastData(null); }}
            className="px-6 py-2 rounded bg-[#38bdf8] text-[#06121f] font-bold hover:bg-[#7dd3fc]"
          >
            Pescar novamente
          </button>
        </div>
      )}
    </div>
  );
}
