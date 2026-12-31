"""吉祥物真 3D 建模动作守卫 (Hughes 2026-12-27 04:23/04:25).

静态接线断言 (真渲染截图见 JOURNAL-mascot-3d-modeling):
- 程序化 3D 模型模块存在: Three.js 几何软蛋身体+配件, 非 Sprite billboard;
- 状态姿势映射齐全: 工作坐姿/审批举手/完成庆祝/思考/离线/走路;
- 家族注册表动态: 不写死成员数, 新成员 accessory/color 缺省有兜底;
- chunk 集成: Group 模型替换 Sprite, hover 名+状态, 点击递归 raycast,
  原头像胸牌保留不重绘, GLB+AnimationMixer 成熟路径槽位, 低配降级;
- 开源评估登记在 docs/MASCOT-3D-OSS-20261227.md (用谁/没用谁/为什么).
"""

from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODEL = ROOT / "frontend/src/workbench/mascot-3d-model.ts"
CHUNK = ROOT / "frontend/src/workbench/living3d-chunk.ts"
OSS_DOC = ROOT / "docs/MASCOT-3D-OSS-20261227.md"


def _read(p: pathlib.Path) -> str:
    assert p.exists(), f"missing {p.relative_to(ROOT)}"
    return p.read_text(encoding="utf-8")


def test_procedural_3d_model_module():
    src = _read(MODEL)
    # Three.js geometry body, not a billboard sprite.
    assert "SphereGeometry" in src or "LatheGeometry" in src
    assert "MeshStandardMaterial" in src or "MeshToonMaterial" in src
    assert "buildMascot3D" in src
    # Accessory kinds cover the family silhouettes.
    for kind in ("scarf", "headphones", "bow", "star", "sprout",
                 "beret", "watch", "explorer", "earmuffs", "sunhat",
                 "pearl", "tool", "space", "chef"):
        assert kind in src, kind


def test_state_poses_complete():
    src = _read(MODEL)
    for pose in ("sit-work", "raise-hand", "celebrate", "think",
                 "idle", "offline", "walk", "gather", "alert"):
        assert pose in src, pose
    for state in ("working", "awaiting_approval", "completed",
                  "thinking", "offline", "blocked"):
        assert state in src, state


def test_registry_dynamic_no_hardcoded_count():
    src = _read(MODEL)
    assert "specForMember" in src
    # No hardcoded family size in the model module.
    assert not re.search(r"(?<![.\w*])14(?![\w.])", src), "hardcoded family count"
    chunk = _read(CHUNK)
    assert "__JARVIS_MASCOT_FAMILY__" in chunk


def test_chunk_uses_3d_group_not_sprite_actor():
    chunk = _read(CHUNK)
    assert "buildMascot3D" in chunk
    assert "mascot-3d-model" in chunk
    # Actor is a Group; old per-actor Sprite construction is gone.
    assert "sprite: THREE.Sprite" not in chunk
    # Hover name+state label + pointermove raycast.
    assert "pointermove" in chunk
    assert "onHover" in chunk
    # Click raycasts recursively into the model group.
    assert "intersectObjects" in chunk and "true)" in chunk
    # Original avatar artwork kept as badge, never redrawn.
    assert "badge" in chunk.lower()


def test_glb_animation_mixer_slot_and_low_spec():
    chunk = _read(CHUNK)
    # Mature path: authored GLB (Blender/Blockbench/Mesh2Motion)
    # plays skeletal clips via Three.js AnimationMixer when the
    # host/registry supplies modelUrl; procedural is the fallback.
    assert "AnimationMixer" in chunk
    assert "modelUrl" in chunk
    # Low-spec degradation: pixel ratio / shadows / frame cap only.
    assert "lowSpec" in chunk


def test_oss_evaluation_doc():
    doc = _read(OSS_DOC)
    for name in ("Three.js", "React Three Fiber", "three-vrm",
                 "CharacterStudio", "Mesh2Motion", "SkinTokens",
                 "glTF-Transform", "Recast", "Rapier", "Blender",
                 "Blockbench", "TRELLIS.2"):
        assert name in doc, name
    for lic in ("MIT", "Apache-2.0", "GPL", "zlib", "CC0"):
        assert lic in doc, lic


def test_mascot_motion_everywhere():
    """Hughes 04:27: every mascot surface moves by real state."""
    def src(rel):
        return _read(ROOT / rel)
    islands = src("frontend/src/workbench/islands.tsx")
    assert 'work-empty-av av-anim-' in islands
    assert 'mav av-anim-' in islands
    org = src("frontend/src/workbench/org-stage-island.tsx")
    assert org.count("av-anim-") >= 2  # org node + space member
    flow = src("frontend/src/workbench/org-flow-chunk.tsx")
    assert "av-anim-" in flow
    notify = src("frontend/src/workbench/notify-island.tsx")
    assert "av-anim-" in notify and "status?" in notify
    profile = src("frontend/src/workbench/profile-island.tsx")
    assert "av-anim-" in profile and "status?" in profile
    create = src("frontend/src/workbench/create-island.tsx")
    assert "av-anim-listening" in create  # selected preview breathes
    doc = _read(ROOT / "docs/MASCOT-MOTION-20261227.md")
    for place in ("开机", "左栏", "聊天", "创建", "组织", "通知",
                  "托盘", "手机"):
        assert place in doc, place
