// Modelos 3D procedurais (low-poly) gerados por código: peixes, Leviatã, barcos,
// personagem, NPCs, rótulos flutuantes. Nada é carregado de arquivos externos.
import * as THREE from "three";

const mat = (color: string, opts: Partial<THREE.MeshStandardMaterialParameters> = {}) =>
  new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.7, ...opts });

/** Rótulo de texto que sempre olha para a câmera (sprite com canvas). */
export function makeLabel(text: string, color = "#ffffff", scale = 1): THREE.Sprite {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 96;
  const g = c.getContext("2d")!;
  g.fillStyle = "rgba(2,8,18,0.72)";
  g.beginPath();
  g.roundRect(8, 12, 496, 72, 18);
  g.fill();
  g.font = "bold 40px 'Outfit Variable', sans-serif";
  g.fillStyle = color;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(text, 256, 50);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthTest: false, transparent: true }));
  sp.scale.set(10 * scale, 1.9 * scale, 1);
  sp.renderOrder = 10;
  return sp;
}

/**
 * Peixe procedural. shape define proporções; colors = [corpo, detalhe].
 * mutationColor (opcional) adiciona brilho emissivo e partículas da mutação.
 */
export function makeFish(shape: string, colors: string[], mutationColor?: string | null): THREE.Group {
  const g = new THREE.Group();
  const [body, accent] = colors;
  const dims: Record<string, [number, number, number]> = {
    slim: [1.4, 0.45, 0.3], round: [1, 0.8, 0.5], long: [2.2, 0.45, 0.35], flat: [1.2, 0.35, 0.8],
    shark: [2, 0.6, 0.5], eel: [2.6, 0.25, 0.25], squid: [1, 0.6, 0.6], ray: [1, 0.2, 1.6],
    angler: [1.1, 0.8, 0.7], dragon: [2.4, 0.5, 0.45],
  };
  const [lx, ly, lz] = dims[shape] ?? dims.slim;
  const emissive = mutationColor ?? "#000000";
  const bodyMat = mat(body, { emissive, emissiveIntensity: mutationColor ? 0.35 : 0, metalness: mutationColor ? 0.4 : 0.1 });
  const accentMat = mat(accent, { emissive: mutationColor ?? accent, emissiveIntensity: mutationColor ? 0.6 : 0.15 });
  const torso = new THREE.Mesh(new THREE.SphereGeometry(0.5, 10, 8), bodyMat);
  torso.scale.set(lx, ly, lz);
  g.add(torso);
  if (shape !== "squid" && shape !== "ray") {
    const tail = new THREE.Mesh(new THREE.ConeGeometry(ly * 0.6, lx * 0.35, 4), accentMat);
    tail.rotation.z = Math.PI / 2;
    tail.position.x = -lx * 0.55;
    tail.scale.set(1, 1, 0.25);
    tail.name = "tail";
    g.add(tail);
    const fin = new THREE.Mesh(new THREE.ConeGeometry(ly * 0.3, ly * 0.7, 3), accentMat);
    fin.position.set(0, ly * 0.45, 0);
    fin.scale.set(1.6, 1, 0.3);
    g.add(fin);
  }
  if (shape === "squid") {
    for (let i = 0; i < 6; i++) {
      const t = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.02, 1.2, 4), accentMat);
      t.position.set(-0.8, Math.cos(i) * 0.2, Math.sin(i) * 0.2);
      t.rotation.z = Math.PI / 2 + Math.cos(i) * 0.2;
      g.add(t);
    }
  }
  if (shape === "ray") {
    const tail = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.01, 1.4, 4), accentMat);
    tail.rotation.z = Math.PI / 2;
    tail.position.x = -1;
    g.add(tail);
  }
  if (shape === "angler") {
    const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.1, 6, 6), new THREE.MeshBasicMaterial({ color: accent }));
    lamp.position.set(lx * 0.6, ly * 0.8, 0);
    g.add(lamp);
  }
  if (shape === "dragon" || shape === "shark") {
    const spikes = shape === "dragon" ? 5 : 1;
    for (let i = 0; i < spikes; i++) {
      const s = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.35, 3), accentMat);
      s.position.set(lx * 0.3 - i * 0.35, ly * 0.5, 0);
      g.add(s);
    }
  }
  const eyeMat = new THREE.MeshBasicMaterial({ color: mutationColor ? "#ffffff" : "#0b0b0b" });
  for (const side of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.07, 6, 6), eyeMat);
    eye.position.set(lx * 0.38, ly * 0.12, side * lz * 0.38);
    g.add(eye);
  }
  if (mutationColor) {
    // Partículas da mutação ao redor do peixe.
    const pts = new Float32Array(60 * 3);
    for (let i = 0; i < 60; i++) {
      pts[i * 3] = (Math.random() - 0.5) * lx * 1.6;
      pts[i * 3 + 1] = (Math.random() - 0.5) * 1.4;
      pts[i * 3 + 2] = (Math.random() - 0.5) * 1.4;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pts, 3));
    const p = new THREE.Points(geo, new THREE.PointsMaterial({ color: mutationColor, size: 0.08, transparent: true, opacity: 0.9 }));
    p.name = "mutationParticles";
    g.add(p);
  }
  return g;
}

/** Anima um peixe (cauda e flutuação). */
export function animateFish(g: THREE.Object3D, t: number) {
  const tail = g.getObjectByName("tail");
  if (tail) tail.rotation.y = Math.sin(t * 8) * 0.5;
  const p = g.getObjectByName("mutationParticles");
  if (p) p.rotation.x = t * 0.6;
}

/** O Leviatã: serpente colossal segmentada com olhos vermelhos brilhantes. */
export function makeLeviathan(): THREE.Group {
  const g = new THREE.Group();
  const skin = mat("#0c0a14", { emissive: "#2a0010", emissiveIntensity: 0.4, roughness: 0.4, metalness: 0.3 });
  const glow = new THREE.MeshBasicMaterial({ color: "#ff2a2a" });
  for (let i = 0; i < 46; i++) {
    const r = 9 * (1 - i / 60);
    const seg = new THREE.Mesh(new THREE.DodecahedronGeometry(r, 0), skin);
    seg.position.set(-i * 7, 0, 0);
    seg.name = `seg${i}`;
    g.add(seg);
    if (i % 3 === 0) {
      const spike = new THREE.Mesh(new THREE.ConeGeometry(r * 0.25, r * 1.2, 4), skin);
      spike.position.set(-i * 7, r * 0.9, 0);
      seg.attach(spike);
    }
    if (i % 4 === 1) {
      const light = new THREE.Mesh(new THREE.SphereGeometry(r * 0.15, 6, 6), new THREE.MeshBasicMaterial({ color: "#7c3aed" }));
      light.position.set(-i * 7, -r * 0.3, r * 0.85);
      seg.attach(light);
    }
  }
  const head = new THREE.Mesh(new THREE.ConeGeometry(10, 26, 6), skin);
  head.rotation.z = -Math.PI / 2;
  head.position.set(14, 0, 0);
  g.add(head);
  const jaw = new THREE.Mesh(new THREE.ConeGeometry(7, 22, 5), skin);
  jaw.rotation.z = -Math.PI / 2 - 0.35;
  jaw.position.set(12, -6, 0);
  jaw.name = "jaw";
  g.add(jaw);
  for (const side of [-1, 1]) {
    const eye = new THREE.Mesh(new THREE.SphereGeometry(1.8, 8, 8), glow);
    eye.position.set(10, 3.5, side * 5.5);
    g.add(eye);
  }
  const light = new THREE.PointLight("#ff2a2a", 600, 160, 1.5);
  light.position.set(18, 4, 0);
  g.add(light);
  return g;
}

/** Ondulação do corpo do Leviatã. */
export function animateLeviathan(g: THREE.Group, t: number) {
  for (let i = 0; i < 46; i++) {
    const s = g.getObjectByName(`seg${i}`);
    if (s) {
      s.position.y = Math.sin(t * 1.6 - i * 0.35) * 6;
      s.position.z = Math.cos(t * 1.1 - i * 0.25) * 8;
    }
  }
  const jaw = g.getObjectByName("jaw");
  if (jaw) jaw.rotation.z = -Math.PI / 2 - 0.25 - Math.abs(Math.sin(t * 2)) * 0.35;
}

/** Barco por tipo (barco, lancha, pesqueiro, exploração, submarino). */
export function makeBoat(kind: string, color: string): THREE.Group {
  const g = new THREE.Group();
  const hullMat = mat(color);
  const dark = mat("#3f2a14");
  const len = kind === "lancha" ? 9 : kind === "pesqueiro" ? 12 : kind === "exploracao" ? 14 : kind === "submarino" ? 11 : 7;
  if (kind === "submarino") {
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(1.8, len, 4, 10), hullMat);
    body.rotation.z = Math.PI / 2;
    body.position.y = 0.6;
    g.add(body);
    const tower = new THREE.Mesh(new THREE.BoxGeometry(2.5, 2, 1.6), hullMat);
    tower.position.set(0.5, 2.6, 0);
    g.add(tower);
    const glass = new THREE.Mesh(new THREE.SphereGeometry(1, 8, 8), mat("#7dd3fc", { emissive: "#0ea5e9", emissiveIntensity: 0.5 }));
    glass.position.set(len / 2 + 0.8, 0.8, 0);
    g.add(glass);
    return g;
  }
  const hull = new THREE.Mesh(new THREE.BoxGeometry(len, 1.4, len * 0.38), hullMat);
  hull.position.y = 0.4;
  g.add(hull);
  const bow = new THREE.Mesh(new THREE.ConeGeometry(len * 0.19, len * 0.3, 4), hullMat);
  bow.rotation.z = -Math.PI / 2;
  bow.rotation.x = Math.PI / 4;
  bow.position.set(len / 2 + len * 0.14, 0.4, 0);
  g.add(bow);
  const deck = new THREE.Mesh(new THREE.BoxGeometry(len * 0.95, 0.15, len * 0.34), dark);
  deck.position.y = 1.15;
  g.add(deck);
  if (kind !== "barco") {
    const cabin = new THREE.Mesh(new THREE.BoxGeometry(len * 0.3, 1.8, len * 0.28), mat("#e2e8f0"));
    cabin.position.set(-len * 0.1, 2, 0);
    g.add(cabin);
  }
  if (kind === "pesqueiro" || kind === "exploracao") {
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 6), dark);
    mast.position.set(len * 0.15, 4, 0);
    g.add(mast);
  }
  return g;
}

/** Personagem low-poly (jogador ou NPC). */
export function makeCharacter(shirt: string, hat = "#f59e0b"): THREE.Group {
  const g = new THREE.Group();
  const skin = mat("#e0b48a");
  const legs = new THREE.Mesh(new THREE.BoxGeometry(0.9, 1.2, 0.5), mat("#1e3a5f"));
  legs.position.y = 0.6;
  const body = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.3, 0.6), mat(shirt));
  body.position.y = 1.85;
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.75, 0.75), skin);
  head.position.y = 2.9;
  const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.75, 0.75, 0.08, 10), mat(hat));
  brim.position.y = 3.3;
  const top = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.45, 0.4, 10), mat(hat));
  top.position.y = 3.5;
  g.add(legs, body, head, brim, top);
  return g;
}

/** Vara de pesca (filha do personagem). A ponta é o objeto "tip". */
export function makeRod(color: string): THREE.Group {
  const g = new THREE.Group();
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.07, 4, 5), mat(color));
  rod.position.y = 2;
  g.add(rod);
  const tip = new THREE.Object3D();
  tip.name = "tip";
  tip.position.y = 4;
  g.add(tip);
  g.position.set(0.5, 1.8, 0.4);
  g.rotation.z = -0.9;
  return g;
}
