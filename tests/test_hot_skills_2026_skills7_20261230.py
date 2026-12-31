import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=['datamol', 'deepchem', 'deepspot-m', 'deeptools', 'depmap', 'dhdna-profiler', 'diffdock', 'dnanexus-integration', 'esm', 'etetoolkit', 'fictiv', 'flowio', 'flowkit', 'fluidsim', 'folklore-variant-evidence', 'generate-image', 'geniml', 'genomic-coordinates', 'genomic-intelligence', 'geomaster', 'geopandas', 'get-available-resources', 'gget', 'ginkgo-cloud-lab', 'glycoengineering', 'gtars', 'histolab', 'hugging-science', 'hypogenic', 'hypothesis-generation', 'imaging-data-commons', 'infographics', 'iso-standards-readiness', 'lab-hardware-cad', 'labarchive-integration', 'lamindb', 'latchbio-integration', 'latex-posters', 'liteparse', 'literature-review', 'mageck', 'marine-carbonate-chemistry', 'markdown-mermaid-writing', 'market-research-reports', 'markitdown', 'matchms', 'matlab', 'matplotlib', 'medchem', 'modal', 'molecular-dynamics', 'molfeat', 'ncats-arax', 'networkx', 'neurokit2']
def test_hot_2026_skills7_landed():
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
