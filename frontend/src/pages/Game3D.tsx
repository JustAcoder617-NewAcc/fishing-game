import { useRef, useEffect, useState, useCallback } from "react";
import * as THREE from "three";
import { apiPost } from "@/lib/api";
import { setGame, useGame } from "@/game/store";
import { toast } from "sonner";
import { makeCharacter, makeRod } from "@/game/engine/models";
import type { ActionResult, CastData, HookData, ResolveData, MinigameTick } from "@/types/game";

const PLAYER_SPEED = 4;
const ROD_COLOR = "#8b4513";
const INTERACT_DIST = 4;

function playerIdKey(): string {
  let id = localStorage.getItem("seis_ilhas_player");
  if (!id) {
    id = `p_${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}`;
    localStorage.setItem("seis_ilhas_player", id);
  }
  return id;
}

async function act<D = unknown>(path: string, body: Record<string, unknown> = {}): Promise<ActionResult<D>> {
  const res = await apiPost<ActionResult<D>>(path, { player_id: playerIdKey(), ...body });
  setGame({ player: res.player });
  for (const n of res.notes) toast(n.title, { description: n.message });
  return res;
}

export default function Game3D() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [playerId, setPlayerId] = useState<string>("");
  const [connected, setConnected] = useState(false);
  const [status, setStatus] = useState<"idle" | "casting" | "waiting" | "biting" | "minigame" | "result">("idle");
  const [firstPerson, setFirstPerson] = useState(false);
  const [cameraDistance, setCameraDistance] = useState(6);
  const [castData, setCastData] = useState<CastData | null>(null);
  const [hookData, setHookData] = useState<HookData | null>(null);
  const [result, setResult] = useState<{ caught: boolean; item?: any; xp?: number; message: string } | null>(null);
  const [shakeCount, setShakeCount] = useState(0);
  const [countdown, setCountdown] = useState(0);
  const [interactPrompt, setInteractPrompt] = useState<string | null>(null);

  const [mg, setMg] = useState<{
    bar: number; fish: number; barVel: number; fishTarget: number;
    progress: number; t: number; done: boolean; holding: boolean;
    log: MinigameTick[]; diff: any;
  } | null>(null);

  const sceneRef = useRef<THREE.Scene | null>(null);
  const cameraRef = useRef<THREE.Camera | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const playerRef = useRef<THREE.Group | null>(null);
  const rodRef = useRef<THREE.Group | null>(null);
  const lineRef = useRef<THREE.Line | null>(null);
  const waterRef = useRef<THREE.Mesh | null>(null);
  const npcRef = useRef<THREE.Group | null>(null);
  const keys = useRef<Record<string, boolean>>({});
  const pointerLocked = useRef(false);
  const yaw = useRef(0);
  const pitch = useRef(0);

  const player = useGame((s) => s.player);
  const world = useGame((s) => s.world);

  const initPlayer = useCallback(async () => {
    const id = playerIdKey();
    setPlayerId(id);
    localStorage.setItem("seis_ilhas_started", "1");
    try {
      await act("/player/init", { player_id: id });
      setConnected(true);
    } catch (e: any) {
      toast.error("Backend não alcançado em http://localhost:8000. Suba o servidor com MongoDB.");
    }
  }, []);

  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();

  // ---------- Three.js setup ----------
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b1a2c);
    scene.fog = new THREE.Fog(0x0b1a2c, 25, 140);

    const camera = new THREE.PerspectiveCamera(60, canvas.clientWidth / canvas.clientHeight, 0.1, 300);
    camera.position.set(0, 2, 6);

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setSize(canvas.clientWidth, canvas.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;

    const ambient = new THREE.AmbientLight(0xffffff, 0.5);
    scene.add(ambient);
    const sun = new THREE.DirectionalLight(0xffffff, 0.9);
    sun.position.set(40, 80, 40);
    sun.castShadow = true;
    scene.add(sun);

    // Água com animação de vértices (ondas)
    const waterGeo = new THREE.PlaneGeometry(400, 400, 64, 64);
    waterGeo.rotateX(-Math.PI / 2);
    const waterMat = new THREE.MeshStandardMaterial({
      color: 0x1e5a8a, roughness: 0.4, metalness: 0.1, flatShading: true,
    });
    const water = new THREE.Mesh(waterGeo, waterMat);
    water.position.y = 0;
    water.receiveShadow = true;
    scene.add(water);
    waterRef.current = water;

    // Areia da ilha
    const sand = new THREE.Mesh(
      new THREE.CircleGeometry(26, 64),
      new THREE.MeshStandardMaterial({ color: 0xe6d2b5, roughness: 1 })
    );
    sand.rotation.x = -Math.PI / 2;
    sand.position.y = 0.02;
    sand.receiveShadow = true;
    scene.add(sand);

    // Grama central
    const grass = new THREE.Mesh(
      new THREE.CircleGeometry(16, 64),
      new THREE.MeshStandardMaterial({ color: 0x4a8a3a, roughness: 1 })
    );
    grass.rotation.x = -Math.PI / 2;
    grass.position.y = 0.03;
    grass.receiveShadow = true;
    scene.add(grass);

    // Árvores decorativas
    for (let i = 0; i < 14; i++) {
      const ang = Math.random() * Math.PI * 2;
      const r = 7 + Math.random() * 14;
      const trunk = new THREE.Mesh(
        new THREE.CylinderGeometry(0.28, 0.38, 3, 8),
        new THREE.MeshStandardMaterial({ color: 0x5d4037 })
      );
      trunk.position.set(Math.cos(ang) * r, 1.5, Math.sin(ang) * r);
      trunk.castShadow = true;
      trunk.receiveShadow = true;
      scene.add(trunk);
      const leaves = new THREE.Mesh(
        new THREE.ConeGeometry(1.6, 3.2, 8),
        new THREE.MeshStandardMaterial({ color: 0x1b5e20 })
      );
      leaves.position.set(Math.cos(ang) * r, 3.6, Math.sin(ang) * r);
      leaves.castShadow = true;
      leaves.receiveShadow = true;
      scene.add(leaves);
    }

    // Marco de spawn da ilha
    const marker = new THREE.Mesh(
      new THREE.BoxGeometry(1.2, 2.4, 1.2),
      new THREE.MeshStandardMaterial({ color: 0xffd54f })
    );
    marker.position.set(0, 1.2, 0);
    marker.castShadow = true;
    marker.receiveShadow = true;
    scene.add(marker);

    // NPC Arquiteto (perto da doca)
    const npc = makeCharacter("#1e3a5f", "#b8860b");
    npc.position.set(-6, 0, 8);
    npc.castShadow = true;
    npc.receiveShadow = true;
    scene.add(npc);
    npcRef.current = npc;

    const npcLabel = new THREE.Mesh(
      new THREE.BoxGeometry(2.2, 0.35, 0.12),
      new THREE.MeshBasicMaterial({ color: 0xffd54f })
    );
    npcLabel.position.set(0, 4.2, 0);
    npc.add(npcLabel);

    // Personagem (jogador)
    const player = makeCharacter("#e0b48a", "#166534");
    player.position.set(0, 0.6, 4);
    player.castShadow = true;
    player.receiveShadow = true;
    scene.add(player);
    playerRef.current = player;

    const hand = new THREE.Object3D();
    hand.position.set(0.45, 0.9, 0.2);
    player.add(hand);

    const rod = makeRod(ROD_COLOR);
    rod.position.set(0.45, 0.9, 0.2);
    rod.rotation.z = -0.8;
    player.add(rod);
    rodRef.current = rod;

    const tip = rod.children.find((c) => (c as THREE.Object3D).name === "tip") as THREE.Object3D;
    const lineGeom = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0, -6)
    ]);
    const line = new THREE.Line(lineGeom, new THREE.LineBasicMaterial({ color: 0xe0e0e0 }));
    if (tip) tip.add(line);
    lineRef.current = line;

    sceneRef.current = scene;
    cameraRef.current = camera;
    rendererRef.current = renderer;

    // ---------- Input ----------
    canvas.addEventListener("click", () => {
      if (document.pointerLockElement !== canvas) {
        canvas.requestPointerLock();
      }
    });
    document.addEventListener("pointerlockchange", () => {
      pointerLocked.current = !!document.pointerLockElement;
    });

    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      setCameraDistance((d) => Math.max(3, Math.min(14, d - e.deltaY * 0.02)));
    };
    canvas.addEventListener("wheel", onWheel, { passive: false });

    const onKeyDown = (e: KeyboardEvent) => {
      keys.current[e.code] = true;
      if (e.key === "v" || e.key === "V") setFirstPerson((f) => !f);
      if ((e.key === "e" || e.key === "E") && interactPrompt) {
        void initPlayer();
      }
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
    const onClick = (e: MouseEvent) => {
      if (!pointerLocked.current || status !== "idle") return;
      // Raycast na água para lançar a vara
      mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
      mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
      raycaster.setFromCamera(mouse, camera);
      const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
      const target = new THREE.Vector3();
      raycaster.ray.intersectPlane(plane, target);
      if (target) {
        const dist = Math.sqrt(target.x * target.x + target.z * target.z);
        if (dist < 60) {
          void doCast(target.x, target.z);
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("mousemove", onMouseMove);
    canvas.addEventListener("click", onClick);

    const resize = () => {
      if (!canvas || !camera || !renderer) return;
      camera.aspect = canvas.clientWidth / canvas.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(canvas.clientWidth, canvas.clientHeight);
    };
    window.addEventListener("resize", resize);

    // ---------- Loop ----------
    let last = performance.now();
    const loop = (now: number) => {
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;

      // Animar água
      if (waterRef.current) {
        const time = now / 1000;
        const posAttr = waterRef.current.geometry.attributes.position;
        for (let i = 0; i < posAttr.count; i++) {
          const x = posAttr.getX(i);
          const z = posAttr.getZ(i);
          posAttr.setY(i, 0.3 * Math.sin(x * 0.8 + time * 2) + 0.2 * Math.cos(z * 0.6 + time * 1.5));
        }
        posAttr.needsUpdate = true;
        waterRef.current.geometry.computeVertexNormals();
      }

      if (playerRef.current && cameraRef.current) {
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
        const p = playerRef.current;
        p.position.x += dx * PLAYER_SPEED * dt;
        p.position.z += dz * PLAYER_SPEED * dt;
        p.position.y = 0.6;
        p.rotation.y = yaw.current;

        // Proximidade NPC
        if (npcRef.current) {
          const d = p.position.distanceTo(npcRef.current.position);
          setInteractPrompt(d < INTERACT_DIST ? "[E] Falar com o Arquiteto (Barco)" : null);
        }

        // Câmera
        if (!firstPerson) {
          const camOffset = new THREE.Vector3(0, 1.6, cameraDistance).applyQuaternion(new THREE.Quaternion().setFromEuler(new THREE.Euler(0, yaw.current, 0, "YXZ")));
          cameraRef.current.position.copy(p.position).add(camOffset);
          cameraRef.current.lookAt(p.position.clone().add(new THREE.Vector3(0, 1, 0)));
        } else {
          const eye = p.position.clone().add(new THREE.Vector3(0, 1.15, 0));
          cameraRef.current.position.copy(eye);
          cameraRef.current.rotation.order = "YXZ";
          cameraRef.current.rotation.set(pitch.current, yaw.current, 0);
        }

        const walk = (Math.abs(dx) + Math.abs(dz)) > 0.01;
        const legs = p.children[0] as THREE.Mesh;
        const legs2 = p.children[1] as THREE.Mesh;
        if (walk) {
          const t = now / 300;
          legs.position.y = 0.6 + Math.sin(t) * 0.05;
          legs2.position.y = 0.6 + Math.sin(t + Math.PI) * 0.05;
        } else {
          legs.position.y = 0.6;
          legs2.position.y = 0.6;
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

      rendererRef.current?.render(scene, camera);
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);

    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("resize", resize);
      canvas.removeEventListener("wheel", onWheel);
      canvas.removeEventListener("click", onClick);
      document.exitPointerLock();
      renderer.dispose();
    };
  }, [status, playerId, act, initPlayer]);

  // ---------- Ações de pesca ----------
  const doCast = async (x: number, z: number) => {
    if (!connected) return;
    try {
      const res = await act<CastData>("/fishing/cast", { x, z });
      setCastData(res.data);
      setShakeCount(0);
      setCountdown(Math.ceil(res.data.bite_delay));
      setStatus("casting");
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
      const res = await act<{ shakes: number; bite_at: number; remaining: number }>("/fishing/shake", { cast_id: castData.cast_id });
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
      const res = await act<HookData>("/fishing/hook", { cast_id: castData.cast_id });
      setHookData(res.data);
      setStatus("minigame");
      setMg({
        bar: 0.5, fish: 0.5, barVel: 0, fishTarget: 0.5,
        progress: res.data.difficulty.start_progress, t: 0, done: false, holding: false,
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
      const res = await act<ResolveData>("/fishing/resolve", { cast_id: castData.cast_id, log: mg.log });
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
      const res = await act<{ earned: number }>("/sell");
      toast.success(`Vendeu tudo por ${res.data.earned} PR`);
    } catch (e: any) {
      toast.error(e?.body?.detail || "Falha ao vender");
    }
  };

  const money = player?.money ?? 0;
  const level = player?.level?.level ?? 1;
  const xp = player?.level?.xp ?? 0;
  const nextXp = player?.level?.next_level_xp ?? 100;
  const islandName = world?.weather ? "Arquipélago" : "Mar Aberto";

  return (
    <div className="relative w-full h-screen bg-[#06121f] text-white overflow-hidden">
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full z-0" tabIndex={0} autoFocus />

      {/* ---------- HUD TOPO ---------- */}
      <div className="absolute inset-0 z-20 pointer-events-none flex flex-col justify-between p-4">
        <div className="flex justify-between items-start pointer-events-auto">
          <div className="p-3 rounded-xl bg-black/60 border border-white/10 backdrop-blur-sm">
            <div className="text-xs text-white/50 uppercase tracking-wider">Jogador</div>
            <div className="text-sm font-bold">{playerId}</div>
            <div className="text-xs text-white/50">{connected ? "Conectado ao servidor" : "Sem conexão"}</div>
            <div className="text-xs text-white/50 mt-1">Nível {level} · {money} PR</div>
          </div>
          <div className="p-3 rounded-xl bg-black/60 border border-white/10 backdrop-blur-sm text-center">
            <div className="text-xs text-white/50 uppercase tracking-wider">Localização</div>
            <div className="text-sm font-bold">{islandName}</div>
            <div className="text-xs text-white/50 mt-1">
              {connected ? `Dia ${Math.floor((world?.server_time ?? 0) / 60)}` : "—"}
            </div>
          </div>
          <div className="p-3 rounded-xl bg-black/60 border border-white/10 backdrop-blur-sm text-right">
            <div className="text-xs text-white/50 uppercase tracking-wider">XP</div>
            <div className="text-sm font-bold">{xp} / {nextXp}</div>
            <div className="w-full bg-[#1f3a5c] h-1.5 mt-1 rounded overflow-hidden">
              <div className="bg-[#38bdf8] h-full" style={{ width: `${Math.min(100, (xp / Math.max(1, nextXp)) * 100)}%` }} />
            </div>
          </div>
        </div>

        {/* ---------- HUD INFERIOR (Hotbar + Oxigênio + Status) ---------- */}
        <div className="flex justify-between items-end pointer-events-auto">
          <div className="flex items-end gap-3">
            <div className="p-3 rounded-xl bg-black/60 border border-white/10 backdrop-blur-sm">
              <div className="text-xs text-white/50 uppercase tracking-wider">Vara</div>
              <div className="text-sm font-bold text-[#38bdf8]">{player?.rod_equipped ?? "inicial"}</div>
              <div className="text-xs text-white/50 mt-1">Iscas: {player?.baits?.[player?.bait_equipped ?? "inicial"] ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-black/60 border border-white/10 backdrop-blur-sm">
              <div className="text-xs text-white/50 uppercase tracking-wider">Totens</div>
              <div className="text-sm font-bold text-[#f43f5e]">{player?.totems?.length ?? 0}</div>
            </div>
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
            <button onClick={sellAll} className="px-4 py-2 rounded bg-[#b45309] text-white text-sm hover:bg-[#92400e]">
              Vender tudo
            </button>
          </div>
        </div>

        {/* Prompt de interação */}
        {interactPrompt && (
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 z-30 pointer-events-none">
            <div className="px-4 py-2 rounded bg-[#f59e0b]/90 text-[#06121f] font-bold text-sm backdrop-blur-sm">
              {interactPrompt}
            </div>
          </div>
        )}
      </div>

      {/* ---------- Overlay mundo (casting/waiting/biting/minigame/result) ---------- */}
      <div className="absolute inset-0 z-30 pointer-events-none flex flex-col justify-between p-6">
        {status === "casting" && castData && (
          <div className="absolute bottom-1/4 left-1/2 -translate-x-1/2 z-40 pointer-events-auto">
            <button
              onClick={doShake}
              onMouseDown={startHold}
              onMouseUp={stopHold}
              onMouseLeave={stopHold}
              className="px-10 py-5 rounded-full bg-[#ef4444] text-white text-3xl font-black shadow-[0_0_30px_rgba(239,68,68,0.9)] hover:scale-105 active:scale-95 border border-white/20"
            >
              AGITAR VARA
            </button>
            <div className="text-xs text-white/60 mt-3">Espaço ou clique para agitar · {shakeCount}x</div>
          </div>
        )}
        {status === "waiting" && castData && (
          <div className="absolute top-1/3 left-1/2 -translate-x-1/2 z-40 pointer-events-auto flex flex-col items-center">
            <div className="text-xl font-bold text-[#38bdf8] mb-2">🎣 Linha na água</div>
            <div className="text-3xl font-mono font-bold mb-4">{countdown}s até a mordida</div>
            <div className="text-xs text-white/50">Clique na água para reposicionar o arremesso</div>
          </div>
        )}
        {status === "biting" && castData && (
          <div className="absolute bottom-1/3 left-1/2 -translate-x-1/2 z-40 pointer-events-auto flex flex-col items-center gap-3">
            <div className="text-2xl font-bold text-[#facc15]">🐟 O peixe fisgou!</div>
            <button
              onClick={doHook}
              className="px-10 py-5 rounded-full bg-[#16a34a] text-white text-3xl font-black shadow-[0_0_30px_rgba(22,163,74,0.9)] hover:scale-105 active:scale-95 border border-white/20"
            >
              FISGAR AGORA
            </button>
            <div className="text-xs text-white/60">Janela de 3,5s — servidor decide o peixe</div>
          </div>
        )}
        {status === "minigame" && mg && hookData && (
          <div className="absolute inset-0 z-50 pointer-events-none flex flex-col items-center justify-center">
            <div className="pointer-events-auto w-full max-w-md">
              <div className="flex justify-between mb-2 text-sm text-white/80">
                <span>{hookData.fish.name}</span>
                <span>{Math.round(mg.progress * 100)}%</span>
              </div>
              <div className="w-full h-4 bg-[#112230] rounded-full mb-4 relative overflow-hidden border border-white/20">
                <div className="h-full bg-[#f59e0b] rounded-full absolute top-0 bottom-0"
                  style={{ left: `${Math.max(0, mg.fishTarget - mg.diff.bar_width / 2) * 100}%`, width: `${mg.diff.bar_width * 100}%`, opacity: 0.6 }} />
                <div className="h-full bg-white rounded-full absolute top-0 bottom-0 z-10"
                  style={{ left: `${mg.bar * 100}%`, width: "8%" }} />
              </div>
              <div className="text-xs text-white/50 mb-4">Segure para levantar a barra sobre o peixe</div>
              <div className="flex gap-3 mb-4">
                <button
                  onMouseDown={startHold}
                  onMouseUp={stopHold}
                  onMouseLeave={stopHold}
                  className="flex-1 py-4 rounded bg-[#16a34a] text-white font-bold hover:bg-[#15803d] active:scale-95"
                >
                  SEGURAR BARRA
                </button>
                <button onClick={giveUp} className="px-6 py-4 rounded bg-[#b45309] text-white font-bold hover:bg-[#92400e]">
                  DESISTIR
                </button>
              </div>
              <p className="text-xs text-white/50">O servidor valida cada tick do seu minigame.</p>
            </div>
          </div>
        )}
        {result && status === "result" && (
          <div className="absolute top-1/4 left-1/2 -translate-x-1/2 z-60 pointer-events-auto flex flex-col items-center gap-3 p-5 rounded-2xl bg-black/70 border border-white/20 backdrop-blur-sm">
            {result.caught ? (
              <>
                <div className="text-3xl font-bold text-[#16a34a]">🎉 Capturado!</div>
                <div className="text-xl">{result.item?.name}</div>
                <div className="text-sm text-white/70">{result.item?.weight.toFixed(2)} kg · {result.item?.value} PR · +{result.xp} XP</div>
              </>
            ) : (
              <>
                <div className="text-3xl font-bold text-[#ef4444]">😞 Escapeu</div>
                <div className="text-sm text-white/70">{result.message}</div>
              </>
            )}
            <button
              onClick={() => { setStatus("idle"); setResult(null); setHookData(null); setCastData(null); }}
              className="px-8 py-3 rounded bg-[#38bdf8] text-[#06121f] font-bold hover:bg-[#7dd3fc]"
            >
              Pescar novamente
            </button>
          </div>
        )}
      </div>

      {/* Instruções de controle */}
      {!connected && (
        <div className="absolute inset-0 z-10 flex flex-col items-center justify-center text-white">
          <h1 className="text-4xl font-bold mb-4">As Seis Ilhas</h1>
          <p className="text-lg mb-8">Clique para mirar e capturar o mouse · WASD para mover · Scroll para zoom</p>
          <p className="text-white/60">V = 1ª/3ª pessoa · E = interagir · Espaço = agitar</p>
          <button onClick={initPlayer} className="px-8 py-3 rounded bg-[#16a34a] text-white font-bold hover:bg-[#15803d]">
            Iniciar perfil
          </button>
        </div>
      )}
    </div>
  );
}
