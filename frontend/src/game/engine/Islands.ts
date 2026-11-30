// Construção visual das seis ilhas (IslandSystem do cliente) + NPCs + pistas + cratera.
// Cada tema tem decoração própria. Retorna a lista de "interactables" usados pelo NPCSystem
// (o motor mostra "[E] ..." quando o jogador se aproxima).
import * as THREE from "three";
import type { Island } from "@/types/game";
import { islandHeight, CRATER_SCALE } from "./terrain";
import { makeCharacter, makeLabel, makeBoat } from "./models";

export type InteractKind = "vendor" | "architect" | "shop" | "radiation" | "descent" | "clue";
export interface Interactable { kind: InteractKind; islandId: string; pos: THREE.Vector3; label: string; object: THREE.Object3D }

const m = (color: string, opts: Partial<THREE.MeshStandardMaterialParameters> = {}) =>
  new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.8, ...opts });

// Paletas de cor do terreno por tema: [areia/base, meio, topo]
const PALETTE: Record<string, [string, string, string]> = {
  amizade: ["#f3dfa8", "#5fae4e", "#3f8a3a"],
  ciencia: ["#cfd8dc", "#8fa3ad", "#b0bec5"],
  abismos: ["#2b2d35", "#3d3f4a", "#55576a"],
  minas: ["#7a6a5a", "#5b4f45", "#9a8f86"],
  torre: ["#e9e4d8", "#9fc3a0", "#d8e2f0"],
  florestas: ["#c9b77a", "#2f7d32", "#1b5e20"],
};

/** Malha do terreno de uma ilha com cores por altura. */
function terrainMesh(isl: Island): THREE.Mesh {
  const size = isl.radius * 2.5;
  const seg = isl.theme === "abismos" ? 150 : isl.theme === "florestas" ? 120 : 80;
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position as THREE.BufferAttribute;
  const colors = new Float32Array(pos.count * 3);
  const [c0, c1, c2] = PALETTE[isl.theme].map((c) => new THREE.Color(c));
  const tmp = new THREE.Color();
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i) + isl.x;
    const z = pos.getZ(i) + isl.z;
    const h = islandHeight(isl, x, z);
    pos.setY(i, h);
    if (h < 1.5) tmp.copy(c0);
    else tmp.copy(c1).lerp(c2, Math.min(1, (h - 1.5) / Math.max(4, isl.height + 10)));
    if (h < -1) tmp.multiplyScalar(0.7);
    colors.set([tmp.r, tmp.g, tmp.b], i * 3);
  }
  geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  geo.computeVertexNormals();
  const mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.95 }));
  mesh.position.set(isl.x, 0, isl.z);
  mesh.receiveShadow = true;
  return mesh;
}

/** Coloca um objeto sobre o terreno (coordenadas relativas à ilha). */
function place(isl: Island, group: THREE.Group, obj: THREE.Object3D, rx: number, rz: number, yOff = 0) {
  obj.position.set(isl.x + rx, islandHeight(isl, isl.x + rx, isl.z + rz) + yOff, isl.z + rz);
  group.add(obj);
  return obj;
}

/** Pontos aleatórios estáveis sobre terra firme da ilha. */
function landPoints(isl: Island, count: number, minH = 1.2, maxR = 0.9): [number, number][] {
  const out: [number, number][] = [];
  let seed = isl.x * 13 + isl.z * 7 + 1;
  const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  for (let tries = 0; out.length < count && tries < count * 20; tries++) {
    const a = rnd() * Math.PI * 2;
    const r = Math.sqrt(rnd()) * isl.radius * maxR;
    const rx = Math.cos(a) * r;
    const rz = Math.sin(a) * r;
    if (islandHeight(isl, isl.x + rx, isl.z + rz) > minH) out.push([rx, rz]);
  }
  return out;
}

/** Árvores instanciadas (tronco + copa) — econômico para florestas densas. */
function trees(isl: Island, group: THREE.Group, pts: [number, number][], trunk: string, leaf: string, scale: number, palm = false) {
  const tGeo = new THREE.CylinderGeometry(0.3 * scale, 0.45 * scale, 5 * scale, 5);
  const lGeo = palm ? new THREE.ConeGeometry(2.6 * scale, 1.2 * scale, 6) : new THREE.IcosahedronGeometry(2.4 * scale, 0);
  const tMesh = new THREE.InstancedMesh(tGeo, m(trunk), pts.length);
  const lMesh = new THREE.InstancedMesh(lGeo, m(leaf), pts.length);
  const mtx = new THREE.Matrix4();
  pts.forEach(([rx, rz], i) => {
    const h = islandHeight(isl, isl.x + rx, isl.z + rz);
    const s = 0.8 + ((i * 37) % 10) / 20;
    mtx.compose(new THREE.Vector3(isl.x + rx, h + 2.5 * scale * s, isl.z + rz), new THREE.Quaternion(), new THREE.Vector3(s, s, s));
    tMesh.setMatrixAt(i, mtx);
    mtx.compose(new THREE.Vector3(isl.x + rx, h + 5.2 * scale * s, isl.z + rz), new THREE.Quaternion(), new THREE.Vector3(s, palm ? 0.6 * s : s, s));
    lMesh.setMatrixAt(i, mtx);
  });
  group.add(tMesh, lMesh);
}

function house(color: string, roof: string, w = 6, h = 4) {
  const g = new THREE.Group();
  const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, w * 0.8), m(color));
  b.position.y = h / 2;
  const r = new THREE.Mesh(new THREE.ConeGeometry(w * 0.8, h * 0.7, 4), m(roof));
  r.position.y = h + h * 0.35;
  r.rotation.y = Math.PI / 4;
  g.add(b, r);
  return g;
}

function dock(isl: Island, group: THREE.Group, color = "#8b5a2b") {
  const [dx, dz] = isl.dock;
  const ang = Math.atan2(dx, dz);
  const d = new THREE.Mesh(new THREE.BoxGeometry(4, 0.5, 26), m(color));
  d.position.set(isl.x + dx * 0.88, 0.9, isl.z + dz * 0.88);
  d.rotation.y = ang;
  group.add(d);
}

// ---------------- Decoração por tema ----------------
function decorate(isl: Island, g: THREE.Group) {
  switch (isl.theme) {
    case "amizade": {
      trees(isl, g, landPoints(isl, 45), "#8d6e4a", "#3fa34d", 1, true);
      [[-20, 20], [25, 10], [-30, -5], [10, -25], [30, -20]].forEach(([x, z], i) =>
        place(isl, g, house(["#e9c46a", "#f4a261", "#e76f51", "#ffffff"][i % 4], "#9b2226"), x, z));
      dock(isl, g);
      const b1 = makeBoat("barco", "#e76f51"); b1.position.set(isl.x + 14, 0, isl.z + 80); g.add(b1);
      const b2 = makeBoat("barco", "#2a9d8f"); b2.position.set(isl.x - 16, 0, isl.z + 78); b2.rotation.y = 1; g.add(b2);
      break;
    }
    case "ciencia": {
      const glow = m("#e0f7fa", { emissive: "#06b6d4", emissiveIntensity: 0.8 });
      [[-25, -10, 18, 10], [20, -20, 14, 16], [-5, 20, 22, 8]].forEach(([x, z, w, h]) => {
        const lab = new THREE.Group();
        const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, w * 0.7), m("#eceff1", { metalness: 0.4 }));
        b.position.y = h / 2;
        const strip = new THREE.Mesh(new THREE.BoxGeometry(w + 0.2, 0.5, w * 0.7 + 0.2), glow);
        strip.position.y = h * 0.7;
        lab.add(b, strip);
        place(isl, g, lab, x, z);
      });
      for (let i = 0; i < 5; i++) {
        const tank = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.5, 8, 12), new THREE.MeshStandardMaterial({ color: "#67e8f9", transparent: true, opacity: 0.45, emissive: "#0891b2", emissiveIntensity: 0.5 }));
        place(isl, g, tank, 40 - i * 8, -40 + i * 3, 4);
      }
      const dome = new THREE.Mesh(new THREE.SphereGeometry(12, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), m("#b0bec5", { metalness: 0.6, roughness: 0.3 }));
      place(isl, g, dome, -40, 30);
      const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.8, 60, 8), m("#90a4ae", { metalness: 0.7 }));
      pipe.rotation.z = Math.PI / 2;
      place(isl, g, pipe, 0, -5, 3);
      const robot = makeCharacter("#90a4ae", "#06b6d4");
      place(isl, g, robot, 12, 5);
      dock(isl, g, "#78909c");
      break;
    }
    case "abismos": {
      const rock = m("#3a3c46");
      landPoints(isl, 40, 8).forEach(([x, z], i) => {
        if (Math.hypot(x, z) < (isl.inner_radius ?? 0) + 15) return;
        const r = new THREE.Mesh(new THREE.DodecahedronGeometry(4 + (i % 5) * 2, 0), rock);
        place(isl, g, r, x, z, 1);
      });
      // Plataforma de descida na borda da cratera
      const [px, pz] = isl.npcs.descent;
      const plat = new THREE.Mesh(new THREE.BoxGeometry(14, 1, 14), m("#475569", { metalness: 0.5 }));
      plat.position.set(isl.x + px, islandHeight(isl, isl.x + px, isl.z + pz + 20) + 0.5, isl.z + pz + 6);
      g.add(plat);
      const crane = new THREE.Mesh(new THREE.BoxGeometry(1, 16, 1), m("#facc15"));
      crane.position.set(isl.x + px + 5, plat.position.y + 8, isl.z + pz + 6);
      g.add(crane);
      buildCrater(isl, g);
      break;
    }
    case "minas": {
      const crystalColors = ["#f0abfc", "#67e8f9", "#fde047", "#f472b6"];
      landPoints(isl, 50, 3).forEach(([x, z], i) => {
        const c = crystalColors[i % 4];
        const cr = new THREE.Mesh(new THREE.OctahedronGeometry(1.5 + (i % 4), 0), m(c, { emissive: c, emissiveIntensity: 0.7 }));
        cr.scale.y = 2;
        place(isl, g, cr, x, z, 2);
      });
      const entrance = new THREE.Mesh(new THREE.BoxGeometry(10, 9, 6), m("#111111"));
      place(isl, g, entrance, 0, 40, 3);
      const frame = new THREE.Mesh(new THREE.BoxGeometry(12, 1.5, 7), m("#8d6e4a"));
      place(isl, g, frame, 0, 40, 8);
      for (let i = 0; i < 10; i++) {
        const rail = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.3, 4), m("#57534e", { metalness: 0.8 }));
        place(isl, g, rail, -1.2, 46 + i * 4, 0.3);
        const rail2 = rail.clone();
        place(isl, g, rail2, 1.2, 46 + i * 4, 0.3);
      }
      const machine = new THREE.Mesh(new THREE.BoxGeometry(8, 6, 8), m("#b45309", { metalness: 0.5 }));
      place(isl, g, machine, 30, 50, 3);
      // Lago de Urânio: usa o habitat do servidor para desenhar a poça e os barris radioativos.
      const uranium = isl.habitats?.find((h) => h.id === "uranio");
      const lake = new THREE.Mesh(
        new THREE.CircleGeometry(uranium?.r ?? 8, 24),
        new THREE.MeshBasicMaterial({ color: uranium ? "#a3e635" : "#e879f9", transparent: true, opacity: 0.75 }),
      );
      lake.rotation.x = -Math.PI / 2;
      place(isl, g, lake, uranium?.x ?? -45, uranium?.z ?? 10, 0.4);
      if (uranium) {
        const glow = new THREE.PointLight("#bef264", 80, 70);
        glow.position.set(isl.x + uranium.x, islandHeight(isl, isl.x + uranium.x, isl.z + uranium.z) + 8, isl.z + uranium.z);
        g.add(glow);
        for (let i = 0; i < 6; i++) {
          const a = (i / 6) * Math.PI * 2;
          const barrel = new THREE.Mesh(
            new THREE.CylinderGeometry(1.2, 1.2, 2.4, 10),
            m("#3f6212", { emissive: "#a3e635", emissiveIntensity: 0.4 }),
          );
          place(isl, g, barrel, uranium.x + Math.cos(a) * (uranium.r + 3), uranium.z + Math.sin(a) * (uranium.r + 3), 1.2);
        }
      }
      dock(isl, g, "#57534e");
      break;
    }
    case "torre": {
      const towerMat = m("#f1f5f9", { metalness: 0.2 });
      const tower = new THREE.Mesh(new THREE.CylinderGeometry(7, 11, 380, 12), towerMat);
      place(isl, g, tower, 0, 0, 190);
      for (let i = 1; i <= 6; i++) {
        const ring = new THREE.Mesh(new THREE.CylinderGeometry(16, 16, 1.2, 16), m("#fbbf24", { emissive: "#f59e0b", emissiveIntensity: 0.3 }));
        place(isl, g, ring, 0, 0, i * 60);
        const bridge = new THREE.Mesh(new THREE.BoxGeometry(2, 0.6, 30), m("#e2e8f0"));
        bridge.rotation.y = i;
        place(isl, g, bridge, Math.sin(i) * 20, Math.cos(i) * 20, i * 60);
      }
      const obs = new THREE.Mesh(new THREE.SphereGeometry(12, 16, 10), m("#fecdd3", { emissive: "#e11d48", emissiveIntensity: 0.4 }));
      place(isl, g, obs, 0, 0, 392);
      const cloudMat = new THREE.MeshStandardMaterial({ color: "#ffffff", transparent: true, opacity: 0.85, flatShading: true });
      for (let i = 0; i < 14; i++) {
        const c = new THREE.Mesh(new THREE.IcosahedronGeometry(14 + (i % 3) * 6, 0), cloudMat);
        c.scale.y = 0.4;
        const a = i * 0.9;
        place(isl, g, c, Math.cos(a) * (50 + i * 4), Math.sin(a) * (50 + i * 4), 170 + (i % 4) * 25);
      }
      trees(isl, g, landPoints(isl, 12, 2, 0.8).filter(([x, z]) => Math.hypot(x, z) > 18), "#8d6e4a", "#86efac", 0.8);
      dock(isl, g, "#e2e8f0");
      break;
    }
    case "florestas": {
      const pts = landPoints(isl, 260, 1.5);
      trees(isl, g, pts.slice(0, 220), "#5d4037", "#2e7d32", 1.3);
      trees(isl, g, pts.slice(220), "#4e342e", "#1b5e20", 3.2); // árvores gigantescas
      // Cachoeira ao lado do lago
      const lake = isl.habitats?.find((h) => h.id === "lago");
      if (lake) {
        const fall = new THREE.Mesh(new THREE.PlaneGeometry(8, 22), new THREE.MeshBasicMaterial({ color: "#bae6fd", transparent: true, opacity: 0.75, side: THREE.DoubleSide }));
        fall.name = "waterfall";
        fall.position.set(isl.x + lake.x, 10, isl.z + lake.z + lake.r + 2);
        g.add(fall);
        const cliff = new THREE.Mesh(new THREE.BoxGeometry(24, 24, 8), m("#57534e"));
        cliff.position.set(isl.x + lake.x, 10, isl.z + lake.z + lake.r + 7);
        g.add(cliff);
      }
      [[-140, 30], [-130, 80]].forEach(([x, z]) => {
        const tent = new THREE.Mesh(new THREE.ConeGeometry(4, 5, 4), m("#a16207"));
        place(isl, g, tent, x, z, 2.5);
      });
      const bridge = new THREE.Mesh(new THREE.BoxGeometry(60, 0.6, 3), m("#8b5a2b"));
      bridge.position.set(isl.x, 1.4, isl.z);
      g.add(bridge);
      dock(isl, g);
      break;
    }
  }
}

/**
 * Cratera dos 7 Abismos: paredões cilíndricos que descem até o Abismo Final, com
 * decoração por camada (ossos gigantes, ruínas, cristais bioluminescentes).
 */
function buildCrater(isl: Island, g: THREE.Group) {
  const r = isl.inner_radius ?? 120;
  const depth = 2100 / CRATER_SCALE;
  const wallGeo = new THREE.CylinderGeometry(r + 2, r - 30, depth, 48, 30, true);
  const pos = wallGeo.attributes.position as THREE.BufferAttribute;
  const colors = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i++) {
    const t = (pos.getY(i) + depth / 2) / depth; // 1 topo, 0 fundo
    const ang = Math.atan2(pos.getZ(i), pos.getX(i));
    const jag = Math.sin(ang * 13 + pos.getY(i) * 0.05) * 4;
    const sc = (pos.getX(i) !== 0 || pos.getZ(i) !== 0) ? 1 + jag / r : 1;
    pos.setX(i, pos.getX(i) * sc);
    pos.setZ(i, pos.getZ(i) * sc);
    const c = new THREE.Color("#2a3346").lerp(new THREE.Color("#050507"), 1 - t);
    colors.set([c.r, c.g, c.b], i * 3);
  }
  wallGeo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  wallGeo.computeVertexNormals();
  const wall = new THREE.Mesh(wallGeo, new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.BackSide, flatShading: true, roughness: 1 }));
  wall.position.set(isl.x, -depth / 2 - 1, isl.z);
  g.add(wall);
  const bottom = new THREE.Mesh(new THREE.CircleGeometry(r, 32), new THREE.MeshBasicMaterial({ color: "#000000" }));
  bottom.rotation.x = -Math.PI / 2;
  bottom.position.set(isl.x, -depth - 1, isl.z);
  g.add(bottom);
  const yOf = (meters: number) => -meters / CRATER_SCALE;
  // Abismo dos Ossos (350–600 m): costelas colossais
  const bone = m("#e7e1d1");
  for (let i = 0; i < 8; i++) {
    const rib = new THREE.Mesh(new THREE.TorusGeometry(24, 1.6, 6, 16, Math.PI), bone);
    const a = (i / 8) * Math.PI * 2;
    rib.position.set(isl.x + Math.cos(a) * (r - 25), yOf(420 + (i % 3) * 50), isl.z + Math.sin(a) * (r - 25));
    rib.rotation.set(Math.PI / 2, 0, a);
    g.add(rib);
  }
  const skull = new THREE.Mesh(new THREE.DodecahedronGeometry(14, 0), bone);
  skull.position.set(isl.x - r + 30, yOf(520), isl.z);
  g.add(skull);
  // Abismo Esquecido (900–1250 m): ruínas submersas
  const ruin = m("#6b7280");
  for (let i = 0; i < 12; i++) {
    const col = new THREE.Mesh(new THREE.CylinderGeometry(2, 2.4, 20 + (i % 4) * 8, 8), ruin);
    const a = (i / 12) * Math.PI * 2;
    col.position.set(isl.x + Math.cos(a) * (r - 22), yOf(1000 + (i % 5) * 40), isl.z + Math.sin(a) * (r - 22));
    col.rotation.z = (i % 3) * 0.3;
    g.add(col);
  }
  // Criaturas e cristais bioluminescentes em todas as camadas
  const glowColors = ["#22d3ee", "#818cf8", "#f472b6", "#34d399"];
  for (let i = 0; i < 70; i++) {
    const c = glowColors[i % 4];
    const orb = new THREE.Mesh(new THREE.OctahedronGeometry(1 + (i % 3), 0), new THREE.MeshBasicMaterial({ color: c }));
    const a = i * 2.4;
    orb.position.set(isl.x + Math.cos(a) * (r - 12), yOf(60 + i * 29), isl.z + Math.sin(a) * (r - 12));
    g.add(orb);
  }
}

/** Constrói uma ilha completa e devolve seus pontos de interação. */
export function buildIsland(isl: Island, scene: THREE.Scene): Interactable[] {
  const g = new THREE.Group();
  g.name = `island-${isl.id}`;
  g.add(terrainMesh(isl));
  decorate(isl, g);
  const out: Interactable[] = [];
  const roles: Record<string, { kind: InteractKind; label: string; shirt: string; hat: string }> = {
    architect: { kind: "architect", label: isl.id === "abismos" ? "Arquiteto dos Abismos" : "Arquiteto", shirt: "#2563eb", hat: "#facc15" },
    vendor: { kind: "vendor", label: isl.id === "abismos" ? "Vendedor Abissal" : "Vendedor de Peixes", shirt: "#16a34a", hat: "#f8fafc" },
    shop: { kind: "shop", label: isl.id === "abismos" ? "Loja de Oxigênio" : "Loja de Equipamentos", shirt: "#dc2626", hat: "#1e293b" },
    radiation: { kind: "radiation", label: "Minerador Radioativo", shirt: "#84cc16", hat: "#111827" },
  };
  for (const [role, def] of Object.entries(roles)) {
    const rel = isl.npcs[role];
    if (!rel) continue;
    const npc = makeCharacter(def.shirt, def.hat);
    place(isl, g, npc, rel[0], rel[1], 0);
    npc.position.y = Math.max(npc.position.y, 0.8);
    npc.lookAt(isl.x, npc.position.y, isl.z + isl.radius * 3);
    const label = makeLabel(def.label, isl.accent);
    label.position.y = 5;
    npc.add(label);
    out.push({ kind: def.kind, islandId: isl.id, pos: npc.position.clone(), label: def.label, object: npc });
  }
  if (isl.npcs.descent) {
    const [px, pz] = isl.npcs.descent;
    const marker = new THREE.Mesh(new THREE.TorusGeometry(3, 0.4, 6, 20), new THREE.MeshBasicMaterial({ color: "#818cf8" }));
    marker.rotation.x = Math.PI / 2;
    const y = islandHeight(isl, isl.x + px, isl.z + pz + 20) + 1.5;
    marker.position.set(isl.x + px, y, isl.z + pz + 6);
    const label = makeLabel("Plataforma de Descida", "#a5b4fc");
    label.position.y = 4;
    marker.add(label);
    g.add(marker);
    out.push({ kind: "descent", islandId: isl.id, pos: marker.position.clone(), label: "Plataforma de Descida", object: marker });
  }
  // Pista do Leviatã: garrafa/cristal brilhante
  const [cx, cz] = isl.clue.pos;
  const clue = new THREE.Mesh(new THREE.OctahedronGeometry(0.9, 0), new THREE.MeshBasicMaterial({ color: "#fca5a5" }));
  clue.name = "clue";
  place(isl, g, clue, cx, cz, 1.6);
  const light = new THREE.PointLight("#f87171", 30, 18);
  clue.add(light);
  out.push({ kind: "clue", islandId: isl.id, pos: clue.position.clone(), label: "Pista misteriosa", object: clue });
  scene.add(g);
  return out;
}
