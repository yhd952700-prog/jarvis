"""Acceptance cluster reds (Mirror/Deployed/Multiuser) root fixes.

- Mirror run 52744508829: digest+tag refs parsed repository with the tag
  still attached (library/python:3.12-slim) -> registry 404 CONFIRMED_GONE
  for images that are in fact alive.
- Multiuser run 52278956748: run_multiuser_acceptance calls
  e2e.configure_harness, which single_user_space_e2e never re-exported.
- Deployed run 52752131533: landed empty state says 创建 CEO, the check
  only accepted 创建第一位员工.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_mirror_digest_tag_ref_strips_tag_from_repository():
    mod = _load("mirror_fix", "scripts/verify_image_mirrors.py")
    digest = "sha256:" + "a" * 64
    ref = mod.parse_image_ref(f"python:3.12-slim@{digest}")
    assert ref.repository == "library/python", ref
    assert ref.reference == digest
    ref = mod.parse_image_ref(f"node:24.24.0-slim@{digest}")
    assert ref.repository == "library/node", ref
    ref = mod.parse_image_ref(f"quay.io/coreos/etcd:v3.5.10@{digest}")
    assert ref.repository == "coreos/etcd", ref
    # plain tag refs unchanged
    assert mod.parse_image_ref("redis:7").repository == "library/redis"


def test_single_user_e2e_reexports_configure_harness():
    src = (ROOT / "scripts/acceptance/single_user_space_e2e.py").read_text(
        encoding="utf-8")
    assert "configure_harness" in src.split("REQUIREMENT_ITEMS")[0]


def test_deployed_empty_state_accepts_create_ceo():
    src = (ROOT / "scripts/verify_deployed_product_closure.py").read_text(
        encoding="utf-8")
    assert 'wait_for_text("创建 CEO"' in src or '"创建 CEO" in' in src
