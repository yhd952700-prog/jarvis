// 3D Living Workspace secondary view (Hughes approved interior
// direction 2026-12-21). Mature OSS only: Three.js 0.188.0 (MIT)
// + official addons OrbitControls/GLTFLoader/RoomEnvironment/Sky;
// scene core ported from rogue-dev-studio/virtual-3d-agents-office
// (MIT, upstream kantor-rpg MIT, PolyHaven CC0) two-floor shell +
// furniture GLB + world.json layout, assets in assets/living3d/.
// Office = Space: actors are the current Space members from the
// host snapshot (real backend state via avatar SSE -> lsApplyState
// -> companySnapshot); this chunk never invents state, movement
// happens only when a real state change maps to another zone and
// carries its purpose label. Mascots are the host 14定版 avatar
// srcs (2.5D billboards, originals unchanged). Lazy-loaded only
// when the user opens the 3D view; closing disposes everything
// and returns to the 2D Living stage (never a runtime dependency).
// Colyseus evaluated and NOT adopted: single-user local workbench
// already has one event authority (avatar SSE + live-updates);
// a Colyseus room server would be a second sync authority.
// Trigger to revisit: multi-user shared presence.
// v4 shell absorption (Hughes upload jarvis-living-office-v4.html,
// md5 2e3f3374cae31a72d896916baee06d2d): only its outer shell ideas
// were adapted here/host -- employee panel, floor/cutaway/night/
// reset controls, FPS + honest status, loading + WebGL fallback
// wording. NOT absorbed: its local preview employees, the
// simulated meeting demo (production never fabricates events),
// and its no-backend state; real snapshot/SSE/A*/isolation above
// remain the single authority. Mascots/world layout unchanged.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { Sky } from "three/addons/objects/Sky.js";

export interface Living3DActor {
  id: string; name: string; state: string; avatarSrc: string;
  bubble?: string; collaborating?: boolean;
  // Real backend event envelope (host avatar SSE single authority):
  // dedupe/out-of-order guard below; never fabricated here.
  companyId?: string; spaceId?: string; taskId?: string;
  runId?: string; eventId?: string; sequence?: number;
  updatedAt?: string;
}
export interface Living3DOfficeLayout {
  theme_color?: string; scale?: number; cutaway?: boolean;
  style?: string; zones?: Record<string, boolean>;
}
export interface Living3DSnapshot {
  spaceId: string; spaceName: string; live: boolean;
  themeColor: string; actors: Living3DActor[];
  // Per-company Office record (backend company_offices): shared
  // engine/assets, independent layout/state per company.
  officeId?: string; officeLayout?: Living3DOfficeLayout;
}
export interface Living3DStats {
  fps: number; drawCalls: number; placed: number;
  floors: number; rooms: number; fixtures: number; slots: number;
  actors: number; floor: Living3DFloor; cutaway: boolean; night: boolean;
}
export type Living3DFloor = "all" | "L1" | "L2";
export interface Living3DOptions {
  container: HTMLElement;
  assetBase: string; // e.g. "assets/living3d/"
  snapshot: Living3DSnapshot;
  onSelect?: (actor: Living3DActor) => void;
  onStatus?: (text: string) => void;
  onProgress?: (pct: number, text: string) => void;
  onStats?: (stats: Living3DStats) => void;
}
export interface Living3DHandle {
  update(snap: Living3DSnapshot): void;
  toggleCutaway(): boolean;
  setFloor(floor: Living3DFloor): void;
  setNight(night: boolean): boolean;
  resetView(): void;
  focusActor(id: string): boolean;
  stats(): Living3DStats;
  dispose(): void;
}

// Real state -> zone (purpose). No state change, no movement.
const ZONE: Record<string, { slot: string; purpose: string }> = {
  working: { slot: "desk", purpose: "工位工作" },
  tool_running: { slot: "desk", purpose: "工具运行" },
  thinking: { slot: "read", purpose: "思考规划" },
  planning: { slot: "read", purpose: "思考规划" },
  listening: { slot: "chat", purpose: "聆听" },
  awaiting_approval: { slot: "meet", purpose: "等你批准" },
  waiting_for_input: { slot: "meet", purpose: "等你输入" },
  blocked: { slot: "meet", purpose: "阻塞待处理" },
  error: { slot: "meet", purpose: "出错待处理" },
  completed: { slot: "gallery", purpose: "成果区" },
  idle: { slot: "rest", purpose: "休息待命" },
  paused: { slot: "rest", purpose: "已暂停" },
  offline: { slot: "rest", purpose: "离线" },
};

interface Slot { pos: [number, number]; activity: string; room: string; floor: string }
interface Fixture { type: string; pos: [number, number]; rot?: number; floor: string }

// Single-file form embeds the living3d assets as blob URLs in
// window.__JARVIS_LIVING3D_ASSETS__ (build-standalone.py); the
// served form has no registry and keeps assetBase paths. One
// resolver, no second asset authority.
function livingAsset(assetBase: string, rel: string): string {
  const reg = (window as unknown as {
    __JARVIS_LIVING3D_ASSETS__?: Record<string, string>;
  }).__JARVIS_LIVING3D_ASSETS__;
  return (reg && reg[rel]) || assetBase + rel;
}

export async function mountLiving3D(opts: Living3DOptions): Promise<Living3DHandle> {
  const { container, assetBase } = opts;
  const asset = (rel: string) => livingAsset(assetBase, rel);
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    || document.body.classList.contains("reduce-motion");
  // WebGL unavailable -> honest failure, host keeps 2D Living.
  const probe = document.createElement("canvas");
  if (!(probe.getContext("webgl2") || probe.getContext("webgl"))) {
    throw new Error("当前环境无法启动 3D 渲染（WebGL 不可用）。请使用最新版 Chrome 或 Edge 并启用硬件加速；已保留 2D 视图，场景与角色素材未受影响，可以重新打开。");
  }
  opts.onProgress?.(8, "正在初始化 3D 场景…");
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  let contextLost = false;
  renderer.domElement.addEventListener("webglcontextlost", (e) => {
    e.preventDefault(); contextLost = true;
    opts.onStatus?.("3D 图形上下文丢失，已暂停渲染，可关闭回 2D");
  });
  renderer.domElement.addEventListener("webglcontextrestored", () => {
    contextLost = false; needsRender = true;
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.8;
  container.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  // Per-space fresh office: whole scene lives in one root group so
  // office size scales by headcount and dispose drops everything;
  // switching Space remounts a brand-new office (isolation).
  const root = new THREE.Group(); scene.add(root);
  const headcount = opts.snapshot.actors.length;
  const layoutScale = opts.snapshot.officeLayout?.scale;
  const officeScale = layoutScale && layoutScale >= 0.7 && layoutScale <= 1.4
    ? layoutScale : (headcount <= 4 ? 0.85 : headcount <= 10 ? 1 : 1.2);
  root.scale.setScalar(officeScale);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const sky = new Sky(); sky.scale.setScalar(400);
  (sky.material as THREE.ShaderMaterial).uniforms.sunPosition.value.set(40, 60, 30);
  scene.add(sky);
  const portrait = container.clientWidth < container.clientHeight;
  const cam = new THREE.PerspectiveCamera(portrait ? 68 : 50, 1, 0.1, 500);
  cam.position.set(16, portrait ? 52 : 30, portrait ? 34 : 17);
  const ctl = new OrbitControls(cam, renderer.domElement);
  ctl.target.set(16, 0, -12); ctl.maxPolarAngle = 1.45;
  ctl.minDistance = 6; ctl.maxDistance = 110; ctl.enableDamping = !reduced;
  const sun = new THREE.DirectionalLight(0xffffff, 2);
  sun.position.set(20, 30, 10); sun.castShadow = true; scene.add(sun);
  const hemi = new THREE.HemisphereLight(0xffffff, 0x8a7a5f, 0.5);
  scene.add(hemi);
  let needsRender = true;
  const resize = () => { needsRender = true;
    const w = container.clientWidth || 1, h = container.clientHeight || 1;
    renderer.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix();
  };
  resize();
  const ro = new ResizeObserver(resize); ro.observe(container);

  const loader = new GLTFLoader();
  opts.onProgress?.(20, "正在载入办公室布局…");
  const world = await (await fetch(asset("world/world.json"))).json();
  // v4 shell controls, adapted: floor (all/L1/L2) x cutaway are
  // independent view switches over the SAME world (36 rooms / 201
  // fixtures / 118 slots / 2 floors unchanged). Default stays the
  // Hughes-approved L1 interior cutaway.
  const HIDE_KINDS = ["roof", "fascia", "lintel", "opening", "window", "window_frame", "door_leaf"];
  const buildingRoots: Record<string, THREE.Object3D> = {};
  const buildingParts: { o: THREE.Object3D; kind: string; scaleY: number }[] = [];
  let cut = true;
  let floorMode: Living3DFloor = "L1";
  let night = false;
  for (const f of ["building-L1", "building-L2"]) {
    const g = await loader.loadAsync(asset("building/" + f + ".glb"));
    buildingRoots[f.slice(-2)] = g.scene;
    root.add(g.scene);
    g.scene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const k = (o.userData.kantor_kind as string) || "";
      if (HIDE_KINDS.includes(k) || k === "wall") {
        buildingParts.push({ o, kind: k, scaleY: o.scale.y });
      }
    });
  }
  opts.onProgress?.(45, "正在载入家具…");
  const cache = new Map<string, THREE.Object3D | null>();
  const floorFurniture: Record<string, THREE.Object3D[]> = { L1: [], L2: [] };
  let placed = 0;
  // Parallel furniture-type loads (mobile first-open latency).
  const types = [...new Set((world.fixtures as Fixture[]).map((f) => f.type))];
  await Promise.all(types.map(async (t) => {
    try { cache.set(t, (await loader.loadAsync(asset("furniture/" + t + ".glb"))).scene); }
    catch { cache.set(t, null); }
  }));
  for (const fx of world.fixtures as Fixture[]) {
    const tpl = cache.get(fx.type); if (!tpl) continue;
    const o = tpl.clone(true);
    o.position.set(fx.pos[0], fx.floor === "L2" ? 4 : 0, -fx.pos[1]);
    o.rotation.y = THREE.MathUtils.degToRad(fx.rot || 0);
    (floorFurniture[fx.floor] || floorFurniture.L1).push(o);
    root.add(o); placed++;
  }
  opts.onProgress?.(80, "正在布置员工工位…");
  // Space theme colour + nameplate (名字牌) at the office front.
  const themeColor = opts.snapshot.officeLayout?.theme_color || opts.snapshot.themeColor || "#4f7cff";
  const theme = new THREE.Color(themeColor);
  hemi.color.copy(theme).lerp(new THREE.Color(0xffffff), 0.75);
  const plate = document.createElement("canvas"); plate.width = 1024; plate.height = 192;
  const px = plate.getContext("2d")!;
  px.fillStyle = themeColor;
  px.beginPath(); px.roundRect(6, 6, 1012, 180, 36); px.fill();
  px.fillStyle = "#ffffff"; px.textAlign = "center"; px.textBaseline = "middle";
  px.font = "bold 84px system-ui, sans-serif";
  px.fillText(opts.snapshot.spaceName, 512, 100, 960);
  const plateTex = new THREE.CanvasTexture(plate);
  plateTex.colorSpace = THREE.SRGBColorSpace;
  const plateSprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: plateTex, transparent: true }));
  plateSprite.scale.set(9, 1.69, 1); plateSprite.position.set(16, 5.2, 1.5);
  plateSprite.renderOrder = 11; root.add(plateSprite);
  const slots = (world.activitySlots as Slot[]).filter((s) => s.floor === "L1");
  const bySlot = (kind: string) => {
    if (kind === "meet") return slots.filter((s) => s.room === "L1-MEET");
    if (kind === "gallery") return slots.filter((s) => s.room === "L1-GALLERY");
    return slots.filter((s) => s.activity === kind);
  };
  const zoneSlots: Record<string, Slot[]> = {};
  for (const k of ["desk", "read", "chat", "meet", "gallery", "rest"]) {
    zoneSlots[k] = bySlot(k).length ? bySlot(k) : bySlot("desk");
  }

  // Grid A* around real furniture footprints (no walking through
  // desks/walls): fixtures block cells, target slot cell exempt.
  const blocked = new Set<string>();
  for (const fx of world.fixtures as Fixture[]) {
    if (fx.floor !== "L1") continue;
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++)
      blocked.add(Math.round(fx.pos[0] * 2) + dx + "," + (Math.round(fx.pos[1] * 2) + dy));
  }
  const findPath = (from: THREE.Vector3, to: THREE.Vector3): THREE.Vector3[] => {
    const key = (x: number, y: number) => x + "," + y;
    const start: [number, number] = [Math.round(from.x * 2), Math.round(-from.z * 2)];
    const goal: [number, number] = [Math.round(to.x * 2), Math.round(-to.z * 2)];
    const open = new Map<string, { p: [number, number]; g: number; f: number; parent: string | null }>();
    const seen = new Map<string, string | null>();
    open.set(key(...start), { p: start, g: 0, f: 0, parent: null });
    let guard = 0;
    while (open.size && guard++ < 20000) {
      let bestK = "", best: any = null;
      for (const [k, v] of open) if (!best || v.f < best.f) { best = v; bestK = k; }
      open.delete(bestK); seen.set(bestK, best.parent);
      if (best.p[0] === goal[0] && best.p[1] === goal[1]) {
        const cells: [number, number][] = []; let k: string | null = bestK;
        while (k) { const [x, y] = k.split(",").map(Number); cells.push([x, y]); k = seen.get(k) ?? null; }
        return cells.reverse().filter((_, i) => i % 2 === 0 || i === cells.length - 1)
          .map(([x, y]) => new THREE.Vector3(x / 2, 1.25, -y / 2)).concat([to.clone()]);
      }
      for (const [dx, dy] of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]) {
        const nx = best.p[0] + dx, ny = best.p[1] + dy, nk = key(nx, ny);
        if (seen.has(nk)) continue;
        if (blocked.has(nk) && nk !== key(...goal)) continue;
        const g = best.g + Math.hypot(dx, dy);
        const ex = open.get(nk);
        if (!ex || g < ex.g) open.set(nk, { p: [nx, ny], g, f: g + Math.hypot(goal[0]-nx, goal[1]-ny), parent: bestK });
      }
    }
    return [to.clone()]; // unreachable slot: direct, never stuck
  };
  interface Agent { actor: Living3DActor; sprite: THREE.Sprite; path: THREE.Vector3[]; zone: string; seq: number; eventId: string }
  const agents = new Map<string, Agent>();
  const texLoader = new THREE.TextureLoader();
  const slotPos = (zone: string, idx: number) => {
    const list = zoneSlots[zone] || zoneSlots.desk;
    const s = list[idx % list.length];
    return new THREE.Vector3(s.pos[0], 1.25, -s.pos[1]);
  };
  const applySnapshot = (snap: Living3DSnapshot, first: boolean) => {
    const seen = new Set<string>();
    snap.actors.filter((a) => !a.spaceId || a.spaceId === snap.spaceId)
      .forEach((actor, i) => {
      seen.add(actor.id);
      const zone = actor.collaborating ? "meet" : (ZONE[actor.state]?.slot || "rest");
      const purpose = actor.collaborating ? "协作中" : (ZONE[actor.state]?.purpose || actor.state);
      let a = agents.get(actor.id);
      if (!a) {
        const tex = texLoader.load(actor.avatarSrc);
        tex.colorSpace = THREE.SRGBColorSpace;
        const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true }));
        sprite.scale.set(1.5, 1.5, 1); sprite.renderOrder = 10;
        sprite.position.copy(slotPos(zone, i));
        sprite.userData.actorId = actor.id;
        root.add(sprite);
        a = { actor, sprite, path: [], zone, seq: actor.sequence || 0, eventId: actor.eventId || "" };
        agents.set(actor.id, a);
      }
      // Duplicate / out-of-order event guard (per employee seq).
      if (actor.eventId && actor.eventId === a.eventId && !first) return;
      if ((actor.sequence || 0) > 0 && (actor.sequence || 0) < a.seq) return;
      a.seq = Math.max(a.seq, actor.sequence || 0);
      if (actor.eventId) a.eventId = actor.eventId;
      const moved = a.zone !== zone;
      a.actor = actor; a.zone = zone;
      if (moved && !first) {
        const dest = slotPos(zone, i);
        if (reduced) { a.sprite.position.copy(dest); a.path = []; }
        else a.path = findPath(a.sprite.position, dest);
        needsRender = true;
        opts.onStatus?.(actor.name + " " + actor.state + " → " + purpose);
      }
      (a.sprite.material as THREE.SpriteMaterial).opacity =
        actor.state === "offline" ? 0.45 : 1;
    });
    for (const [id, a] of agents) {
      if (!seen.has(id)) { root.remove(a.sprite); agents.delete(id); }
    }
    opts.onStatus?.((snap.live ? "后端真实事件" : "演示状态（本机）")
      + " · " + snap.spaceName + " · 员工 " + snap.actors.length
      + " · 家具 " + placed + " 件");
  };
  applySnapshot(opts.snapshot, true);

  const applyView = () => {
    for (const f of ["L1", "L2"]) {
      const show = floorMode === "all" || floorMode === f;
      if (buildingRoots[f]) buildingRoots[f].visible = show;
      for (const o of floorFurniture[f]) o.visible = show;
    }
    for (const part of buildingParts) {
      part.o.visible = !(cut && HIDE_KINDS.includes(part.kind));
      part.o.scale.y = part.scaleY * (cut && part.kind === "wall" ? 0.3 : 1);
    }
    // Actors live on L1 zones (real state zones); an L2-only view
    // honestly hides them instead of inventing upstairs employees.
    for (const a of agents.values()) a.sprite.visible = floorMode !== "L2";
    needsRender = true;
  };
  const frameCamera = () => {
    if (floorMode === "L2") {
      cam.position.set(16, portrait ? 52 : 34, portrait ? 34 : 20);
      ctl.target.set(16, 4, -12);
    } else if (floorMode === "all" && !cut) {
      cam.position.set(16, 26, 34); ctl.target.set(16, 2, -12);
    } else {
      cam.position.set(16, portrait ? 52 : 30, portrait ? 34 : 17);
      ctl.target.set(16, 0, -12);
    }
    ctl.update(); needsRender = true;
  };
  applyView();
  opts.onProgress?.(100, "场景已载入");

  const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
  const onClick = (e: MouseEvent) => {
    const r = renderer.domElement.getBoundingClientRect();
    mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(mouse, cam);
    const hit = ray.intersectObjects([...agents.values()].map((a) => a.sprite))[0];
    if (hit) {
      const a = agents.get(hit.object.userData.actorId as string);
      if (a) opts.onSelect?.(a.actor);
    }
  };
  renderer.domElement.addEventListener("click", onClick);
  let disposed = false;
  ctl.addEventListener("change", () => { needsRender = true; });
  let lastRender = 0, lastT = performance.now();
  let fpsFrames = 0, fpsSince = performance.now(), fpsNow = 0;
  const currentStats = (): Living3DStats => ({
    fps: fpsNow, drawCalls: renderer.info.render.calls, placed,
    floors: (world.floors || []).length || 2,
    rooms: (world.rooms || []).length,
    fixtures: (world.fixtures || []).length,
    slots: (world.activitySlots || []).length,
    actors: agents.size, floor: floorMode, cutaway: cut, night,
  });
  renderer.setAnimationLoop(() => {
    if (disposed || contextLost || document.hidden) return;
    const now = performance.now();
    const dt = Math.min(0.05, (now - lastT) / 1000); lastT = now;
    let moving = false;
    for (const a of agents.values()) {
      const wp = a.path[0];
      if (wp) {
        moving = true;
        const d = wp.clone().sub(a.sprite.position);
        const step = 2.2 * dt; // constant walk speed m/s
        if (d.length() <= step) { a.sprite.position.copy(wp); a.path.shift(); }
        else a.sprite.position.add(d.normalize().multiplyScalar(step));
      }
    }
    ctl.update();
    // Idle: no movement/interaction -> render at 1fps heartbeat
    // only (GPU/memory saving); active -> full rate.
    if (moving || needsRender || now - lastRender > 1000) {
      renderer.render(scene, cam); lastRender = now; needsRender = false;
      fpsFrames++;
    }
    if (now - fpsSince >= 1000) {
      // Honest FPS: idle heartbeat renders ~1fps by design.
      fpsNow = Math.round(fpsFrames * 1000 / (now - fpsSince));
      fpsFrames = 0; fpsSince = now;
      opts.onStats?.(currentStats());
    }
  });
  return {
    update: (snap) => { applySnapshot(snap, false); applyView(); },
    toggleCutaway: () => {
      cut = !cut; applyView(); frameCamera(); return cut;
    },
    setFloor: (floor) => { floorMode = floor; applyView(); frameCamera(); },
    setNight: (on) => {
      night = on;
      sun.intensity = night ? 0.42 : 2;
      hemi.intensity = night ? 0.22 : 0.5;
      renderer.toneMappingExposure = night ? 0.55 : 0.8;
      (sky.material as THREE.ShaderMaterial).uniforms.sunPosition.value
        .set(40, night ? -8 : 60, 30);
      needsRender = true;
      opts.onStats?.(currentStats());
      return night;
    },
    resetView: () => frameCamera(),
    focusActor: (id) => {
      const a = agents.get(id); if (!a) return false;
      if (floorMode === "L2") { floorMode = "L1"; applyView(); }
      const p = new THREE.Vector3();
      a.sprite.getWorldPosition(p);
      ctl.target.copy(p);
      cam.position.set(p.x + 7, p.y + 5.5, p.z + 8.5);
      ctl.update(); needsRender = true;
      return true;
    },
    stats: currentStats,
    dispose: () => {
      disposed = true;
      renderer.setAnimationLoop(null);
      ro.disconnect();
      renderer.domElement.removeEventListener("click", onClick);
      ctl.dispose();
      scene.traverse((o) => {
        if (o instanceof THREE.Mesh) o.geometry.dispose();
        const m = (o as THREE.Mesh | THREE.Sprite).material as
          | THREE.Material
          | THREE.Material[]
          | undefined;
        for (const mat of Array.isArray(m) ? m : m ? [m] : []) {
          if (mat instanceof THREE.SpriteMaterial) mat.map?.dispose();
          mat.dispose();
        }
      });
      pmrem.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      renderer.domElement.remove();
    },
  };
}
