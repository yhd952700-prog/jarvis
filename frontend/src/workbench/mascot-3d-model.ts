// Procedural 3D mascot model (Hughes 2026-12-27: true 3D
// modelling + motion, mature OSS first). Rendering/animation
// engine is Three.js (MIT, already the office authority); this
// module only builds a soft-egg character from Three geometry
// primitives and poses it from the REAL employee state. It is
// not a second engine and never invents state: pose is a pure
// function of the host snapshot state, walking only while the
// host path actually moves the actor.
//
// Family registry stays the sole source (mascot-family.ts):
// specForMember derives colour/accessory/motion from the
// registry entry with decent defaults, so a newly added member
// appears in 3D automatically. Member count is never hardcoded.
// Hughes's original avatar artwork is never redrawn here; the
// host keeps it as a badge sprite above the model.
//
// Authored-asset path (see docs/MASCOT-3D-OSS-20261227.md):
// when the host supplies a GLB modelUrl (modelled in Blender /
// Blockbench, rigged + clips exported via Mesh2Motion), the
// chunk plays its skeletal clips with Three.js AnimationMixer
// and this procedural model is the fallback.
import * as THREE from "three";

export type MascotAccessory =
  | "scarf" | "headphones" | "bow" | "star" | "sprout" | "beret"
  | "watch" | "explorer" | "earmuffs" | "sunhat" | "pearl"
  | "tool" | "space" | "chef" | "none";

export interface Mascot3DSpec {
  name: string;
  color: string;
  accessory: MascotAccessory;
  motion: "bob" | "sway" | "jump";
}

export interface MascotRegistryEntry {
  name?: string;
  src?: string;
  color?: string;
  motion?: string;
  accessory?: string;
}

// Warm family palette (same family as boot-v5); cycled by index
// for members without a registry colour. Length is data, the
// family size is whatever the registry says it is.
const PALETTE = ["#e8b4b8", "#a8c3a0", "#9db8d2", "#e6c98a",
  "#c3aed6", "#f2a65a", "#8ecae6", "#b5d99c", "#ffb4a2",
  "#a2d2ff", "#ffc8dd", "#cdb4db", "#90e0a8", "#ffd6a5"];

const ACCESSORY_CYCLE: MascotAccessory[] = [
  "scarf", "headphones", "bow", "star", "sprout", "beret",
  "watch", "explorer", "earmuffs", "sunhat", "pearl", "tool",
  "space", "chef",
];

// Name keyword -> accessory, so existing family members keep
// their silhouette without a registry schema change.
const NAME_ACCESSORY: Array<[string, MascotAccessory]> = [
  ["围巾", "scarf"], ["耳机", "headphones"], ["蝴蝶结", "bow"],
  ["星徽", "star"], ["新芽", "sprout"], ["贝雷", "beret"],
  ["怀表", "watch"], ["探险", "explorer"], ["耳罩", "earmuffs"],
  ["遮阳", "sunhat"], ["珍珠", "pearl"], ["工匠", "tool"],
  ["星际", "space"], ["厨师", "chef"],
];

export function specForMember(
  entry: MascotRegistryEntry | undefined, index: number,
): Mascot3DSpec {
  const name = entry?.name || "";
  const named = NAME_ACCESSORY.find(([k]) => name.includes(k));
  const declared = ACCESSORY_CYCLE.includes(
    entry?.accessory as MascotAccessory)
    ? (entry!.accessory as MascotAccessory) : undefined;
  return {
    name,
    color: entry?.color || PALETTE[index % PALETTE.length],
    accessory: declared || named?.[1]
      || ACCESSORY_CYCLE[index % ACCESSORY_CYCLE.length],
    motion: entry?.motion === "sway" || entry?.motion === "jump"
      ? entry.motion : "bob",
  };
}

export type MascotPose =
  | "sit-work" | "raise-hand" | "celebrate" | "think" | "idle"
  | "offline" | "walk" | "gather" | "alert" | "listen";

// Real state -> pose. Pure: same state, same pose; no timers
// fabricate working/thinking (Hughes: no fake animation).
export function poseForState(state: string,
  collaborating?: boolean): MascotPose {
  if (collaborating) return "gather";
  switch (state) {
    case "working": case "tool_running": return "sit-work";
    case "awaiting_approval": case "waiting_for_input":
      return "raise-hand";
    case "completed": return "celebrate";
    case "thinking": case "planning": return "think";
    case "listening": return "listen";
    case "blocked": case "error": return "alert";
    case "offline": case "paused": return "offline";
    default: return "idle";
  }
}

export interface Mascot3DHandle {
  group: THREE.Group;
  setPose(pose: MascotPose): void;
  // t: seconds (monotonic), walking: host path is moving it.
  animate(t: number, walking: boolean): void;
  setDimmed(dimmed: boolean): void;
}

function mat(color: string, rough = 0.85): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({
    color: new THREE.Color(color), roughness: rough,
    metalness: 0.02,
  });
}

function mesh(geo: THREE.BufferGeometry,
  material: THREE.Material, x = 0, y = 0, z = 0): THREE.Mesh {
  const m = new THREE.Mesh(geo, material);
  m.position.set(x, y, z);
  m.castShadow = true;
  return m;
}

function buildAccessory(kind: MascotAccessory, accent: string,
  seg: number): THREE.Group {
  const g = new THREE.Group();
  const a = mat(accent, 0.7);
  const dark = mat("#4a4038", 0.8);
  const gold = mat("#e6c98a", 0.35);
  switch (kind) {
    case "scarf": {
      const ring = mesh(new THREE.TorusGeometry(0.34, 0.11, seg, seg * 2), a, 0, 0.62, 0);
      ring.rotation.x = Math.PI / 2.15; g.add(ring);
      g.add(mesh(new THREE.BoxGeometry(0.18, 0.42, 0.06), a, 0.24, 0.34, 0.34));
      break;
    }
    case "headphones": case "earmuffs": {
      const band = mesh(new THREE.TorusGeometry(0.46, 0.05, seg, seg * 2,
        Math.PI), dark, 0, 0.98, 0);
      g.add(band);
      for (const s of [-1, 1]) {
        const cup = mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.12, seg),
          kind === "earmuffs" ? a : dark, s * 0.46, 0.98, 0);
        cup.rotation.z = Math.PI / 2; g.add(cup);
      }
      break;
    }
    case "bow": {
      for (const s of [-1, 1]) {
        const wing = mesh(new THREE.ConeGeometry(0.16, 0.34, seg), a,
          s * 0.18, 1.52, 0.1);
        wing.rotation.z = s * Math.PI / 2.4; g.add(wing);
      }
      g.add(mesh(new THREE.SphereGeometry(0.09, seg, seg), gold, 0, 1.52, 0.12));
      break;
    }
    case "star": {
      const star = mesh(new THREE.OctahedronGeometry(0.17), gold, 0.3, 0.78, 0.42);
      star.scale.z = 0.45; g.add(star);
      break;
    }
    case "sprout": {
      g.add(mesh(new THREE.CylinderGeometry(0.025, 0.035, 0.24, seg),
        mat("#6a994e"), 0, 1.56, 0));
      for (const s of [-1, 1]) {
        const leaf = mesh(new THREE.SphereGeometry(0.13, seg, seg),
          mat("#90e0a8"), s * 0.13, 1.68, 0);
        leaf.scale.set(1.4, 0.45, 0.7); leaf.rotation.z = s * 0.6; g.add(leaf);
      }
      break;
    }
    case "beret": {
      const top = mesh(new THREE.CylinderGeometry(0.42, 0.46, 0.13, seg), a,
        0.08, 1.5, 0);
      top.rotation.z = -0.16; g.add(top);
      g.add(mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.12, seg), a,
        0.08, 1.6, 0));
      break;
    }
    case "watch": {
      const face = mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.06, seg),
        gold, 0, 0.52, 0.46);
      face.rotation.x = Math.PI / 2; g.add(face);
      const dial = mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.07, seg),
        mat("#fff8ec"), 0, 0.52, 0.46);
      dial.rotation.x = Math.PI / 2; g.add(dial);
      break;
    }
    case "explorer": case "sunhat": {
      const brim = mesh(new THREE.CylinderGeometry(
        kind === "sunhat" ? 0.62 : 0.52, kind === "sunhat" ? 0.62 : 0.52,
        0.05, seg * 2), a, 0, 1.42, 0);
      g.add(brim);
      g.add(mesh(new THREE.SphereGeometry(0.36, seg, seg, 0,
        Math.PI * 2, 0, Math.PI / 2), a, 0, 1.44, 0));
      break;
    }
    case "pearl": {
      for (let i = 0; i < 9; i++) {
        const ang = (i / 8 - 0.5) * Math.PI * 1.1;
        g.add(mesh(new THREE.SphereGeometry(0.055, seg, seg),
          mat("#fdf6ec", 0.3), Math.sin(ang) * 0.36,
          0.66 - Math.cos(ang) * 0.1, Math.cos(ang) * 0.4));
      }
      break;
    }
    case "tool": {
      const handle = mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.5, seg),
        mat("#b08968"), 0.52, 0.62, 0.2);
      handle.rotation.z = 0.7; g.add(handle);
      g.add(mesh(new THREE.BoxGeometry(0.3, 0.12, 0.12), dark, 0.68, 0.84, 0.2));
      break;
    }
    case "space": {
      const ring = mesh(new THREE.TorusGeometry(0.58, 0.035, seg, seg * 2),
        gold, 0, 1.62, 0);
      ring.rotation.x = Math.PI / 2.6; g.add(ring);
      g.add(mesh(new THREE.SphereGeometry(0.09, seg, seg), a, 0.55, 1.78, 0.18));
      break;
    }
    case "chef": {
      g.add(mesh(new THREE.CylinderGeometry(0.4, 0.42, 0.2, seg),
        mat("#ffffff"), 0, 1.48, 0));
      const puff = mesh(new THREE.SphereGeometry(0.42, seg, seg),
        mat("#ffffff"), 0, 1.72, 0);
      puff.scale.y = 0.72; g.add(puff);
      break;
    }
    default: break;
  }
  return g;
}

export function buildMascot3D(spec: Mascot3DSpec,
  opts?: { lowSpec?: boolean }): Mascot3DHandle {
  // Low-spec degrades segment counts only (Hughes: degrade
  // frame rate / particles / shadows, never the character).
  const seg = opts?.lowSpec ? 10 : 20;
  const group = new THREE.Group();
  const body = new THREE.Group(); // pose transforms live here
  group.add(body);

  const baseColor = new THREE.Color(spec.color);
  const bodyMat = mat(spec.color);
  const bellyMat = mat("#fff6ea");
  // Soft-egg body: sphere stretched vertically, flattened base.
  const egg = mesh(new THREE.SphereGeometry(0.52, seg * 2, seg * 2),
    bodyMat, 0, 0.78, 0);
  egg.scale.set(0.94, 1.22, 0.9);
  body.add(egg);
  const belly = mesh(new THREE.SphereGeometry(0.38, seg, seg),
    bellyMat, 0, 0.62, 0.24);
  belly.scale.set(0.82, 1.05, 0.62);
  body.add(belly);

  // Face: eyes, blush, mouth (simple, readable at office zoom).
  const eyeMat = mat("#33291f", 0.4);
  const eyes: THREE.Mesh[] = [];
  for (const s of [-1, 1]) {
    const eye = mesh(new THREE.SphereGeometry(0.055, seg, seg),
      eyeMat, s * 0.18, 1.02, 0.45);
    eye.scale.z = 0.55; body.add(eye); eyes.push(eye);
    const blush = mesh(new THREE.SphereGeometry(0.075, seg, seg),
      mat("#ffb4a2", 1), s * 0.32, 0.88, 0.4);
    blush.scale.set(1.2, 0.6, 0.35); body.add(blush);
  }
  const mouth = mesh(new THREE.TorusGeometry(0.07, 0.018, seg, seg, Math.PI),
    eyeMat, 0, 0.9, 0.47);
  mouth.rotation.z = Math.PI;
  body.add(mouth);

  // Arms pivot at the shoulder so poses raise/type/wave.
  const armGeo = new THREE.CapsuleGeometry(0.11, 0.3, seg, seg);
  const mkArm = (side: number) => {
    const pivot = new THREE.Group();
    pivot.position.set(side * 0.48, 0.92, 0);
    const arm = mesh(armGeo, bodyMat, side * 0.08, -0.24, 0);
    pivot.add(arm);
    pivot.rotation.z = side * 0.35;
    body.add(pivot);
    return pivot;
  };
  const armL = mkArm(-1), armR = mkArm(1);

  // Feet pivot at the ankle for the walk swing.
  const footGeo = new THREE.SphereGeometry(0.16, seg, seg);
  const mkFoot = (side: number) => {
    const pivot = new THREE.Group();
    pivot.position.set(side * 0.2, 0.16, 0);
    const foot = mesh(footGeo, mat("#8a7a5f"), 0, -0.06, 0.1);
    foot.scale.set(0.9, 0.5, 1.5);
    pivot.add(foot);
    group.add(pivot);
    return pivot;
  };
  const footL = mkFoot(-1), footR = mkFoot(1);

  body.add(buildAccessory(spec.accessory, spec.color, seg));

  let pose: MascotPose = "idle";
  let dimmed = false;
  const phase = (spec.name.length % 7) * 0.9; // desync neighbours

  const applyDim = () => {
    const c = dimmed
      ? baseColor.clone().lerp(new THREE.Color("#9a958c"), 0.75)
      : baseColor;
    bodyMat.color.copy(c);
  };

  return {
    group,
    setPose(p) { pose = p; },
    setDimmed(d) { dimmed = d; applyDim(); },
    animate(t, walking) {
      const time = t + phase;
      // Reset to neutral, then layer the pose. Cheap and stable
      // at office actor counts; host caps frame rate low-spec.
      body.position.y = 0; body.rotation.set(0, 0, 0);
      body.scale.set(1, 1, 1);
      armL.rotation.set(0, 0, -0.35); armR.rotation.set(0, 0, 0.35);
      footL.rotation.x = 0; footR.rotation.x = 0;
      const blink = (time % 4.8) > 4.62 ? 0.12 : 1;
      for (const e of eyes) e.scale.y = blink;

      if (walking) {
        // Real movement only: host path drives position, legs
        // swing and body bobs while it actually travels.
        const s = Math.sin(time * 9);
        footL.rotation.x = s * 0.75; footR.rotation.x = -s * 0.75;
        armL.rotation.x = -s * 0.55; armR.rotation.x = s * 0.55;
        body.position.y = Math.abs(Math.cos(time * 9)) * 0.07;
        body.rotation.z = s * 0.05;
        return;
      }
      switch (pose) {
        case "sit-work":
          // Seated at the desk slot: lowered, feet forward,
          // arms typing alternately.
          body.position.y = -0.34;
          footL.rotation.x = footR.rotation.x = -1.15;
          armL.rotation.x = -1.05 + Math.sin(time * 11) * 0.22;
          armR.rotation.x = -1.05 + Math.cos(time * 11) * 0.22;
          body.rotation.x = 0.1;
          body.position.y += Math.sin(time * 5.5) * 0.015;
          break;
        case "raise-hand":
          // Approval / waiting for Hughes: one arm up, waving.
          armR.rotation.z = 2.75 + Math.sin(time * 6) * 0.35;
          body.position.y = Math.abs(Math.sin(time * 3)) * 0.05;
          break;
        case "celebrate":
          body.position.y = Math.abs(Math.sin(time * 5.2)) * 0.3;
          armL.rotation.z = -2.6; armR.rotation.z = 2.6;
          body.rotation.z = Math.sin(time * 5.2) * 0.12;
          break;
        case "think":
          body.rotation.z = Math.sin(time * 1.7) * 0.09;
          body.rotation.x = 0.14;
          armR.rotation.x = -2.2; // hand to chin
          break;
        case "listen":
          body.rotation.z = Math.sin(time * 1.8) * 0.06;
          body.position.y = Math.sin(time * 1.8) * 0.02;
          break;
        case "gather":
          // Meeting cluster: turned in by host facing, gentle
          // nodding; collaborating actors share the meet zone.
          body.rotation.x = 0.08 + Math.sin(time * 2.4) * 0.06;
          armL.rotation.x = armR.rotation.x = -0.5;
          break;
        case "alert":
          body.rotation.z = Math.sin(time * 13.7) * 0.035;
          armL.rotation.z = -0.9; armR.rotation.z = 0.9;
          break;
        case "offline":
          body.rotation.x = 0.16; // droop; host also dims
          body.scale.y = 0.96;
          break;
        default: { // idle breathing, member motion flavour
          const b = Math.sin(time * 1.6);
          body.scale.y = 1 + b * 0.018;
          if (spec.motion === "sway") body.rotation.z = b * 0.045;
          if (spec.motion === "jump") {
            body.position.y = Math.max(0, Math.sin(time * 2.2)) * 0.06;
          }
        }
      }
    },
  };
}
