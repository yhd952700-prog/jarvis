import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=['neuropixels-analysis', 'nextflow', 'nmrglue', 'nwb-conversion', 'omero-integration', 'onekgpd', 'ontology-term-resolution', 'open-notebook', 'openpiv', 'opentrons-integration', 'optimize-for-gpu', 'pacsomatic', 'paper-lookup', 'paperclip', 'paperzilla', 'parallel-web', 'pathml', 'pathogen-variant-surveillance', 'pathway-enrichment', 'peer-review', 'pennylane', 'phylogenetics', 'pi-agent', 'pkpd-modeling', 'polars', 'polars-bio', 'pptx-posters', 'primekg', 'primer-design', 'protocolsio-integration', 'pufferlib', 'pybamm', 'pycalphad', 'pydeseq2', 'pydicom', 'pyhealth', 'pylabrobot', 'pymatgen', 'pymc', 'pymoo', 'pyopenms', 'pysam', 'pytdc', 'pytorch-lightning', 'pyzotero']
def test_hot_2026_skills8_landed():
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
