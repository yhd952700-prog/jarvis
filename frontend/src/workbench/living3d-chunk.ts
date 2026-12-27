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
// carries its purpose label. Mascots are true 3D models
// (mascot-3d-model.ts procedural soft-egg + accessory, posed by
// real state; authored GLB + AnimationMixer clips when the host
// supplies modelUrl). Hughes's original avatar artwork rides as
// a badge sprite, never redrawn. Lazy-loaded only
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
import {
  buildMascot3D, poseForState, specForMember,
  type Mascot3DHandle, type MascotPose,
  type MascotRegistryEntry,
} from "./mascot-3d-model";

export interface Living3DActor {
  id: string; name: string; state: string; avatarSrc: string;
  // Optional authored GLB (Blender/Blockbench + Mesh2Motion
  // clips); absent -> procedural mascot model. Optional registry
  // identity overrides for colour/accessory.
  modelUrl?: string;
  mascot?: MascotRegistryEntry;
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
  onHover?: (actor: Living3DActor | null) => void;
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
  // Low-spec degradation (Hughes): frame rate / pixel ratio /
  // shadows only — characters and states never degrade.
  const lowSpec = reduced
    || (navigator.hardwareConcurrency || 8) <= 4
    || document.body.classList.contains("perf-low");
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
  renderer.setPixelRatio(lowSpec ? 1 : Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = !lowSpec;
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
  sun.position.set(20, 30, 10); sun.castShadow = !lowSpec; scene.add(sun);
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
  const tok = (n: string) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  px.fillStyle = tok("--pure-white"); px.textAlign = "center"; px.textBaseline = "middle";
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
          .map(([x, y]) => new THREE.Vector3(x / 2, 0, -y / 2)).concat([to.clone()]);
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
  interface Agent {
    actor: Living3DActor; group: THREE.Group; model: Mascot3DHandle;
    badge: THREE.Sprite; label: THREE.Sprite;
    path: THREE.Vector3[]; zone: string; seq: number; eventId: string;
    pose: MascotPose; facing: number;
    mixer?: THREE.AnimationMixer;
    actions?: Map<string, THREE.AnimationAction>; clip?: string;
  }
  const STATE_LABEL: Record<string, string> = {
    working: "工作中", tool_running: "工具运行", thinking: "思考中",
    planning: "规划中", listening: "聆听", awaiting_approval: "等你批准",
    waiting_for_input: "等你输入", blocked: "阻塞", error: "出错",
    completed: "已完成", idle: "待命", paused: "已暂停", offline: "离线",
  };
  const makeLabel = (actor: Living3DActor) => {
    const c = document.createElement("canvas");
    c.width = 512; c.height = 128;
    const x = c.getContext("2d")!;
    x.fillStyle = "rgba(43,38,32,0.88)";
    x.beginPath(); x.roundRect(6, 18, 500, 92, 28); x.fill();
    x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue("--kind-approval-bg").trim(); x.textAlign = "center";
    x.font = "bold 44px system-ui, sans-serif";
    x.fillText(actor.name + " · "
      + (STATE_LABEL[actor.state] || actor.state), 256, 78, 470);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const label = new THREE.Sprite(new THREE.SpriteMaterial({
      map: tex, transparent: true, depthTest: false }));
    label.scale.set(2.6, 0.65, 1); label.position.y = 2.45;
    label.renderOrder = 12; label.visible = false;
    return label;
  };
  // Family registry (sole source): match by avatar src or name so
  // colour/accessory follow the member; new members auto-enter.
  const familyRegistry = (): MascotRegistryEntry[] => {
    const reg = (window as unknown as {
      __JARVIS_MASCOT_FAMILY__?: MascotRegistryEntry[];
    }).__JARVIS_MASCOT_FAMILY__;
    return Array.isArray(reg) ? reg : [];
  };
  const agents = new Map<string, Agent>();
  const texLoader = new THREE.TextureLoader();
  const slotPos = (zone: string, idx: number) => {
    const list = zoneSlots[zone] || zoneSlots.desk;
    const s = list[idx % list.length];
    return new THREE.Vector3(s.pos[0], 0, -s.pos[1]);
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
        const reg = familyRegistry();
        const entry = actor.mascot
          || reg.find((m) => m.src && m.src === actor.avatarSrc)
          || reg[i % Math.max(reg.length, 1)];
        const model = buildMascot3D(specForMember(entry, i), { lowSpec });
        const group = new THREE.Group();
        group.add(model.group);
        group.position.copy(slotPos(zone, i));
        group.traverse((o) => { o.userData.actorId = actor.id; });
        // Original avatar artwork as badge, unchanged.
        const tex = texLoader.load(actor.avatarSrc);
        tex.colorSpace = THREE.SRGBColorSpace;
        const badge = new THREE.Sprite(new THREE.SpriteMaterial({
          map: tex, transparent: true }));
        badge.scale.set(0.52, 0.52, 1);
        badge.position.set(0.62, 1.72, 0);
        badge.renderOrder = 10; badge.userData.actorId = actor.id;
        group.add(badge);
        const label = makeLabel(actor);
        label.userData.actorId = actor.id;
        group.add(label);
        root.add(group);
        a = { actor, group, model, badge, label, path: [], zone,
          seq: actor.sequence || 0, eventId: actor.eventId || "",
          pose: poseForState(actor.state, actor.collaborating),
          facing: 0 };
        agents.set(actor.id, a);
        if (actor.modelUrl) {
          // Authored GLB path: skeletal clips via AnimationMixer;
          // procedural model stays until/unless the GLB loads.
          const url = actor.modelUrl;
          loader.loadAsync(url).then((gltf) => {
            if (!agents.has(actor.id)) return;
            gltf.scene.traverse((o) => {
              o.userData.actorId = actor.id;
              const m = o as THREE.Mesh;
              if (m.isMesh) m.castShadow = !lowSpec;
            });
            a!.group.add(gltf.scene);
            a!.model.group.visible = false;
            if (gltf.animations.length) {
              a!.mixer = new THREE.AnimationMixer(gltf.scene);
              a!.actions = new Map(gltf.animations.map((clip) => [
                clip.name.toLowerCase(),
                a!.mixer!.clipAction(clip)]));
            }
            needsRender = true;
          }).catch(() => {
            opts.onStatus?.(actor.name
              + " 3D 模型文件载入失败，已用程序化吉祥物");
          });
        }
      }
      // Duplicate / out-of-order event guard (per employee seq).
      if (actor.eventId && actor.eventId === a.eventId && !first) return;
      if ((actor.sequence || 0) > 0 && (actor.sequence || 0) < a.seq) return;
      a.seq = Math.max(a.seq, actor.sequence || 0);
      if (actor.eventId) a.eventId = actor.eventId;
      const moved = a.zone !== zone;
      const stateChanged = a.actor.state !== actor.state
        || a.actor.collaborating !== actor.collaborating;
      a.actor = actor; a.zone = zone;
      a.pose = poseForState(actor.state, actor.collaborating);
      a.model.setPose(a.pose);
      if (stateChanged && !first) {
        // Refresh hover label text with the real new state.
        const fresh = makeLabel(actor);
        (a.label.material as THREE.SpriteMaterial).map?.dispose();
        a.label.material = fresh.material;
        needsRender = true;
      }
      if (moved && !first) {
        const dest = slotPos(zone, i);
        if (reduced) { a.group.position.copy(dest); a.path = []; }
        else a.path = findPath(a.group.position, dest);
        needsRender = true;
        opts.onStatus?.(actor.name + " " + actor.state + " → " + purpose);
      }
      a.model.setDimmed(actor.state === "offline"
        || actor.state === "paused");
      (a.badge.material as THREE.SpriteMaterial).opacity =
        actor.state === "offline" ? 0.45 : 1;
    });
    for (const [id, a] of agents) {
      if (!seen.has(id)) { root.remove(a.group); agents.delete(id); }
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
    for (const a of agents.values()) a.group.visible = floorMode !== "L2";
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
  const pickActor = (e: MouseEvent): Agent | null => {
    const r = renderer.domElement.getBoundingClientRect();
    mouse.set(((e.clientX - r.left) / r.width) * 2 - 1,
      -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(mouse, cam);
    // Recursive: model meshes, badge and label all carry actorId.
    const hit = ray.intersectObjects(
      [...agents.values()].map((a) => a.group), true)
      .find((h) => h.object.userData.actorId);
    return hit
      ? agents.get(hit.object.userData.actorId as string) || null
      : null;
  };
  const onClick = (e: MouseEvent) => {
    const a = pickActor(e);
    if (a) opts.onSelect?.(a.actor); // host opens the chat
  };
  renderer.domElement.addEventListener("click", onClick);
  // Hover: name + real state label, pointer cursor, host hook.
  let hovered: Agent | null = null;
  let hoverAt = 0;
  const onHoverMove = (e: MouseEvent) => {
    const now = performance.now();
    if (now - hoverAt < 60) return;
    hoverAt = now;
    const a = pickActor(e);
    if (a === hovered) return;
    if (hovered) hovered.label.visible = false;
    hovered = a;
    if (hovered) hovered.label.visible = true;
    renderer.domElement.style.cursor = hovered ? "pointer" : "";
    opts.onHover?.(hovered ? hovered.actor : null);
    needsRender = true;
  };
  renderer.domElement.addEventListener("pointermove", onHoverMove);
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
    const tSec = now / 1000;
    for (const a of agents.values()) {
      const wp = a.path[0];
      let walking = false;
      if (wp) {
        moving = true; walking = true;
        const d = wp.clone().sub(a.group.position);
        d.y = 0;
        if (d.lengthSq() > 0.0001) {
          // Face the real travel direction, eased.
          const target = Math.atan2(d.x, d.z);
          let diff = target - a.facing;
          while (diff > Math.PI) diff -= Math.PI * 2;
          while (diff < -Math.PI) diff += Math.PI * 2;
          a.facing += diff * Math.min(1, dt * 8);
          a.group.rotation.y = a.facing;
        }
        const step = 2.2 * dt; // constant walk speed m/s
        if (d.length() <= step) { a.group.position.copy(wp); a.path.shift(); }
        else a.group.position.add(d.normalize().multiplyScalar(step));
        if (!a.path.length) a.group.rotation.y = a.facing;
      }
      // Pose from real state; reduced motion freezes pose phase.
      a.model.animate(reduced ? 0 : tSec, walking && !reduced);
      if (a.mixer && a.actions) {
        const want = walking ? "walk" : a.pose;
        const action = [...a.actions.entries()]
          .find(([name]) => name.includes(want))?.[1]
          || a.actions.get("idle");
        if (action && a.clip !== want) {
          for (const other of a.actions.values()) other.stop();
          action.reset().play();
          a.clip = want;
        }
        a.mixer.update(reduced ? 0 : dt);
      }
    }
    ctl.update();
    // Mascots animate from real state while the office is open:
    // render capped (low-spec 12fps, normal 30fps); hidden tab
    // and context loss already return above. No fake progress.
    const frameMs = lowSpec ? 84 : 34;
    if (moving || needsRender || now - lastRender >= frameMs) {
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
      a.group.getWorldPosition(p); p.y += 1;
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
      renderer.domElement.removeEventListener("pointermove", onHoverMove);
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
