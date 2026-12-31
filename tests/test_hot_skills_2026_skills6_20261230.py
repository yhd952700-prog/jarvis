import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=['gamedev-router', 'unity-csharp-scripting', 'unity-input-system', 'unity-navmesh', 'unity-physics', 'unity-scriptableobjects', 'unity-tilemap-2d', 'unreal-behavior-trees', 'unreal-blueprints', 'unreal-cpp-gameplay', 'unreal-enhanced-input', 'unreal-niagara', 'unreal-packaging', 'phaser-arcade-physics', 'phaser-core', 'pixijs-rendering', 'threejs-gltf-loading', 'threejs-materials-lighting', 'threejs-scene-setup', 'web-game-playtest', 'game-docs', 'game-jam', 'game-loop', 'itch-publish', 'prototype-fast', 'steam-publish', 'google-health-finding-skills', 'google-home-finding-skills', '13c-metabolic-flux', 'adaptyv', 'aeon', 'alphagenome', 'anndata', 'arbor', 'arboreto', 'astropy', 'autoskill', 'benchling-integration', 'bgpt-paper-search', 'bids', 'biopython', 'bioservices', 'bulk-rnaseq', 'cantera', 'cellprofiler', 'cellxgene-census', 'cirq', 'clinical-decision-support', 'clinical-reports', 'cobrapy', 'consciousness-council', 'dask', 'database-lookup', 'datalad']
def test_hot_2026_skills6_landed():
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
