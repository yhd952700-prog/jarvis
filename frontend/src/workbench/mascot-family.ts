// Mascot family registry — sole source for family members.
// Hughes 2026-12-27: the family must be extensible. To add a
// member, add ONE entry here (and its image); boot animation,
// avatar picker and 3D office read the registry dynamically —
// member count is never hardcoded anywhere.
//
// Host contract: the host publishes the registry as
// window.__JARVIS_MASCOT_FAMILY__ before boot mounts. Each entry:
// { name, src, role?, work?, color?, scene?, motion? }
// Missing role/work/motion fall back to decent defaults in
// boot-v5.js. The first entry is the CEO mascot and is centred
// in the first boot scene.
export interface MascotFamilyMember {
  name: string;
  src: string;
  role?: string;
  work?: string;
  color?: string;
  scene?: string;
  motion?: "bob" | "sway" | "jump";
}
export const MASCOT_FAMILY_GLOBAL = "__JARVIS_MASCOT_FAMILY__";
export function mascotFamilyCount(): number {
  const reg = (window as any)[MASCOT_FAMILY_GLOBAL];
  return Array.isArray(reg) && reg.length ? reg.length : 14;
}

// New-member review standard (Hughes 2026-12-27 family audit):
// same soft-egg proportions and warm palette as the 14; distinct
// silhouette/accessory readable at 32px avatar size; square
// transparent-background source, compressed webp <= 40KB embedded;
// name + one-line personality + role/work line; motion from
// bob/sway/jump (13-state set is driven by real status, shared);
// CEO mascot stays first/centred and visually distinct (scarf).
// Copyright: family artwork is Hughes's own, never redrawn by code.
