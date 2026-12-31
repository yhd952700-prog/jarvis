import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=['qiime2-amplicon', 'qiskit', 'qutip', 'rdkit', 'relion', 'relsa-severity-assessment', 'research-grants', 'research-lookup', 'rowan', 'scanpy', 'scholar-evaluation', 'scientific-brainstorming', 'scientific-critical-thinking', 'scientific-schematics', 'scientific-slides', 'scientific-visualization', 'scientific-writing', 'scikit-bio', 'scikit-learn', 'scikit-survival', 'scvelo', 'scvi-tools', 'seaborn', 'shap', 'simpy', 'stable-baselines3', 'statistical-power', 'statsmodels', 'sympy', 'tamarind', 'tellurium', 'tiledbvcf', 'timesfm-forecasting', 'torch-geometric', 'torchdrug', 'transformers', 'treatment-plans', 'umap-learn', 'uncertainty-and-units', 'usfiscaldata', 'vaex', 'venue-templates', 'waypoint-bio', 'what-if-oracle', 'zarr-python']
def test_hot_2026_skills9_landed():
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
