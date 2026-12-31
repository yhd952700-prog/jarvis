import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='agency-blender-addon-engineer agency-economy-designer agency-game-audio-engineer agency-game-designer agency-godot-gameplay-scripter agency-godot-multiplayer-engineer agency-godot-shader-developer agency-level-designer agency-narrative-designer agency-roblox-avatar-creator agency-roblox-experience-designer agency-roblox-systems-scripter agency-technical-artist agency-unity-architect agency-unity-editor-tool-developer agency-unity-multiplayer-engineer agency-unity-shader-graph-artist agency-unreal-multiplayer-architect agency-unreal-systems-engineer agency-unreal-technical-artist agency-unreal-world-builder agency-gis-3d-scene-developer agency-gis-analyst agency-gis-bim-specialist agency-gis-cartography-designer agency-gis-drone-reality-mapping agency-gis-geoai-ml-engineer agency-gis-geoprocessing-specialist agency-gis-qa-engineer agency-gis-solution-engineer agency-gis-spatial-data-engineer agency-gis-spatial-data-scientist agency-gis-technical-consultant agency-gis-web-gis-developer agency-security-ai-generated-code-auditor agency-security-appsec-engineer agency-security-architect agency-security-blockchain-security-auditor agency-security-cloud-security-architect agency-security-compliance-auditor agency-security-incident-responder agency-security-penetration-tester agency-security-secrets-credential-engineer agency-security-senior-secops agency-security-threat-detection-engineer agency-security-threat-intelligence-analyst'.split()
def test_batch2h_landed():
    zh=json.loads((ROOT/'scripts/skill-catalog-zh.json').read_text(encoding='utf-8'))
    notice=(ROOT/'skills/NOTICE.md').read_text(encoding='utf-8')
    catalog=(ROOT/'frontend/src/workbench/skill-catalog.ts').read_text(encoding='utf-8')
    for n in NAMES:
        p=ROOT/'skills'/n/'SKILL.md'; assert p.exists(),n
        t=p.read_text(encoding='utf-8'); assert len(t)<=8100,n
        assert 'Jarvis gate:' in t and 'upstream_commit:' in t,n
        assert not re.search(r'(\.claude/|npm install|npx )',t,re.I),n
        assert n in zh and zh[n][0] and zh[n][1],n
        assert f'| {n} |' in notice,n
        assert f'"{n}"' in catalog,n
