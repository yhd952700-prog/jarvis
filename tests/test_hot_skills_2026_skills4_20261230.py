import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=['stitch-react-components', 'stitch-react-native', 'stitch-react-vite-dashboard', 'stitch-remotion', 'stitch-shadcn-ui', 'stitch-code-to-design', 'stitch-extract-design-md', 'stitch-extract-static-html', 'stitch-generate-design', 'stitch-manage-design-system', 'stitch-upload-to-stitch', 'stitch-design-md', 'stitch-enhance-prompt', 'stitch-site-md', 'stitch-stitch-loop', 'bdi-mental-states', 'compaction-control-profiling', 'evaluation', 'harness-engineering', 'hosted-agents', 'instruction-surface-security', 'latent-briefing', 'long-horizon-prompting', 'mid-run-steering', 'multi-agent-patterns', 'project-development', 'runtime-continuity', 'self-improvement-loops', 'self-managed-context', 'last30days', 'ai-behavior-trees-utility-ai', 'audio-design', 'create-game-assets', 'game-ai', 'game-visuals', 'input-systems', 'physics-tuning', 'procedural-gen', 'shader-programming', 'ebitengine-game', 'card-game', 'fps-shooter', 'platformer', 'puzzle', 'roguelike', 'rpg', 'survival-crafting', 'tower-defense', 'visual-novel', 'godot-2d-movement', 'godot-3d-essentials', 'godot-animation', 'godot-audio', 'godot-csharp', 'godot-export', 'godot-gdscript-headless-testing', 'godot-gdscript', 'godot-multiplayer', 'godot-nodes-scenes', 'godot-physics', 'godot-resources', 'godot-shaders', 'godot-signals-groups', 'godot-tilemap', 'godot-ui-control', 'bevy-ecs', 'defold-core', 'love2d-core', 'pygame-core', 'roblox-characters', 'roblox-datastores', 'roblox-luau', 'roblox-networking', 'roblox-physics', 'roblox-simulator-economy', 'roblox-studio-workflow', 'roblox-ui', 'unity-animation', 'unity-build-pipeline', 'unity-build-size']
def test_hot_2026_skills_batch4_landed():
    zh=json.loads((ROOT/"scripts/skill-catalog-zh.json").read_text(encoding="utf-8"))
    notice=(ROOT/"skills/NOTICE.md").read_text(encoding="utf-8")
    catalog=(ROOT/"frontend/src/workbench/skill-catalog.ts").read_text(encoding="utf-8")
    for n in NAMES:
        assert (ROOT/"skills"/n/"SKILL.md").is_file(), n
        assert n in zh and zh[n][0] and zh[n][1], n
        assert f"| {n} |" in notice, n
        assert f'"{n}"' in catalog, n
        bad=[p for p in (ROOT/"skills"/n).rglob("*") if p.is_file() and p.suffix!=".md"]
        assert not bad, (n,bad)
