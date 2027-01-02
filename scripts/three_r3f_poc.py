"""Batch 23 POC: three.js + React Three Fiber 3D frontend faces.

Division ruling (no second authority on either face):
Three.js 0.188.0 (MIT, Copyright (c) 2010-2026 three.js
authors) stays the sole shipped 3D engine -- frontend
package-lock pin r188, lazy 3D Living office chunk,
render_value THREE_PINNED_REVISION / refuse_second_engine.
@react-three/fiber 8.18.0 (MIT, upstream LICENSE verbatim
Copyright (c) 2019-2025 Poimandres; npm tarball licence
field MIT, no LICENSE file in tarball) is the React
renderer layer over three, proven whole here with the
official pmndrs headless renderer @react-three/test-renderer
8.2.4 (MIT, same monorepo, CI-only, never shipped), but it
does not become a second scene/UI authority in this batch:
no @react-three/fiber frontend dependency, config or scene
is added until a QG/Hughes ruling wires a declarative layer
(fiber/react majors pair 8<->18; shipped react is 18.3.1).
Both product single exits (three_status / r3f_status,
entries three-check / r3f-check) stay status-only behind
approval; this POC installs the official npm packages at
exact versions with sha512 integrity pins into a temp
prefix and runs one headless scene fixture with node:
three core scene graph / raycast / animation / JSON
roundtrip / dispose, then the same two-mesh scene declared
through r3f (reconciler diff, useFrame advance, unmount).
Real WebGL/GPU rendering and real user scenes stay
NOT_VERIFIED. Exit 0 only if both really run as asserted.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.r3f_status import r3f_status  # noqa: E402
from src.common.render_value import (  # noqa: E402
    THREE_PINNED_REVISION, judged_three_scene)
from src.common.three_status import three_status  # noqa: E402

PINS = ["three@0.188.0", "@react-three/fiber@8.18.0",
        "@react-three/test-renderer@8.2.4", "react@18.3.1",
        "react-dom@18.3.1"]
INTEGRITY = {
    "node_modules/three":
        "sha512-GaivmqgAanchd5Jcw3qV2BY6HwWjkJsYDIuG7MHFNAiVFqrJJ"
        "jgUtZR+wfCNNIfoWb7pFGcI5nywzfeyvCamYg==",
    "node_modules/@react-three/fiber":
        "sha512-FYZZqD0UUHUswKz3LQl2Z7H24AhD14XGTsIRw3SJaXUxyfVM"
        "i+1yiZGmqTcPt/CkPpdU7rrxqcyQ1zJE5DjvIQ==",
    "node_modules/@react-three/test-renderer":
        "sha512-igZWeGSkrz4HWxx5Dk3jSeCHRVUzvRn/fENlnDDpQGtJyEQy"
        "eGPGv8oRK8YdtMzc1VxAmlV5I5vVOKpixghObg==",
    "node_modules/react":
        "sha512-wS+hAgJShR0KhEvPJArfuPVN1+Hz1t0Y6n5jLrGQbkb4urgP"
        "E/0Rve+1kMB1v/oWgHgm4WIcV+i7F2pTVj+2iQ==",
    "node_modules/react-dom":
        "sha512-5m4nQKp+rZRb09LNH59GM4BxTh9251/ylbKIbpe7TpGxfJ+9"
        "kv6BLkLBXIjjspbgbnIBNqlI23tRnTWT0snUIw==",
}

FIXTURE = """
import * as THREE from 'three';
import React from 'react';
import { useFrame } from '@react-three/fiber';
import TestRenderer from '@react-three/test-renderer';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const assert = (cond, msg) => {
  if (!cond) throw new Error('ASSERT ' + msg);
};

// three whole official core usage (headless scene graph)
assert(THREE.REVISION === '188', 'revision ' + THREE.REVISION);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
camera.position.set(0, 0, 5);
const box = new THREE.Mesh(
  new THREE.BoxGeometry(1, 1, 1),
  new THREE.MeshStandardMaterial({ color: 0xff0000 }));
const ball = new THREE.Mesh(
  new THREE.SphereGeometry(0.5, 16, 12),
  new THREE.MeshStandardMaterial({ color: 0x00ff00 }));
ball.position.set(2, 0, 0);
scene.add(box, ball, new THREE.AmbientLight(0xffffff, 0.5),
  new THREE.DirectionalLight(0xffffff, 1));
scene.updateMatrixWorld(true);
const ray = new THREE.Raycaster(
  new THREE.Vector3(0, 0, 5), new THREE.Vector3(0, 0, -1));
const hits = ray.intersectObject(box);
assert(hits.length === 2, 'ray hits ' + hits.length);
assert(Math.abs(hits[0].distance - 4.5) < 1e-6,
  'dist ' + hits[0].distance);
const size = new THREE.Box3().setFromObject(box)
  .getSize(new THREE.Vector3());
assert(Math.abs(size.x - 1) < 1e-6, 'size ' + size.x);
const track = new THREE.NumberKeyframeTrack(
  '.position[y]', [0, 1], [0, 2]);
const mixer = new THREE.AnimationMixer(box);
mixer.clipAction(new THREE.AnimationClip('lift', 1, [track])).play();
mixer.update(0.5);
assert(Math.abs(box.position.y - 1) < 1e-6, 'anim y ' + box.position.y);
const restored = new THREE.ObjectLoader().parse(scene.toJSON());
const meshes = [];
restored.traverse((o) => { if (o.isMesh) meshes.push(o); });
assert(meshes.length === 2, 'roundtrip meshes ' + meshes.length);
let disposed = 0;
box.geometry.addEventListener('dispose', () => disposed++);
box.geometry.dispose();
assert(disposed === 1, 'dispose event');
console.log('three revision=' + THREE.REVISION +
  ' meshes=2 ray_dist=' + hits[0].distance +
  ' anim_y=' + box.position.y + ' roundtrip=2 dispose=ok');

// r3f whole official declarative usage, official test renderer
function Spinner() {
  const ref = React.useRef(null);
  useFrame((_, delta) => {
    if (ref.current) ref.current.rotation.y += delta;
  });
  return React.createElement('mesh', { ref, position: [0, 0, 0] },
    React.createElement('boxGeometry', { args: [2, 2, 2] }),
    React.createElement('meshStandardMaterial', { color: 'red' }));
}
const tree = (x) => React.createElement('group', null,
  React.createElement(Spinner),
  React.createElement('mesh', { position: [x, 0, 0] },
    React.createElement('sphereGeometry', { args: [0.5, 16, 12] }),
    React.createElement('meshStandardMaterial', { color: 'green' })));
const renderer = await TestRenderer.create(tree(2));
const found = renderer.scene.findAllByType('Mesh');
assert(found.length === 2, 'r3f meshes ' + found.length);
const spinner = found[0].instance;
assert(spinner.geometry.type === 'BoxGeometry', spinner.geometry.type);
assert(spinner.geometry.parameters.width === 2, 'box width');
assert(spinner.material.color.getHexString() === 'ff0000', 'color');
await renderer.advanceFrames(2, 0.1);
assert(Math.abs(spinner.rotation.y - 0.2) < 1e-6,
  'rot ' + spinner.rotation.y);
await renderer.update(tree(3));
const moved = renderer.scene.findAllByType('Mesh')[1].instance;
assert(moved.position.x === 3, 'moved ' + moved.position.x);
assert(moved.geometry.type === 'SphereGeometry', moved.geometry.type);
await renderer.unmount();
console.log('r3f meshes=2 box=2 color=ff0000 rot_y=0.2 ' +
  'moved_x=3 unmount=ok');
console.log('PASS three+r3f whole official headless scene usage');
"""


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=300, **kw)


def main() -> int:
    three = three_status()
    assert three["provider"] == "three"
    assert three["licence"] == "MIT"
    assert three["pinned_version"] == "0.188.0"
    assert three["runs_code"] is False
    assert three["approval_required"] is True
    assert THREE_PINNED_REVISION == "0.188.0"
    verdict = judged_three_scene(
        revision="0.188.0", renderer="webgl2", engines=("three",),
        pixel_ratio=1.0, dispose_on_unmount=True, degrade=())
    assert verdict == "render", verdict
    second = judged_three_scene(
        revision="0.188.0", renderer="webgl2",
        engines=("three", "babylon"), pixel_ratio=1.0,
        dispose_on_unmount=True, degrade=())
    assert second == "refuse_second_engine", second

    r3f = r3f_status()
    assert r3f["provider"] == "@react-three/fiber"
    assert r3f["licence"] == "MIT"
    assert r3f["pinned_version"] == "8.18.0"
    assert r3f["bundled"] is False
    assert r3f["runs_code"] is False
    assert r3f["approval_required"] is True

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        inst = run(["npm", "install", "--prefix", str(tmp),
                    "--no-audit", "--no-fund", *PINS])
        print(inst.stdout[-1000:])
        if inst.returncode != 0:
            print("FAIL npm install", PINS, inst.stderr[-1000:])
            return 1
        lock = json.loads(
            (tmp / "package-lock.json").read_text(encoding="utf-8"))
        for key, integrity in INTEGRITY.items():
            got = lock["packages"][key].get("integrity")
            assert got == integrity, (key, got)
        print("integrity pins ok:", len(INTEGRITY), "packages")
        fixture = tmp / "scene.mjs"
        fixture.write_text(FIXTURE, encoding="utf-8")
        ran = run(["node", str(fixture)], cwd=tmp)
        print(ran.stdout)
        if ran.returncode != 0:
            print("FAIL node fixture", ran.stderr[-2000:])
            return 1
        assert "three revision=188 meshes=2 ray_dist=4.5" in ran.stdout
        assert "r3f meshes=2 box=2 color=ff0000 rot_y=0.2" in ran.stdout
        assert "PASS three+r3f" in ran.stdout
    print("THREE_R3F_POC three=0.188.0 r3f=8.18.0 "
          "test-renderer=8.2.4 react=18.3.1 integrity=5")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
